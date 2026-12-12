from __future__ import annotations

import logging
from datetime import timedelta, tzinfo
from functools import cached_property
from typing import TYPE_CHECKING

from django.conf import settings
from django.core.mail import EmailMessage
from django.db import models
from django.db.models import Q
from django.template.loader import render_to_string
from django.utils.timezone import now

from kompassi.core.models.event import Event
from kompassi.dimensions.models.enums import DimensionApp
from kompassi.dimensions.models.scope import Scope
from kompassi.event_log_v2.utils.monthly_partitions import UUID7Mixin
from kompassi.graphql_api.language import DEFAULT_LANGUAGE, get_language_choices
from kompassi.tickets_v2.optimized_server.utils.uuid7 import uuid7

from .enums import InvolvementType

if TYPE_CHECKING:
    from kompassi.forms.models.survey import Survey
    from kompassi.program_v2.models.meta import ProgramV2EventMeta
    from kompassi.program_v2.models.program import Program

logger = logging.getLogger(__name__)


class Invitation(UUID7Mixin, models.Model):
    """
    An Invitation is a way to invite a person to be Involved in an Event.
    Usually it is delivered via email, but it can also be delivered via other means.
    The email contains a link to accept the invitation.
    Accepting the invitation also involves answering a Survey.
    When the invitation is accepted, an Involvement is created.
    An Invitation can only be used once.

    NOTE: Do not try to @register_cleanup on this model,
    as the invitation is referred to by the Involvement.
    """

    id = models.UUIDField(default=uuid7, primary_key=True, editable=False)
    survey: models.ForeignKey[Survey] = models.ForeignKey(
        "forms.Survey",
        on_delete=models.CASCADE,
        related_name="invitations",
        help_text="When a user accepts this invitation, they will fill in this survey.",
    )

    program: models.ForeignKey[Program] = models.ForeignKey(
        "program_v2.Program",
        on_delete=models.CASCADE,
        null=True,
        blank=True,
        related_name="invitations",
    )

    used_at = models.DateTimeField(null=True, blank=True)
    reminded_at = models.DateTimeField(
        null=True,
        blank=True,
        help_text=(
            "When the invitee was reminded of this invitation, either automatically or by a manual resend. "
            "An invitation that has been reminded of is not reminded of automatically again."
        ),
    )
    created_by = models.ForeignKey(
        "auth.User",
        related_name="invitations_created",
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
    )

    language = models.CharField(
        max_length=2,
        help_text="The language of the invitation. This is used to send the invitation in the correct language.",
        choices=get_language_choices(),
        default=DEFAULT_LANGUAGE,
    )
    email = models.EmailField(
        max_length=255,
        help_text="The email address of the person to invite. This is used to send the invitation.",
    )

    cached_dimensions = models.JSONField(
        default=dict,
        blank=True,
        help_text="Dimensions to set on the Involvement created from this Invitation.",
    )

    @cached_property
    def involvement_type(self) -> InvolvementType:
        involvement_type = self.survey.involvement_type
        if involvement_type is None:
            raise ValueError("Survey of an Invitation does not have an InvolvementType")
        return involvement_type

    @property
    def app(self) -> DimensionApp:
        return self.involvement_type.app

    @property
    def event(self) -> Event:
        return self.survey.event

    @property
    def scope(self) -> Scope:
        return self.survey.scope

    @property
    def meta(self) -> ProgramV2EventMeta:
        if self.app != DimensionApp.PROGRAM:
            raise NotImplementedError(f"Invitation not implemented for app {self.app}")

        return self.program.meta

    @property
    def timezone(self) -> tzinfo:
        return self.event.timezone

    @property
    def accept_url(self) -> str:
        return f"{settings.KOMPASSI_V2_BASE_URL}/{self.event.slug}/invitations/{self.id}"

    def get_subject(self, reminder: bool = False) -> str:
        # NOTE grep for supportedInviteLanguages in frontend
        match self.language, reminder:
            case "fi", False:
                return f"{self.event.name}: Kutsu ohjelmanjärjestäjäksi"
            case "fi", True:
                return f"{self.event.name}: Muistutus: Kutsu ohjelmanjärjestäjäksi"
            case _, False:
                return f"{self.event.name}: Invitation to sign up as a program host"
            case _:
                return f"{self.event.name}: Reminder: Invitation to sign up as a program host"

    def get_body(self, reminder: bool = False) -> str:
        vars = dict(
            event_name=self.event,
            accept_url=self.accept_url,
            program_title=self.program.title,
        )

        # NOTE grep for supportedInviteLanguages in frontend
        language = "fi" if self.language == "fi" else "en"
        template_name = (
            f"program_v2_invitation_reminder_{language}.eml" if reminder else f"program_v2_invitation_{language}.eml"
        )
        return render_to_string(template_name, vars)

    def send(self, reminder: bool = False):
        subject = self.get_subject(reminder)
        body = self.get_body(reminder)

        if settings.DEBUG:
            logger.debug(subject)
            logger.debug(body)

        EmailMessage(
            subject=subject,
            body=body,
            from_email=self.meta.cloaked_contact_email,
            to=[self.email],
            reply_to=[self.meta.plain_contact_email],
        ).send()

    def mark_reminded(self) -> bool:
        """
        Returns False if the invitation is no longer outstanding or the invitee was already reminded.
        """
        # A conditional update, not a save, so that of two concurrent callers only one gets True.
        num_updated = Invitation.objects.filter(
            pk=self.pk,
            used_at__isnull=True,
            reminded_at__isnull=True,
        ).update(reminded_at=now())

        if num_updated:
            self.refresh_from_db(fields=["reminded_at"])

        return bool(num_updated)

    def remind(self) -> bool:
        """
        Sends the reminder at most once: a failed send is not retried.
        Returns whether the reminder was sent by this call.
        """
        if not self.mark_reminded():
            return False

        self.send(reminder=True)
        return True

    @classmethod
    def send_due_reminders(cls) -> int:
        from kompassi.program_v2.models.meta import ProgramV2EventMeta

        t = now()
        num_sent = 0

        metas = ProgramV2EventMeta.objects.filter(
            Q(event__end_time__isnull=True) | Q(event__end_time__gt=t),
            invitation_reminder_days__gt=0,
        )

        for meta in metas:
            cutoff = t - timedelta(days=meta.invitation_reminder_days)
            invitations = cls.objects.filter(
                survey__event=meta.event_id,
                program__isnull=False,
                used_at__isnull=True,
                reminded_at__isnull=True,
                # The UUIDv7 id is the only record of when the invitation was created.
                id__lt=uuid7(cutoff, rand=0),
            ).select_related("survey__event", "program")

            for invitation in invitations:
                if invitation.program.is_cancelled:
                    continue

                try:
                    if invitation.remind():
                        num_sent += 1
                except Exception:
                    logger.exception("Failed to send reminder of invitation %s", invitation.id)

        return num_sent

    @property
    def is_used(self) -> bool:
        return self.used_at is not None

    def mark_used(self):
        if self.is_used:
            raise Exception("Invitation already used")

        self.used_at = now()
        self.save(update_fields=["used_at"])
