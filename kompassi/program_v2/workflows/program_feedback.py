from django.http import HttpRequest

from kompassi.dimensions.utils.dimension_cache import DimensionCache
from kompassi.forms.models.response import Response
from kompassi.forms.models.workflow import Workflow


class ProgramFeedbackWorkflow(Workflow):
    """
    Feedback from the audience of a program item. Anyone may respond, subject to the
    login_required setting of the survey. Responses are linked to their program item
    by ProgramFeedback and create no Involvement.
    """

    @property
    def access_root_claims(self):
        """
        Program forms are governed by event-wide program_v2 admin rights and
        cannot be granted access to on a per-survey basis.
        """
        return {}

    @property
    def protect_responses(self) -> bool:
        """
        Program form responses are protected by the event-wide ProgramV2EventMeta.protect_responses
        switch instead of Survey.protect_responses.
        """
        meta = self.survey.event.program_v2_event_meta
        return meta is None or meta.protect_responses

    def ensure_involvement(
        self,
        response: Response,
        *,
        old_version: Response | None = None,
        cache: DimensionCache,
        override_dimensions: bool = False,
    ):
        return None

    def ensure_survey_to_badge(self, response: Response):
        return None, False

    def response_can_be_edited_by(self, response: Response, request: HttpRequest) -> bool:
        # An edit creates a new Response that supersedes the old one,
        # while ProgramFeedback would keep pointing at the superseded one.
        return False

    def response_can_be_edited_by_owner(self, response: Response, request: HttpRequest) -> bool:
        return False

    def response_can_be_edited_by_admin(self, response: Response, request: HttpRequest) -> bool:
        return False
