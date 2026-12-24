from datetime import datetime

import graphene
from django.utils.timezone import is_naive, make_aware

from kompassi.access.cbac import graphql_check_instance
from kompassi.program_v2.graphql.meta import ProgramV2EventMetaType
from kompassi.program_v2.models.meta import ProgramV2EventMeta


class UpdateProgramPreferencesInput(graphene.InputObjectType):
    event_slug = graphene.String(required=True)
    public_from = graphene.DateTime()
    protect_responses = graphene.Boolean()
    is_feedback_visible_to_hosts = graphene.Boolean()


class UpdateProgramPreferences(graphene.Mutation):
    class Arguments:
        input = UpdateProgramPreferencesInput(required=True)

    preferences = graphene.Field(ProgramV2EventMetaType)

    @staticmethod
    def mutate(
        _root,
        info,
        input: UpdateProgramPreferencesInput,
    ):
        meta = ProgramV2EventMeta.objects.get(event__slug=input.event_slug)

        graphql_check_instance(
            meta,
            info,
            app="program_v2",
            operation="update",
        )

        public_from: datetime | None = input.public_from  # type: ignore
        if public_from is not None and is_naive(public_from):
            public_from = make_aware(public_from)
        meta.public_from = public_from

        if input.protect_responses is not None:
            meta.protect_responses = input.protect_responses

        if input.is_feedback_visible_to_hosts is not None:
            meta.is_feedback_visible_to_hosts = input.is_feedback_visible_to_hosts

        meta.save(update_fields=["public_from", "protect_responses", "is_feedback_visible_to_hosts"])

        return UpdateProgramPreferences(preferences=meta)
