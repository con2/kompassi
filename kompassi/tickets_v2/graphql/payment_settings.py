import graphene
from django.conf import settings

from kompassi.payments.models import PaymentsOrganizationMeta
from kompassi.payments.models.payments_organization_meta import META_DEFAULTS


def is_test_merchant(meta: PaymentsOrganizationMeta) -> bool:
    """
    Whether the organization still uses Paytrail's public test merchant, so no real payments can be taken
    and no real secret can be set. Always false with DEBUG on, where the test merchant is the norm.
    """
    return not settings.DEBUG and meta.checkout_merchant == META_DEFAULTS["checkout_merchant"]


class PaymentSettingsType(graphene.ObjectType):
    """
    What event admins may see of the organization's payment settings.

    NOTE: Deliberately not a DjangoObjectType and deliberately without the merchant ID.
    The Paytrail secret is write-only: it must never be added as a field of any output type.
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
    is_test_merchant = graphene.NonNull(
        graphene.Boolean,
        description=(
            "Whether the organization uses Paytrail's public test merchant, so no real payments can be taken. "
            "The merchant ID can only be changed by Kompassi support. Always false in development (DEBUG)."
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
    def resolve_is_test_merchant(meta: PaymentsOrganizationMeta, info):
        return is_test_merchant(meta)
