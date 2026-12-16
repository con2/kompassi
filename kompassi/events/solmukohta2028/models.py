from django.db import models

from kompassi.labour.models import SignupExtraBase


class SignupExtra(SignupExtraBase):
    is_active = models.BooleanField(default=True)

    @classmethod
    def get_form_class(cls):
        from .forms import SignupExtraForm

        return SignupExtraForm

    @classmethod
    def get_programme_form_class(cls):
        raise NotImplementedError("Solmukohta 2028 does not support Programme V1")
