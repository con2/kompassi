import graphene
from django.db import transaction
from django.http import HttpRequest
from graphene.types.generic import GenericScalar

from kompassi.core.utils import get_ip
from kompassi.forms.models.response import Response

from ...models.program import Program
from ...models.program_feedback import ProgramFeedback


class CreateProgramFeedbackInput(graphene.InputObjectType):
    event_slug = graphene.String(required=True)
    program_slug = graphene.String(required=True)
    locale = graphene.String()
    form_data = GenericScalar(required=True)


class CreateProgramFeedback(graphene.Mutation):
    class Arguments:
        input = graphene.NonNull(CreateProgramFeedbackInput)

    success = graphene.NonNull(graphene.Boolean)

    @staticmethod
    def mutate(root, info, input: CreateProgramFeedbackInput):
        request: HttpRequest = info.context
        program = Program.objects.select_related("event").get(
            event__slug=input.event_slug,
            slug=input.program_slug,
        )

        survey = program.get_feedback_form(request)
        if survey is None:
            raise Exception("This program item is not accepting feedback")

        form = survey.get_form(input.locale)  # type: ignore
        if not form:
            raise Exception("Form not found")

        # TODO(https://github.com/con2/kompassi/issues/365): shows the ip of v2 backend, not the client
        ip_address = get_ip(request)
        created_by = user if (user := request.user) and user.is_authenticated else None

        if survey.login_required and not created_by:
            raise Exception("Login required")

        if not survey.workflow.can_be_responded_by(request):
            raise Exception("You are not allowed to respond to this survey")

        if (
            survey.max_responses_per_user
            and created_by
            and (
                # Counted per program item: one respondent gives feedback on many of them.
                survey.current_responses.filter(
                    revision_created_by=created_by,
                    program_feedback__program=program,
                ).count()
                >= survey.max_responses_per_user
            )
        ):
            raise Exception("Maximum number of responses reached")

        if survey.anonymity == "HARD":
            created_by = None
            ip_address = ""

        with transaction.atomic():
            response = Response.objects.create(
                form=form,
                form_data=input.form_data,
                revision_created_by=created_by,
                original_created_by=created_by,
                ip_address=ip_address,
                sequence_number=survey.get_next_sequence_number(),
            )
            ProgramFeedback.objects.create(program=program, response=response)
            survey.workflow.handle_new_response_phase1(response)

        survey.workflow.handle_new_response_phase2(response)
        return CreateProgramFeedback(success=True)  # type: ignore
