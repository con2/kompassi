import logging

import graphene
from django.db import transaction
from django.http import HttpRequest
from graphql import GraphQLError

from kompassi.access.cbac import graphql_check_model, raise_cbac_permission_denied
from kompassi.core.models.event import Event
from kompassi.event_log_v2.utils.emit import emit
from kompassi.payments.models import PaymentsOrganizationMeta

from ...models.meta import TicketsV2EventMeta
from ...providers.paytrail import (
    InvalidPaytrailSecret,
    PaytrailCheckFailed,
    PaytrailUnreachable,
    check_paytrail_credentials,
)
from ..errors import (
    INVALID_PAYTRAIL_SECRET_INPUT,
    PAYMENTS_NOT_CONFIGURED,
    PAYTRAIL_MERCHANT_CHANGED,
    PAYTRAIL_SECRET_REFUSED,
    PAYTRAIL_TEST_MERCHANT,
    PAYTRAIL_UNREACHABLE,
)
from ..paytrail_settings import PaytrailSettingsType, can_update_secret_key, get_paytrail_settings

logger = logging.getLogger(__name__)

MAX_SECRET_LENGTH = 255  # PaymentsOrganizationMeta.checkout_password.max_length


class UpdatePaytrailSecretInput(graphene.InputObjectType):
    event_slug = graphene.String(required=True)
    secret = graphene.String(required=True)


class UpdatePaytrailSecret(graphene.Mutation):
    """
    Replaces the Paytrail secret of the organization the event belongs to. The secret is write-only:
    it is never returned, logged or put in the event log.

    Unlike `provider` (see UpdateTicketsPreferences), this is settable by event admins because only the
    secret can be changed, never the merchant ID, and a secret Paytrail does not accept is never saved.

    The secret belongs to the organization, so it applies to all events of the organization.
    """

    class Arguments:
        input = UpdatePaytrailSecretInput(required=True)

    paytrail_settings = graphene.Field(PaytrailSettingsType)

    # NOTE: not @transaction.atomic: only the save and emit below are in a transaction,
    # so that no transaction stays open during the call to Paytrail.
    @staticmethod
    def mutate(
        root,
        info,
        input: UpdatePaytrailSecretInput,
    ):
        request: HttpRequest = info.context

        event = Event.objects.select_related("organization").filter(slug=input.event_slug).first()
        if event is None:
            # Same denial as a failed access check, so that slugs cannot be probed.
            raise_cbac_permission_denied(
                request,
                dict(
                    operation="update",
                    app="tickets_v2",
                    model=PaymentsOrganizationMeta.__name__,
                    field="checkout_password",
                    view="graphql",
                ),
            )

        organization = event.organization
        graphql_check_model(
            PaymentsOrganizationMeta,
            organization.scope,
            info,
            app="tickets_v2",
            operation="update",
            field="checkout_password",
        )

        tickets_meta = TicketsV2EventMeta.objects.filter(event=event).first()
        meta = get_paytrail_settings(tickets_meta) if tickets_meta else None
        if meta is None:
            raise GraphQLError(
                "This event does not take payments through Paytrail, or the organization has no Paytrail "
                "credentials. Contact Kompassi support.",
                extensions={"code": PAYMENTS_NOT_CONFIGURED},
            )

        if not can_update_secret_key(meta):
            # A real secret never matches the public test merchant ID, so Paytrail would refuse it
            # with a misleading "wrong secret". The merchant ID is support-only.
            raise GraphQLError(
                "This organization uses Paytrail's public test merchant. "
                "Contact Kompassi support to set your merchant ID.",
                extensions={"code": PAYTRAIL_TEST_MERCHANT},
            )

        secret: str = input.secret.strip()  # type: ignore
        if not secret or len(secret) > MAX_SECRET_LENGTH or any(c.isspace() for c in secret):
            raise GraphQLError(
                f"The secret must be 1-{MAX_SECRET_LENGTH} characters with no spaces.",
                extensions={"code": INVALID_PAYTRAIL_SECRET_INPUT},
            )

        try:
            check_paytrail_credentials(meta.checkout_merchant, secret)
        except (InvalidPaytrailSecret, PaytrailCheckFailed) as e:
            raise GraphQLError(
                f"Paytrail did not accept this secret for merchant {meta.checkout_merchant}. "
                "Check that you copied the whole secret. If it is correct, contact Kompassi support.",
                extensions={"code": PAYTRAIL_SECRET_REFUSED},
            ) from e
        except PaytrailUnreachable as e:
            raise GraphQLError(
                "Could not reach Paytrail. Nothing was saved. Try again in a few minutes.",
                extensions={"code": PAYTRAIL_UNREACHABLE},
            ) from e

        checked_merchant = meta.checkout_merchant
        with transaction.atomic():
            meta = PaymentsOrganizationMeta.objects.select_for_update().get(pk=meta.pk)
            if meta.checkout_merchant != checked_merchant:
                # The merchant ID was changed (by support) during the Paytrail call,
                # so the secret was checked against the wrong merchant.
                raise GraphQLError(
                    "The merchant ID changed while the secret was being checked. Nothing was saved. Try again.",
                    extensions={"code": PAYTRAIL_MERCHANT_CHANGED},
                )

            meta.checkout_password = secret
            meta.save(update_fields=["checkout_password"])

            # NOTE: never pass the secret to emit()
            emit(
                "tickets_v2.paytrail_secret.updated",
                request=request,
                organization=organization.slug,
                event=event.slug,
            )

        return UpdatePaytrailSecret(paytrail_settings=meta)  # type: ignore
