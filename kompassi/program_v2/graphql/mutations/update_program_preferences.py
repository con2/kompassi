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
    invitation_reminder_days = graphene.Int()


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

        invitation_reminder_days: int | None = input.invitation_reminder_days  # type: ignore
        if invitation_reminder_days is not None:
            if invitation_reminder_days < 0:
                raise ValueError("invitationReminderDays must not be negative")
            meta.invitation_reminder_days = invitation_reminder_days

        meta.save(update_fields=["public_from", "protect_responses", "invitation_reminder_days"])

        return UpdateProgramPreferences(preferences=meta)
