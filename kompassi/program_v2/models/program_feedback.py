from __future__ import annotations

from django.db import models

from kompassi.forms.models.response import Response

from .program import Program


class ProgramFeedback(models.Model):
    """
    Ties a response to the event's FEEDBACK form to the program item it was given at.
    """

    program: models.ForeignKey[Program] = models.ForeignKey(
        Program,
        on_delete=models.CASCADE,
        related_name="feedback",
    )
    response: models.OneToOneField[Response] = models.OneToOneField(
        Response,
        on_delete=models.CASCADE,
        related_name="program_feedback",
    )

    def __str__(self):
        return f"{self.program}: {self.response_id}"
