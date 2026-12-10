from dataclasses import dataclass

import graphene
from django.core.exceptions import SuspiciousOperation

from kompassi.core.middleware import RequestWithCache
from kompassi.core.models.person import Person
from kompassi.core.utils import normalize_whitespace

from ..models.universe import Universe
from .universe import UniverseType


@dataclass
class DimensionsProfileMeta:
    """
    Stand-in for GraphQL: there is nothing to store per person.
    """

    person: Person


class DimensionsProfileMetaType(graphene.ObjectType):
    @staticmethod
    def resolve_universes(meta: DimensionsProfileMeta, info):
        """
        Universes whose dimensions the current user may read, including non-public dimensions.
        These are the universes `copyDimensions` accepts as the source.
        Most recent events first.
        """
        request: RequestWithCache = info.context
        if request.user != meta.person.user:
            raise SuspiciousOperation("User mismatch")

        return Universe.with_queryable_dimensions(request)

    universes = graphene.NonNull(
        graphene.List(graphene.NonNull(UniverseType)),
        description=normalize_whitespace(resolve_universes.__doc__ or ""),
    )

    @staticmethod
    def resolve_universe(meta: DimensionsProfileMeta, info, scope_slug: str, universe_slug: str):
        """
        A single universe, or null if there is no such universe or the current user
        may not read its dimensions.
        """
        request: RequestWithCache = info.context
        if request.user != meta.person.user:
            raise SuspiciousOperation("User mismatch")

        universe = (
            Universe.objects.filter(scope__slug=scope_slug, slug=universe_slug)
            .select_related("scope__event", "scope__organization")
            .first()
        )
        if universe is None or not universe.can_dimensions_be_queried_by(request):
            return None

        return universe

    universe = graphene.Field(
        UniverseType,
        scope_slug=graphene.String(required=True),
        universe_slug=graphene.String(required=True),
        description=normalize_whitespace(resolve_universe.__doc__ or ""),
    )
