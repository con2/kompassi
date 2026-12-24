from datetime import timedelta
from types import SimpleNamespace

import pytest
from django.test import RequestFactory
from django.utils.timezone import now

from kompassi.access.models.cbac_entry import CBACEntry
from kompassi.core.middleware import RequestLocalCache
from kompassi.core.models.event import Event
from kompassi.core.models.person import Person
from kompassi.event_log_v2.models.entry import Entry
from kompassi.forms.models.survey import Survey
from kompassi.graphql_api.schema import schema
from kompassi.involvement.models.enums import InvolvementType
from kompassi.involvement.models.involvement import Involvement
from kompassi.involvement.models.registry import Registry
from kompassi.program_v2.models.meta import ProgramV2EventMeta

from .models.dimension import Dimension
from .models.dimension_dto import DimensionDTO
from .models.dimension_value_dto import DimensionValueDTO
from .models.enums import DimensionApp
from .models.universe import Universe
from .utils import copy_dimensions as copy_dimensions_module
from .utils.copy_dimensions import CopyDimensionSkipReason, MergedDimension, SkippedDimension, copy_dimensions

UNIVERSES_QUERY = """
query Universes {
  profile {
    dimensions {
      universes {
        scopeSlug
        slug
        title
        dimensions {
          slug
        }
      }
    }
  }
}
"""

UNIVERSE_QUERY = """
query Universe($scopeSlug: String!, $universeSlug: String!) {
  profile {
    dimensions {
      universe(scopeSlug: $scopeSlug, universeSlug: $universeSlug) {
        slug
      }
    }
  }
}
"""

COPY_DIMENSIONS_MUTATION = """
mutation CopyDimensions($input: CopyDimensionsInput!) {
  copyDimensions(input: $input) {
    created
    merged {
      slug
      valuesAdded
    }
    skipped {
      slug
      reason
    }
  }
}
"""


def _request(user):
    request = RequestFactory().post("/graphql")
    request.user = user
    request.kompassi_cache = RequestLocalCache(request)  # type: ignore
    return request


def _request_with_permissions(*claimses: dict[str, str]):
    cache = RequestLocalCache(None)  # type: ignore
    cache.mock_permissions(*claimses)
    return SimpleNamespace(user=None, kompassi_cache=cache)


def _program_universe(event: Event) -> Universe:
    ProgramV2EventMeta.objects.get_or_create(
        event=event,
        defaults=dict(
            admin_group=ProgramV2EventMeta.get_or_create_groups(event, ("admins",))[0],
            default_registry=Registry.get_or_create_dummy()[0],
        ),
    )
    return event.program_universe


def _universe_key(universe: Universe) -> tuple[str, str]:
    return universe.scope.slug, universe.slug


def _listed_universes(user) -> set[tuple[str, str]]:
    result = schema.execute(UNIVERSES_QUERY, None, _request(user))
    assert not result.errors
    return {(universe["scopeSlug"], universe["slug"]) for universe in result.data["profile"]["dimensions"]["universes"]}


def _copy(user, source: Universe, target: Universe, dimension_slugs: list[str]):
    return schema.execute(
        COPY_DIMENSIONS_MUTATION,
        None,
        _request(user),
        variable_values=dict(
            input=dict(
                sourceScopeSlug=source.scope.slug,
                sourceUniverseSlug=source.slug,
                targetScopeSlug=target.scope.slug,
                targetUniverseSlug=target.slug,
                dimensionSlugs=dimension_slugs,
            )
        ),
    )


@pytest.fixture
def access_fixture(db):
    """
    Two events of the same organization, each with a program universe, an involvement
    universe and survey universes, and three users:

    - program_admin has event-wide program rights in `event` only
    - grantee has per-survey grants to survey-a and survey-b of `event`
    - nobody has no rights
    """
    Entry.ensure_partitions()

    event, _ = Event.get_or_create_dummy()
    other_event, _ = Event.get_or_create_dummy(name="Another dummy event")
    organization = event.organization

    for an_event in (event, other_event):
        assert _program_universe(an_event)
        assert an_event.involvement_universe

    survey_a = Survey.objects.create(event=event, slug="survey-a")
    survey_b = Survey.objects.create(event=event, slug="survey-b")
    Survey.objects.create(event=event, slug="survey-c")
    Survey.objects.create(event=other_event, slug="survey-d")

    valid = dict(valid_from=now(), valid_until=now() + timedelta(days=180))

    program_admin, _ = Person.get_or_create_dummy(superuser=False)
    CBACEntry.objects.create(
        user=program_admin.user,
        claims={"organization": organization.slug, "event": event.slug, "app": "program_v2"},
        **valid,
    )

    survey_manager = Person.objects.create(
        first_name="Survey",
        surname="Manager",
        email="survey.manager@example.com",
        user=program_admin.user.__class__.objects.create(username="survey-manager"),
    )
    CBACEntry.objects.create(
        user=survey_manager.user,
        claims={"organization": organization.slug, "app": "forms"},
        **valid,
    )

    grantee, _ = Person.get_or_create_dummy(superuser=False, another=True)
    registry, _ = Registry.get_or_create_dummy()
    Involvement.objects.create(
        universe=event.involvement_universe,
        person=grantee,
        app=DimensionApp.FORMS,
        type=InvolvementType.SURVEY_RESPONSE,
        registry=registry,
        is_active=True,
    )
    for survey in (survey_a, survey_b):
        survey.workflow.grant_access(grantee, _request(survey_manager.user))

    nobody = Person.objects.create(
        first_name="No",
        surname="Body",
        email="nobody@example.com",
        user=program_admin.user.__class__.objects.create(username="nobody"),
    )

    return SimpleNamespace(
        event=event,
        other_event=other_event,
        survey_a=survey_a,
        survey_b=survey_b,
        program_admin=program_admin.user,
        grantee=grantee.user,
        nobody=nobody.user,
    )


def test_listed_universes_are_exactly_those_the_user_may_query(access_fixture):
    f = access_fixture

    assert _listed_universes(f.program_admin) == {_universe_key(f.event.program_universe)}
    assert _listed_universes(f.grantee) == {_universe_key(f.survey_a.universe), _universe_key(f.survey_b.universe)}
    assert _listed_universes(f.nobody) == set()


def test_copy_accepts_as_source_exactly_the_listed_universes(access_fixture):
    """
    The picker (profile.dimensions.universes), the single universe lookup and the
    copyDimensions mutation must agree on which universes the user may copy from.
    """
    f = access_fixture
    all_universes = list(Universe.objects.all())
    assert len(all_universes) == 8

    # Somewhere to copy into, so that a refusal can only be about the source.
    target_survey = Survey.objects.create(event=f.other_event, slug="target-survey")
    target = target_survey.universe

    for user in (f.program_admin, f.grantee, f.nobody):
        CBACEntry.objects.create(
            user=user,
            claims={
                "organization": f.other_event.organization.slug,
                "event": f.other_event.slug,
                "app": "forms",
                "universe": target.slug,
                "operation": "create",
            },
            valid_from=now(),
            valid_until=now() + timedelta(days=1),
        )
        listed = _listed_universes(user)

        for source in all_universes:
            is_listed = _universe_key(source) in listed

            lookup = schema.execute(
                UNIVERSE_QUERY,
                None,
                _request(user),
                variable_values=dict(scopeSlug=source.scope.slug, universeSlug=source.slug),
            )
            assert not lookup.errors
            assert (lookup.data["profile"]["dimensions"]["universe"] is not None) == is_listed

            result = _copy(user, source, target, [])
            if is_listed:
                assert not result.errors, (user, source)
            else:
                assert result.errors, (user, source)
                assert "source universe" in result.errors[0].message


def test_copy_refuses_target_without_create_rights(access_fixture):
    f = access_fixture
    source = f.event.program_universe
    DimensionDTO(slug="genre", title=dict(en="Genre")).save(source)

    result = _copy(f.program_admin, source, f.other_event.program_universe, ["genre"])

    assert result.errors
    assert "cannot create dimensions" in result.errors[0].message
    assert not f.other_event.program_universe.dimensions.filter(slug="genre").exists()


def test_copy_refuses_copying_a_universe_into_itself(access_fixture):
    f = access_fixture
    source = f.event.program_universe

    assert _copy(f.program_admin, source, source, []).errors


@pytest.fixture
def program_universes(db):
    event, _ = Event.get_or_create_dummy()
    other_event, _ = Event.get_or_create_dummy(name="Another dummy event")
    return _program_universe(event), _program_universe(other_event)


def _value_slugs(universe: Universe, dimension_slug: str) -> set[str]:
    return set(universe.dimensions.get(slug=dimension_slug).values.values_list("slug", flat=True))


@pytest.mark.django_db
def test_copy_creates_missing_dimension_without_technical_values(program_universes):
    source, target = program_universes
    DimensionDTO(
        slug="genre",
        title=dict(en="Genre", fi="Genre"),
        is_multi_value=True,
        choices=[
            DimensionValueDTO(slug="horror", title=dict(en="Horror"), color="Red"),
            DimensionValueDTO(slug="comedy", title=dict(en="Comedy")),
            DimensionValueDTO(slug="managed-by-code", title=dict(en="Managed by code"), is_technical=True),
        ],
    ).save(source)
    DimensionDTO(slug="existing-user-dimension", title=dict(en="Existing"), order=40).save(target)

    result = copy_dimensions(source, target, ["genre"], _request_with_permissions(dict(app="program_v2")))  # type: ignore

    assert result.created == ["genre"]
    assert result.merged == []
    assert result.skipped == []

    genre = target.dimensions.get(slug="genre")
    assert genre.title_en == "Genre"
    assert genre.is_multi_value
    assert not genre.is_technical
    assert _value_slugs(target, "genre") == {"horror", "comedy"}
    assert genre.values.get(slug="horror").color == "Red"

    # after the user defined dimensions of the target, before its trailing technical ones
    assert 40 < genre.order < target.dimensions.get(slug="room").order


@pytest.mark.django_db
def test_copy_merges_into_dimension_created_concurrently(program_universes, monkeypatch):
    source, target = program_universes
    DimensionDTO(
        slug="genre",
        title=dict(en="Genre"),
        is_multi_value=True,
        choices=[
            DimensionValueDTO(slug="horror", title=dict(en="Horror")),
            DimensionValueDTO(slug="comedy", title=dict(en="Comedy")),
        ],
    ).save(source)

    get_target_dimensions = copy_dimensions_module._get_target_dimensions

    def get_target_dimensions_then_lose_race(target, dimension_slugs):
        # someone else creates the dimension after the copy has read the target without it
        target_dimensions = get_target_dimensions(target, dimension_slugs)
        DimensionDTO(
            slug="genre",
            title=dict(en="Their genre"),
            choices=[DimensionValueDTO(slug="horror", title=dict(en="Their horror"))],
        ).save(target)
        return target_dimensions

    monkeypatch.setattr(copy_dimensions_module, "_get_target_dimensions", get_target_dimensions_then_lose_race)

    result = copy_dimensions(source, target, ["genre"], _request_with_permissions(dict(app="program_v2")))  # type: ignore

    assert result.created == []
    assert result.merged == [MergedDimension("genre", 1)]

    genre = target.dimensions.get(slug="genre")
    assert genre.title_en == "Their genre"
    assert not genre.is_multi_value
    assert genre.values.get(slug="horror").title_en == "Their horror"
    assert _value_slugs(target, "genre") == {"horror", "comedy"}


@pytest.mark.django_db
def test_copy_merges_missing_values_into_existing_dimension(program_universes):
    source, target = program_universes
    room_dto = DimensionDTO.from_dimension(source.dimensions.get(slug="room"))
    room_dto.model_copy(
        update=dict(
            choices=[
                DimensionValueDTO(slug="main-hall", title=dict(en="Main hall (last year)")),
                DimensionValueDTO(slug="small-hall", title=dict(en="Small hall")),
                DimensionValueDTO(slug="studio", title=dict(en="Studio")),
            ]
        )
    ).save(source)
    room_dto.model_copy(
        update=dict(
            title=dict(en="Venue room"),
            choices=[DimensionValueDTO(slug="main-hall", title=dict(en="Main hall"))],
        )
    ).save(target)

    result = copy_dimensions(source, target, ["room"], _request_with_permissions(dict(app="program_v2")))  # type: ignore

    assert result.created == []
    assert result.merged == [MergedDimension("room", 2)]
    assert result.skipped == []

    room = target.dimensions.get(slug="room")
    assert room.title_en == "Venue room"
    assert _value_slugs(target, "room") == {"main-hall", "small-hall", "studio"}
    assert room.values.get(slug="main-hall").title_en == "Main hall"
    assert room.values.get(slug="studio").title_en == "Studio"
    assert room.values.get(slug="main-hall").order < room.values.get(slug="small-hall").order

    again = copy_dimensions(source, target, ["room"], _request_with_permissions(dict(app="program_v2")))  # type: ignore
    assert again.merged == [MergedDimension("room", 0)]


@pytest.mark.django_db
def test_copy_skips_what_must_not_be_copied(program_universes):
    source, target = program_universes
    DimensionDTO(
        slug="source-only-technical",
        title=dict(en="Technical"),
        is_technical=True,
        choices=[DimensionValueDTO(slug="value", title=dict(en="Value"))],
    ).save(source)

    # state is a technical dimension with can_values_be_added=False
    state = source.dimensions.get(slug="state")
    assert not state.can_values_be_added
    state.values.create(slug="extra-state", title_en="Extra state")

    result = copy_dimensions(
        source,
        target,
        ["source-only-technical", "state"],
        _request_with_permissions(dict(app="program_v2")),  # type: ignore
    )

    assert result.created == []
    assert result.merged == []
    assert set(map(repr, result.skipped)) == {
        repr(
            SkippedDimension("source-only-technical", CopyDimensionSkipReason.TECHNICAL_DIMENSION_MISSING_FROM_TARGET)
        ),
        repr(SkippedDimension("state", CopyDimensionSkipReason.VALUES_CANNOT_BE_ADDED)),
    }
    assert not target.dimensions.filter(slug="source-only-technical").exists()
    assert "extra-state" not in _value_slugs(target, "state")


@pytest.mark.django_db
def test_copy_skips_existing_dimension_when_user_may_not_add_values(program_universes):
    source, target = program_universes
    source.dimensions.get(slug="room").values.create(slug="studio", title_en="Studio")

    # may create dimensions but not values
    request = _request_with_permissions(dict(app="program_v2", model="Universe"))
    result = copy_dimensions(source, target, ["room"], request)  # type: ignore

    assert result.skipped == [SkippedDimension("room", CopyDimensionSkipReason.VALUES_CANNOT_BE_ADDED)]
    assert "studio" not in _value_slugs(target, "room")


@pytest.mark.django_db
def test_copy_raises_on_unknown_dimension(program_universes):
    source, target = program_universes

    with pytest.raises(Dimension.DoesNotExist):
        copy_dimensions(source, target, ["no-such-dimension"], _request_with_permissions(dict(app="program_v2")))  # type: ignore
