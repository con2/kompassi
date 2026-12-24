import graphene
from graphene_django import DjangoObjectType

from kompassi.access.cbac import make_graphql_claims, raise_cbac_permission_denied
from kompassi.core.middleware import RequestWithCache
from kompassi.graphql_api.language import DEFAULT_LANGUAGE

from ..models.universe import Universe
from .dimension_full import FullDimensionType
from .enums import DimensionAppType


class UniverseType(DjangoObjectType):
    class Meta:
        model = Universe
        fields = ("slug",)

    app = graphene.NonNull(DimensionAppType)

    @staticmethod
    def resolve_scope_slug(universe: Universe, info):
        return universe.scope.slug

    scope_slug = graphene.NonNull(graphene.String)

    @staticmethod
    def resolve_scope_name(universe: Universe, info):
        return universe.scope.name

    scope_name = graphene.NonNull(graphene.String)

    @staticmethod
    def resolve_title(universe: Universe, info, lang: str = DEFAULT_LANGUAGE):
        """
        Tells the universe apart from the other universes of its scope: the title of the
        survey for a survey universe, otherwise the name of the app.
        """
        return universe.get_title(lang)

    title = graphene.NonNull(
        graphene.String,
        lang=graphene.String(),
        description=resolve_title.__doc__,
    )

    @staticmethod
    def resolve_dimensions(universe: Universe, info):
        """
        All dimensions of the universe, including non-public ones. Authorization required.
        """
        request: RequestWithCache = info.context

        if not universe.can_dimensions_be_queried_by(request):
            raise_cbac_permission_denied(
                request,
                make_graphql_claims(
                    scope=universe.scope,
                    operation="query",
                    app=universe.app,
                    model=Universe.__name__,
                    field="dimensions",
                    **universe.access_root_claims,
                ),
            )

        return universe.dimensions.all().order_by("order", "slug")

    dimensions = graphene.NonNull(
        graphene.List(graphene.NonNull(FullDimensionType)),
        description=resolve_dimensions.__doc__,
    )
