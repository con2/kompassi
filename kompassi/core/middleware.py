"""
On-demand per-request cache facility.
Define cached items as cached_properties on PerEventCache or PerRequestCache.
"""

from __future__ import annotations

from enum import Enum
from functools import cached_property
from typing import TYPE_CHECKING

from django.http import HttpRequest

from kompassi.access.cbac import (
    HasImmutableScope,
    HasScope,
    HasScopeForeignKey,
    Operation,
    make_graphql_claims,
    raise_cbac_permission_denied,
)
from kompassi.core.models.event import Event
from kompassi.dimensions.utils.dimension_cache import DimensionCache

if TYPE_CHECKING:
    from kompassi.dimensions.models.dimension import Dimension
    from kompassi.dimensions.models.dimension_value import DimensionValue
    from kompassi.dimensions.models.universe import Universe
    from kompassi.dimensions.utils.dimension_value_usage import DimensionValueUsage


class EventCache:
    event: Event

    def __init__(self, event: Event):
        self.event = event


class UniverseCache:
    universe: Universe

    def __init__(self, universe: Universe):
        self.universe = universe

    @cached_property
    def dimension_value_usage(self) -> dict[int, dict[int, DimensionValueUsage]]:
        from kompassi.dimensions.utils.dimension_value_usage import DimensionValueUsage

        return DimensionValueUsage.for_universe(universe=self.universe)

    def is_dimension_value_in_use(self, value: DimensionValue) -> bool:
        return value.id in self.dimension_value_usage.get(value.dimension_id, {})

    def is_dimension_in_use(self, dimension: Dimension) -> bool:
        return dimension.id in self.dimension_value_usage

    @cached_property
    def dimension_cache(self) -> DimensionCache:
        return self.universe.preload_dimensions()

    @cached_property
    def annotations(self):
        return self.universe.annotations.all()


class RequestLocalCache:
    def __init__(self, request: HttpRequest):
        self.request = request
        self._event_cache: dict[str, EventCache] = {}
        self._universe_cache: dict[int, UniverseCache] = {}
        # event id -> UniverseCache
        self._program_universe_cache: dict[int, UniverseCache] = {}
        # Denials are memoized here and must never be added to granted_claimses: a denied
        # claim set that is a subset of a later one would grant the later one.
        self._cbac_results: dict[frozenset[tuple[str, str]], bool] = {}

    def for_event(self, event: Event) -> EventCache:
        if event.slug not in self._event_cache:
            self._event_cache[event.slug] = EventCache(event=event)
        return self._event_cache[event.slug]

    def for_universe(self, universe: Universe) -> UniverseCache:
        if universe.id not in self._universe_cache:
            self._universe_cache[universe.id] = UniverseCache(universe=universe)
        return self._universe_cache[universe.id]

    def for_program_universe(self, event: Event) -> UniverseCache:
        """
        To avoid O(n) queries to program.event.program_universe
        """
        if event.id not in self._program_universe_cache:
            universe = event.program_universe
            cache = UniverseCache(universe=universe)
            self._program_universe_cache[event.id] = cache
            self._universe_cache[universe.id] = cache
        return self._program_universe_cache[event.id]

    @cached_property
    def granted_claimses(self) -> tuple[frozenset[tuple[str, str]], ...]:
        from kompassi.access.models.cbac_entry import CBACEntry

        return tuple(
            frozenset(claims.items())
            for claims in CBACEntry.get_entries(self.request.user).values_list("claims", flat=True)
        )

    def has_cbac_permission(self, claims: dict[str, str]) -> bool:
        """
        If you are testing multiple permissions during a single request,
        use this method to cache permissions.
        """
        action_pairs = frozenset(claims.items())

        is_allowed = self._cbac_results.get(action_pairs)
        if is_allowed is None:
            is_allowed = any(granted.issubset(action_pairs) for granted in self.granted_claimses)
            self._cbac_results[action_pairs] = is_allowed

        return is_allowed

    def mock_permissions(self, *claimses: dict[str, str]) -> None:
        self.granted_claimses = tuple(frozenset(claims.items()) for claims in claimses)
        self._cbac_results.clear()

    def is_allowed(
        self,
        *,
        instance: HasScope | HasImmutableScope | HasScopeForeignKey,
        app: Enum | str,
        operation: Operation = "query",
        field: str = "self",
        **extra: str,
    ) -> bool:
        claims = make_graphql_claims(
            scope=instance.scope,  # type: ignore
            model=instance.__class__.__name__,
            operation=operation,
            app=app,
            field=field,
            **extra,
        )

        return self.has_cbac_permission(claims)

    def check_permission(
        self,
        *,
        instance: HasScope | HasImmutableScope | HasScopeForeignKey,
        app: Enum | str,
        operation: Operation = "query",
        field: str = "self",
        **extra: str,
    ):
        claims = make_graphql_claims(
            scope=instance.scope,  # type: ignore
            model=instance.__class__.__name__,
            operation=operation,
            app=app,
            field=field,
            **extra,
        )

        if not self.has_cbac_permission(claims):
            raise_cbac_permission_denied(self.request, claims)


class RequestWithCache(HttpRequest):
    """
    Use in annotations only, do not try to instantiate.
    """

    kompassi_cache: RequestLocalCache


def request_cache_middleware(get_response):
    def middleware(request: RequestWithCache):
        request.kompassi_cache = RequestLocalCache(request=request)
        return get_response(request)

    return middleware
