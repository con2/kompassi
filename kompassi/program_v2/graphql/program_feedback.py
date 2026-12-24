import graphene
from graphene.types.generic import GenericScalar

from kompassi.graphql_api.utils import resolve_local_datetime_field

from ..models.program_feedback import ProgramFeedback


class ProgramFeedbackType(graphene.ObjectType):
    """
    Feedback given to a program item, as shown to its hosts.

    Must never expose the respondent, the IP address or the id of the response,
    whatever the anonymity setting of the feedback form: the audience gives feedback
    trusting that the host cannot tell who gave it.
    """

    @staticmethod
    def resolve_created_at(feedback: ProgramFeedback, info):
        return resolve_local_datetime_field("revision_created_at")(feedback.response, info)

    created_at = graphene.NonNull(graphene.DateTime)

    @staticmethod
    def resolve_language(feedback: ProgramFeedback, info):
        return feedback.response.form.language

    language = graphene.NonNull(
        graphene.String,
        description="Language code of the form used to give this feedback.",
    )

    @staticmethod
    def resolve_values(feedback: ProgramFeedback, info):
        return feedback.response.get_processed_form_data()[0]

    values = graphene.NonNull(GenericScalar)

    @staticmethod
    def resolve_fields(feedback: ProgramFeedback, info):
        return feedback.response.form.cached_enriched_fields

    fields = graphene.NonNull(
        GenericScalar,
        description="Fields of the language version of the form this feedback was given with.",
    )
