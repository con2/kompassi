import graphene

from kompassi.access.graphql.mutations.sudo_cbac import SudoCbac
from kompassi.core.graphql.admin import AdminType
from kompassi.core.graphql.event_full import FullEventType
from kompassi.core.graphql.mutations.confirm_email import ConfirmEmail
from kompassi.core.graphql.mutations.merge_people import MergePeople
from kompassi.core.graphql.profile_own import OwnProfileType
from kompassi.core.models import Event, Person
from kompassi.core.reports.kompassi_stats import kompassi_stats_reports
from kompassi.core.utils import normalize_whitespace
from kompassi.dimensions.graphql.mutations.copy_dimensions import CopyDimensions
from kompassi.dimensions.graphql.mutations.delete_dimension import DeleteDimension
from kompassi.dimensions.graphql.mutations.delete_dimension_value import DeleteDimensionValue
from kompassi.dimensions.graphql.mutations.put_dimension import PutDimension
from kompassi.dimensions.graphql.mutations.put_dimension_value import PutDimensionValue
from kompassi.dimensions.graphql.mutations.put_universe_annotation import PutUniverseAnnotation
from kompassi.forms.graphql.mutations.create_survey import CreateSurvey
from kompassi.forms.graphql.mutations.create_survey_language import CreateSurveyLanguage
from kompassi.forms.graphql.mutations.create_survey_response import CreateSurveyResponse
from kompassi.forms.graphql.mutations.delete_survey import DeleteSurvey
from kompassi.forms.graphql.mutations.delete_survey_language import DeleteSurveyLanguage
from kompassi.forms.graphql.mutations.delete_survey_responses import DeleteSurveyResponses
from kompassi.forms.graphql.mutations.generate_key_pair import GenerateKeyPair
from kompassi.forms.graphql.mutations.init_file_upload import InitFileUpload
from kompassi.forms.graphql.mutations.promote_field_to_dimension import PromoteFieldToDimension
from kompassi.forms.graphql.mutations.revoke_key_pair import RevokeKeyPair
from kompassi.forms.graphql.mutations.subscriptions import SubscribeToSurveyResponses, UnsubscribeFromSurveyResponses
from kompassi.forms.graphql.mutations.survey_access import GrantSurveyAccess, RevokeSurveyAccess
from kompassi.forms.graphql.mutations.update_form import UpdateForm
from kompassi.forms.graphql.mutations.update_form_fields import UpdateFormFields
from kompassi.forms.graphql.mutations.update_response_dimensions import UpdateResponseDimensions
from kompassi.forms.graphql.mutations.update_survey import UpdateSurvey
from kompassi.forms.graphql.mutations.update_survey_default_dimensions import UpdateSurveyDefaultDimensions
from kompassi.involvement.graphql.mutations.accept_invitation import AcceptInvitation
from kompassi.involvement.graphql.mutations.create_registry import CreateRegistry
from kompassi.involvement.graphql.mutations.delete_invitation import DeleteInvitation
from kompassi.involvement.graphql.mutations.delete_registry import DeleteRegistry
from kompassi.involvement.graphql.mutations.resend_invitation import ResendInvitation
from kompassi.involvement.graphql.mutations.update_involvement_dimensions import UpdateInvolvementDimensions
from kompassi.involvement.graphql.mutations.update_involvement_perks import UpdateInvolvementPerks
from kompassi.involvement.graphql.mutations.update_involvement_preferences import UpdateInvolvementPreferences
from kompassi.involvement.graphql.mutations.update_registry import UpdateRegistry
from kompassi.involvement.graphql.registry_limited import LimitedRegistryType
from kompassi.involvement.models.registry import Registry
from kompassi.messages_v2.graphql.mutations.create_message import CreateMessage
from kompassi.messages_v2.graphql.mutations.create_message_reply_to import CreateMessageReplyTo
from kompassi.messages_v2.graphql.mutations.delete_message import DeleteMessage
from kompassi.messages_v2.graphql.mutations.delete_message_reply_to import DeleteMessageReplyTo
from kompassi.messages_v2.graphql.mutations.expire_message import ExpireMessage
from kompassi.messages_v2.graphql.mutations.send_message import SendMessage
from kompassi.messages_v2.graphql.mutations.update_message import UpdateMessage
from kompassi.messages_v2.graphql.mutations.update_message_reply_to import UpdateMessageReplyTo
from kompassi.program_v2.graphql.mutations.accept_program_offer import AcceptProgramOffer
from kompassi.program_v2.graphql.mutations.cancel_program import CancelProgram
from kompassi.program_v2.graphql.mutations.cancel_program_offer import CancelProgramOffer
from kompassi.program_v2.graphql.mutations.create_program import CreateProgram
from kompassi.program_v2.graphql.mutations.create_program_form import CreateProgramForm
from kompassi.program_v2.graphql.mutations.delete_program_host import DeleteProgramHost
from kompassi.program_v2.graphql.mutations.delete_program_offers import DeleteProgramOffers
from kompassi.program_v2.graphql.mutations.delete_schedule_item import DeleteScheduleItem
from kompassi.program_v2.graphql.mutations.favorites import (
    MarkProgramAsFavorite,
    MarkScheduleItemAsFavorite,
    UnmarkProgramAsFavorite,
    UnmarkScheduleItemAsFavorite,
)
from kompassi.program_v2.graphql.mutations.feedback import CreateProgramFeedback
from kompassi.program_v2.graphql.mutations.invite_program_host import InviteProgramHost
from kompassi.program_v2.graphql.mutations.put_schedule_item import PutScheduleItem
from kompassi.program_v2.graphql.mutations.restore_program import RestoreProgram
from kompassi.program_v2.graphql.mutations.update_program import UpdateProgram
from kompassi.program_v2.graphql.mutations.update_program_annotations import UpdateProgramAnnotations
from kompassi.program_v2.graphql.mutations.update_program_dimensions import UpdateProgramDimensions
from kompassi.program_v2.graphql.mutations.update_program_form import UpdateProgramForm
from kompassi.program_v2.graphql.mutations.update_program_preferences import UpdateProgramPreferences
from kompassi.reports.graphql.report import ReportType
from kompassi.tickets_v2.graphql.mutations.cancel_and_refund_order import CancelAndRefundOrder
from kompassi.tickets_v2.graphql.mutations.cancel_own_unpaid_order import CancelOwnUnpaidOrder
from kompassi.tickets_v2.graphql.mutations.confirm_order_cancellation import ConfirmOrderCancellation
from kompassi.tickets_v2.graphql.mutations.create_order import CreateOrder
from kompassi.tickets_v2.graphql.mutations.create_product import CreateProduct
from kompassi.tickets_v2.graphql.mutations.create_quota import CreateQuota
from kompassi.tickets_v2.graphql.mutations.delete_product import DeleteProduct
from kompassi.tickets_v2.graphql.mutations.delete_quota import DeleteQuota
from kompassi.tickets_v2.graphql.mutations.fulfil_order import FulfilOrder
from kompassi.tickets_v2.graphql.mutations.reorder_products import ReorderProducts
from kompassi.tickets_v2.graphql.mutations.request_order_cancellation import RequestOrderCancellation
from kompassi.tickets_v2.graphql.mutations.resend_order_confirmation import ResendOrderConfirmation
from kompassi.tickets_v2.graphql.mutations.update_order import UpdateOrder
from kompassi.tickets_v2.graphql.mutations.update_paytrail_secret import UpdatePaytrailSecret
from kompassi.tickets_v2.graphql.mutations.update_product import UpdateProduct
from kompassi.tickets_v2.graphql.mutations.update_quota import UpdateQuota
from kompassi.tickets_v2.graphql.mutations.update_tickets_preferences import UpdateTicketsPreferences

from .language import DEFAULT_LANGUAGE, Language


class LanguageType(graphene.ObjectType):
    code = graphene.String()
    name = graphene.String(lang=graphene.String())

    @staticmethod
    def resolve_name(
        language: Language,
        info,
        lang: str = DEFAULT_LANGUAGE,
    ):
        if lang == "fi":
            return language.name_fi
        else:
            return language.name_en


class Query(graphene.ObjectType):
    @staticmethod
    def resolve_event(root, info, slug: str):
        return Event.objects.filter(slug=slug).first()

    event = graphene.Field(FullEventType, slug=graphene.String(required=True))

    @staticmethod
    def resolve_profile(root, info):
        if not info.context.user.is_authenticated:
            return None

        try:
            return info.context.user.person
        except Person.DoesNotExist:
            return None

    profile = graphene.Field(OwnProfileType)

    @staticmethod
    def resolve_user_registry(root, info):
        """
        Returns the registry that hosts the personal data of
        all users of Kompassi.
        """
        return Registry.get_user_registry()

    user_registry = graphene.NonNull(
        LimitedRegistryType,
        description=normalize_whitespace(resolve_user_registry.__doc__ or ""),
    )

    @staticmethod
    def resolve_kompassi_stats(root, info, lang: str = DEFAULT_LANGUAGE):
        """
        Site-wide statistics about Kompassi, combining V1 and V2 figures.
        """
        return kompassi_stats_reports(lang)

    kompassi_stats = graphene.NonNull(
        graphene.List(graphene.NonNull(ReportType)),
        lang=graphene.String(default_value=DEFAULT_LANGUAGE),
        description=normalize_whitespace(resolve_kompassi_stats.__doc__ or ""),
    )

    @staticmethod
    def resolve_admin(root, info):
        """
        Site-wide administration. Reachable only with admin CBAC claims, which
        a superuser obtains via sudo.
        """
        return AdminType()

    admin = graphene.NonNull(
        AdminType,
        description=normalize_whitespace(resolve_admin.__doc__ or ""),
    )


class Mutation(graphene.ObjectType):
    # Access
    sudo_cbac = SudoCbac.Field()

    # Core
    confirm_email = ConfirmEmail.Field()
    merge_people = MergePeople.Field()

    # Forms
    create_survey = CreateSurvey.Field()
    update_survey = UpdateSurvey.Field()
    delete_survey = DeleteSurvey.Field()
    update_survey_default_dimensions = UpdateSurveyDefaultDimensions.Field()

    create_survey_language = CreateSurveyLanguage.Field()
    update_form = UpdateForm.Field()
    update_form_fields = UpdateFormFields.Field()
    delete_survey_language = DeleteSurveyLanguage.Field()
    promote_field_to_dimension = PromoteFieldToDimension.Field()

    create_survey_response = CreateSurveyResponse.Field()
    update_response_dimensions = UpdateResponseDimensions.Field()
    delete_survey_responses = DeleteSurveyResponses.Field()

    grant_survey_access = GrantSurveyAccess.Field()
    revoke_survey_access = RevokeSurveyAccess.Field()

    init_file_upload = InitFileUpload.Field()

    generate_key_pair = GenerateKeyPair.Field()
    revoke_key_pair = RevokeKeyPair.Field()

    # Dimensions
    put_dimension = PutDimension.Field()
    delete_dimension = DeleteDimension.Field()
    copy_dimensions = CopyDimensions.Field()

    put_dimension_value = PutDimensionValue.Field()
    delete_dimension_value = DeleteDimensionValue.Field()

    put_universe_annotation = PutUniverseAnnotation.Field()

    # Involvement
    accept_invitation = AcceptInvitation.Field()
    delete_invitation = DeleteInvitation.Field()
    resend_invitation = ResendInvitation.Field()

    update_involvement_dimensions = UpdateInvolvementDimensions.Field()
    update_involvement_perks = UpdateInvolvementPerks.Field()
    update_involvement_preferences = UpdateInvolvementPreferences.Field()

    create_registry = CreateRegistry.Field()
    update_registry = UpdateRegistry.Field()
    delete_registry = DeleteRegistry.Field()

    # Program v2
    mark_program_as_favorite = MarkProgramAsFavorite.Field()
    unmark_program_as_favorite = UnmarkProgramAsFavorite.Field()
    mark_schedule_item_as_favorite = MarkScheduleItemAsFavorite.Field()
    unmark_schedule_item_as_favorite = UnmarkScheduleItemAsFavorite.Field()

    create_program_feedback = CreateProgramFeedback.Field()

    subscribe_to_survey_responses = SubscribeToSurveyResponses.Field()
    unsubscribe_from_survey_responses = UnsubscribeFromSurveyResponses.Field()

    create_program_form = CreateProgramForm.Field()
    update_program_form = UpdateProgramForm.Field()
    update_program_preferences = UpdateProgramPreferences.Field()

    accept_program_offer = AcceptProgramOffer.Field()
    cancel_program_offer = CancelProgramOffer.Field()
    delete_program_offers = DeleteProgramOffers.Field()

    create_program = CreateProgram.Field()
    update_program = UpdateProgram.Field()
    update_program_annotations = UpdateProgramAnnotations.Field()
    update_program_dimensions = UpdateProgramDimensions.Field()
    cancel_program = CancelProgram.Field()
    restore_program = RestoreProgram.Field()

    invite_program_host = InviteProgramHost.Field()
    delete_program_host = DeleteProgramHost.Field()

    # Messages v2
    create_message = CreateMessage.Field()
    update_message = UpdateMessage.Field()
    send_message = SendMessage.Field()
    expire_message = ExpireMessage.Field()
    delete_message = DeleteMessage.Field()

    create_message_reply_to = CreateMessageReplyTo.Field()
    update_message_reply_to = UpdateMessageReplyTo.Field()
    delete_message_reply_to = DeleteMessageReplyTo.Field()

    put_schedule_item = PutScheduleItem.Field()
    delete_schedule_item = DeleteScheduleItem.Field()

    # Tickets v2
    create_product = CreateProduct.Field()
    update_product = UpdateProduct.Field()
    delete_product = DeleteProduct.Field()
    reorder_products = ReorderProducts.Field()

    create_quota = CreateQuota.Field()
    update_quota = UpdateQuota.Field()
    delete_quota = DeleteQuota.Field()

    create_order = CreateOrder.Field()
    update_order = UpdateOrder.Field()
    resend_order_confirmation = ResendOrderConfirmation.Field()
    cancel_and_refund_order = CancelAndRefundOrder.Field()
    cancel_own_unpaid_order = CancelOwnUnpaidOrder.Field()
    fulfil_order = FulfilOrder.Field()

    request_order_cancellation = RequestOrderCancellation.Field()
    confirm_order_cancellation = ConfirmOrderCancellation.Field()
    update_tickets_preferences = UpdateTicketsPreferences.Field()
    update_paytrail_secret = UpdatePaytrailSecret.Field()


schema = graphene.Schema(query=Query, mutation=Mutation)
