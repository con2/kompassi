from enum import Enum

from django.db import models
from django.utils.translation import gettext_lazy as _


# TODO: remove, use ProfileFieldSelector directly
class Anonymity(models.TextChoices):
    # not linked to user account, IP address not recorded
    HARD = "HARD", _("Hard anonymous")
    # linked to user account but not shown to owner, IP address recorded
    SOFT = "SOFT", _("Soft anonymous (linked to user account but not shown to survey owner)")
    # linked to user account and shown to owner, IP address recorded
    NAME_AND_EMAIL = "NAME_AND_EMAIL", _("Name and email shown to survey owner if responded logged-in")
    FULL_PROFILE = "FULL_PROFILE", _("Full profile shown to survey owner if responded logged-in")


class SurveyPurpose(Enum):
    # DEFAULT surveys are answered through the /<event-slug>/<survey-slug> endpoint
    # Responses are handled by create_survey_response mutation (forms application)
    DEFAULT = "DEFAULT"

    # INVITE surveys are answered through the /<event-slug>/invitation/<invitation-id> endpoint
    # Responses are handled by accept_invitation mutation (involvement application)
    INVITE = "INVITE"

    # FOLLOWUP surveys ask for more information from people who already have a relationship to the event.
    # Program FOLLOWUP surveys are answered through the /<event-slug>/<survey-slug> endpoint
    # by program hosts (Involvement of type PROGRAM_HOST); the workflow decides who may respond.
    # Reserved for Surveys V2 (app=FORMS), where a follow-up shares the universe of its parent survey.
    FOLLOWUP = "FOLLOWUP"

    # FEEDBACK surveys collect feedback from the audience of a program item (app=PROGRAM only).
    # They are answered through the /<event-slug>/programs/<program-slug>/feedback endpoint.
    # Responses are handled by the create_program_feedback mutation (program_v2 application),
    # which links each response to the program item it was given at.
    FEEDBACK = "FEEDBACK"


class EditMode(Enum):
    # The user is editing items owned by them
    OWNER = "OWNER"

    # An admin is editing items owned by others
    ADMIN = "ADMIN"


class CanResponsesBeDeleted(Enum):
    """
    The result of a responses-deletion permission check, carrying the reason for a
    negative answer so that UI and mutations don't need to re-derive it separately
    (and risk disagreeing with the check itself).
    """

    YES = "YES"

    # Blocked by Survey.protect_responses (Forms) or ProgramV2EventMeta.protect_responses
    # (program offers, program forms), depending on the survey's app.
    NO_PROTECTED = "NO_PROTECTED"

    # The response is not its survey's current version (an old, superseded revision).
    NO_OLD_VERSION = "NO_OLD_VERSION"

    # CBAC denied the operation.
    NO_UNAUTHORIZED = "NO_UNAUTHORIZED"

    @property
    def can_delete(self) -> bool:
        return self == CanResponsesBeDeleted.YES

    def __bool__(self) -> bool:
        # Plain Enum members are truthy regardless of their value, so without this,
        # `if some_status:` would always be True, even for the NO_* members. Overriding
        # it makes truthiness checks agree with `can_delete`/`== CanResponsesBeDeleted.YES`.
        return self.can_delete
