import graphene
from django.conf import settings

from kompassi.payments.models import PaymentsOrganizationMeta
from kompassi.payments.models.payments_organization_meta import META_DEFAULTS

from ..models.meta import TicketsV2EventMeta
from ..optimized_server.models.enums import PaymentProvider


def get_paytrail_settings(tickets_meta: TicketsV2EventMeta) -> PaymentsOrganizationMeta | None:
    """
    The organization's Paytrail credentials, if this event takes payments through Paytrail.
    None for events with another (or no) payment provider, and for organizations without credentials.
    """
    if tickets_meta.provider != PaymentProvider.PAYTRAIL:
        return None
    return tickets_meta.event.organization.payments_organization_meta


def can_update_secret_key(meta: PaymentsOrganizationMeta) -> bool:
    """
    Whether event admins may set the organization's Paytrail secret key.

    Not while the organization uses Paytrail's public test merchant: Paytrail refuses every real secret key
    for it, and only Kompassi support can set the merchant ID. In development (DEBUG) the test merchant is
    the norm and the Paytrail check is skipped, so the form stays usable there.
    """
    return settings.DEBUG or meta.checkout_merchant != META_DEFAULTS["checkout_merchant"]


class PaytrailSettingsType(graphene.ObjectType):
    """
    What event admins may see of the organization's Paytrail settings.

    NOTE: Deliberately not a DjangoObjectType and deliberately without the merchant ID.
    The Paytrail secret key is write-only: it must never be added as a field of any output type.
    """

    organization_name = graphene.NonNull(
        graphene.String,
        description="Name of the organization the payment settings (shared by all its events) belong to.",
    )
    organization_name_genitive = graphene.NonNull(
        graphene.String,
        description=(
            "The organization's name in the Finnish genitive (eg. 'Cosmocon ry:n'), "
            "for Finnish UI text. Empty if not set."
        ),
    )
    is_secret_set = graphene.NonNull(
        graphene.Boolean,
        description="Whether a Paytrail secret is stored. The secret itself can only be written, never read.",
    )
    can_update_secret_key = graphene.NonNull(
        graphene.Boolean,
        description=(
            "Whether the secret key can be set here. False while the organization uses Paytrail's public "
            "test merchant (except in development), whose merchant ID only Kompassi support can change."
        ),
    )

    @staticmethod
    def resolve_organization_name(meta: PaymentsOrganizationMeta, info):
        return meta.organization.name

    @staticmethod
    def resolve_organization_name_genitive(meta: PaymentsOrganizationMeta, info):
        return meta.organization.name_genitive

    @staticmethod
    def resolve_is_secret_set(meta: PaymentsOrganizationMeta, info):
        return bool(meta.checkout_password)

    @staticmethod
    def resolve_can_update_secret_key(meta: PaymentsOrganizationMeta, info):
        return can_update_secret_key(meta)
