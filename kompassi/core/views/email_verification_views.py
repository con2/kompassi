from django.conf import settings
from django.contrib import messages
from django.db import transaction
from django.shortcuts import redirect, render
from django.utils.translation import gettext_lazy as _
from django.views.decorators.http import require_http_methods, require_safe

from ..helpers import person_required
from ..models import EmailVerificationError, Person
from ..utils import url

EMAIL_VERIFICATION_ERROR_MESSAGES = dict(
    default=_("E-mail address verification failed. Please check the code."),
    wrong_person=_(
        "Please sign out and sign back in as the user whose e-mail address you are trying to verify, and then try again."
    ),
    code_not_valid=_("This verification link has already been used or revoked."),
    email_changed=_(
        "Your e-mail address has changed since the verification link was sent. Please use the most recent verification link you have received."
    ),
    already_verified=_("Your e-mail address has already been verified."),
)


@person_required
@require_safe
def core_email_verification_view(request, code):
    person = request.user.person

    try:
        with transaction.atomic():
            person.verify_email(code)
    except EmailVerificationError as e:
        reason = e.args[0]
        error_message = EMAIL_VERIFICATION_ERROR_MESSAGES.get(reason, EMAIL_VERIFICATION_ERROR_MESSAGES["default"])
        messages.error(request, error_message)
    else:
        messages.success(request, _("Thank you! Your e-mail address has now been verified."))

    return redirect("core_frontpage_view")


@person_required
@require_http_methods(["GET", "HEAD", "POST"])
def core_email_verification_request_view(request):
    person = request.user.person

    if person.is_email_verified:
        messages.error(request, _("Your e-mail address has already been verified."))
        return redirect("core_profile_view")

    if request.method == "POST":
        person.setup_email_verification(request)
        messages.info(request, _("A new verification link has been sent to you. Please check your e-mail."))

    vars = dict(
        code=person.pending_email_verification,
    )

    return render(request, "core_email_verification_request_view.pug", vars)


def remind_email_verification_if_needed(request, next=None):
    try:
        person = request.user.person
    except Person.DoesNotExist:
        return

    if person.is_email_verified:
        return

    if next and next.startswith("/profile/email/verify"):  # XXX hardcoded url fragment
        return

    if person.pending_email_verification:
        messages.warning(
            request,
            _(
                "Please remember to verify your e-mail address! A verification message has been sent "
                "to your e-mail. If the message has not arrived, you can also "
                '<a href="%(request_page_url)s">request a new verification message</a>.'
            )
            % dict(request_page_url=url("core_email_verification_request_view")),
        )
    else:
        messages.warning(
            request,
            # The Finnish translation needs the genitive, so it uses installation_name_genitive instead.
            _(
                "We ask all our users to verify their e-mail addresses. Some functions of "
                "%(installation_name)s require a verified e-mail address. You can get a verification "
                'link sent to your e-mail on the <a href="%(request_page_url)s">verification page</a>.'
            )
            % dict(
                request_page_url=url("core_email_verification_request_view"),
                installation_name=settings.KOMPASSI_INSTALLATION_NAME,
                installation_name_genitive=settings.KOMPASSI_INSTALLATION_NAME_GENITIVE,
            ),
        )
