from datetime import timedelta

from django.conf import settings
from django.db import models, transaction
from django.template.loader import render_to_string
from django.utils import translation
from django.utils.timezone import now
from django.utils.translation import gettext as _

from kompassi.core.utils.cleanup import register_cleanup

from ..tasks import send_password_reset_email
from ..utils import url
from .one_time_code import OneTimeCode


class PasswordResetError(RuntimeError):
    pass


@register_cleanup(lambda qs: qs.filter(used_at__lt=now() - timedelta(days=30)))
class PasswordResetToken(OneTimeCode):
    message_task = send_password_reset_email

    ip_address = models.CharField(max_length=45, blank=True)  # IPv6

    def render_message_subject(self, request):
        with translation.override(self.email_language):
            password_reset = _("Password reset")
        return f"{settings.KOMPASSI_INSTALLATION_NAME}: {password_reset}"

    def render_message_body(self, request):
        vars = dict(link=request.build_absolute_uri(url("core_password_reset_view", self.code)))

        return render_to_string(f"emails/{self.email_language}/core_password_reset_message.eml", vars, request=request)

    @classmethod
    def reset_password(cls, code, new_password):
        with transaction.atomic():
            try:
                code = cls.objects.select_for_update(no_key=True).get(code=code, state="valid")
            except cls.DoesNotExist as dne:
                raise PasswordResetError("invalid_code") from dne

            code.mark_used()

            user = code.person.user
            user.set_password(new_password)
            user.save(update_fields=["password"])

            # the user's keypairs are encrypted with the user's password
            # so they can't be used if the user doesn't know their password
            user.keypairs.all().delete()

        return user
