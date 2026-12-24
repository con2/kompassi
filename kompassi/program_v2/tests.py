from datetime import UTC, datetime, timedelta
from types import SimpleNamespace

import pytest
from django.contrib.auth import get_user_model
from django.contrib.auth.models import AnonymousUser
from django.db import transaction
from django.test import RequestFactory
from django.utils.timezone import now

from kompassi.access.cbac import CBACPermissionDenied
from kompassi.access.models.cbac_entry import CBACEntry
from kompassi.access.models.email_alias_domain import EmailAliasDomain
from kompassi.core.middleware import RequestLocalCache
from kompassi.core.models.person import Person
from kompassi.dimensions.models.annotation import Annotation
from kompassi.dimensions.models.dimension import Dimension
from kompassi.dimensions.models.dimension_value import DimensionValue
from kompassi.dimensions.models.enums import AnnotationAppliesTo, AnnotationDataType, DimensionApp
from kompassi.dimensions.models.universe_annotation import UniverseAnnotation
from kompassi.event_log_v2.models.entry import Entry
from kompassi.forms.graphql.mutations.create_survey_response import CreateSurveyResponse
from kompassi.forms.models.enums import SurveyPurpose
from kompassi.forms.models.form import Form
from kompassi.forms.models.response import Response
from kompassi.forms.models.survey import Survey
from kompassi.graphql_api.schema import schema
from kompassi.involvement.models.enums import InvolvementType
from kompassi.involvement.models.involvement import Involvement

from ..forms.utils.extract_annotations import extract_annotations_from_responses
from .filters import ProgramFilters
from .graphql.mutations.feedback import CreateProgramFeedback
from .models.meta import ProgramV2EventMeta
from .models.program import Program
from .models.schedule_item import ScheduleItem
from .workflows.program_followup import ProgramFollowupWorkflow


@pytest.mark.django_db
def test_program_filters():
    meta, _ = ProgramV2EventMeta.get_or_create_dummy()
    event = meta.event

    t1 = datetime.now(UTC)
    updated_after_t1 = ProgramFilters.from_query_dict({"updated_after": [t1.isoformat()]})

    p1 = Program(event=event, title="Program 1")
    p1.save()

    s1 = ScheduleItem(
        program=p1,
        start_time=datetime.now(UTC),
        duration=timedelta(hours=1),
    ).with_mandatory_fields()
    s1.save()
    s1.refresh_dependents()

    t2 = datetime.now(UTC)
    updated_after_t2 = ProgramFilters.from_query_dict({"updated_after": [t2.isoformat()]})

    assert updated_after_t1.filter_program(event.programs.all()).count() == 1
    assert updated_after_t2.filter_program(event.programs.all()).count() == 0

    assert updated_after_t1.filter_schedule_items(event.schedule_items.all()).count() == 1
    assert updated_after_t2.filter_schedule_items(event.schedule_items.all()).count() == 0


@pytest.mark.django_db
def test_program_hosts():
    meta, _ = ProgramV2EventMeta.get_or_create_dummy()
    event = meta.event

    # after creating ProgramV2EventMeta so that aliases are created
    EmailAliasDomain.get_or_create_dummy()

    offer_program = Survey(
        event=event,
        slug="offer-program",
        app=DimensionApp.PROGRAM,
        purpose=SurveyPurpose.DEFAULT,
    ).with_mandatory_fields()
    offer_program.save()
    offer_program.workflow.handle_new_survey()

    offer_program_en = Form(
        event=event,
        survey=offer_program,
        language="en",
        fields=[
            dict(
                slug="title",
                title="Title",
                type="SingleLineText",
                required=True,
            ),
            dict(
                slug="description",
                title="Description",
                type="MultiLineText",
                required=True,
            ),
        ],
    )
    offer_program_en.save()
    offer_program.workflow.handle_form_update()

    accept_invitation = Survey(
        event=event,
        slug="accept-program-invitation",
        app=DimensionApp.PROGRAM,
        purpose=SurveyPurpose.INVITE,
    ).with_mandatory_fields()
    accept_invitation.save()
    accept_invitation.workflow.handle_new_survey()

    accept_invitation_en = Form(
        event=event,
        survey=accept_invitation,
        language="en",
        fields=[],
    )
    accept_invitation_en.save()
    accept_invitation.workflow.handle_form_update()

    person, _ = Person.get_or_create_dummy()
    person2, _ = Person.get_or_create_dummy(another=True, superuser=False)

    # Step 1: Offer program
    with transaction.atomic():
        program_offer = Response.objects.create(
            form=offer_program_en,
            form_data={
                "title": "Test program",
                "description": "Test description",
            },
            revision_created_by=person.user,
            ip_address="127.0.0.1",
            sequence_number=offer_program.get_next_sequence_number(),
        )
        offer_program.workflow.handle_new_response_phase1(program_offer)
    offer_program.workflow.handle_new_response_phase2(program_offer)

    (program_offer_involvement,) = event.involvements.all()
    assert program_offer_involvement.person == person
    assert program_offer_involvement.program is None
    assert program_offer_involvement.response == program_offer

    # Accept program offer
    program = Program.from_program_offer(program_offer)

    (program_host_involvement,) = event.involvements.filter(program__isnull=False)
    assert program_host_involvement.person == person
    assert program_host_involvement.program == program
    assert program_host_involvement.response == program_offer

    # Step 2: Accept program invitation
    invitation = program.invite_program_host(
        person2.email,
        survey=accept_invitation,
        language="en",
        involvement_dimensions={},
    )

    with transaction.atomic():
        accept_invitation_response = Response.objects.create(
            form=accept_invitation_en,
            form_data={},
            revision_created_by=person2.user,
            ip_address="127.0.0.1",
            sequence_number=accept_invitation.get_next_sequence_number(),
        )
        accept_invitation.workflow.handle_new_response_phase1(accept_invitation_response)

        invitation.mark_used()

        Involvement.from_accepted_invitation(
            response=accept_invitation_response,
            invitation=invitation,
            cache=event.involvement_universe.preload_dimensions(),
        )

        program.refresh_cached_fields()

    assert event.involvements.count() == 3  # offer, host, host


@pytest.mark.django_db
def test_extract_annotations():
    meta, _ = ProgramV2EventMeta.get_or_create_dummy()
    event = meta.event

    with transaction.atomic():
        person, _ = Person.get_or_create_dummy()
        person2, _ = Person.get_or_create_dummy(another=True, superuser=False)

        # after creating ProgramV2EventMeta so that aliases are created
        EmailAliasDomain.get_or_create_dummy()

        offer_program = Survey(
            event=event,
            slug="offer-program",
            app=DimensionApp.PROGRAM,
            purpose=SurveyPurpose.DEFAULT,
        ).with_mandatory_fields()
        offer_program.save()
        offer_program.workflow.handle_new_survey()

        offer_program_en = Form(
            event=event,
            survey=offer_program,
            language="en",
            fields=[
                dict(
                    slug="title",
                    title="Title",
                    type="SingleLineText",
                    required=True,
                ),
                dict(
                    slug="description",
                    title="Description",
                    type="MultiLineText",
                    required=True,
                ),
                dict(
                    slug="max_participants",
                    title="Max participants",
                    type="NumberField",
                    required=False,
                    propagateToAnnotation="konsti:maxAttendance",
                ),
            ],
        )
        offer_program_en.save()
        offer_program.workflow.handle_form_update()

        accept_invitation = Survey(
            event=event,
            slug="accept-program-invitation",
            app=DimensionApp.PROGRAM,
            purpose=SurveyPurpose.INVITE,
            # legacy: invites used to live in the program universe
            universe=event.program_universe,
        ).with_mandatory_fields()
        accept_invitation.save()
        accept_invitation.workflow.handle_new_survey()

        accept_invitation_en = Form(
            event=event,
            survey=accept_invitation,
            language="en",
            fields=[
                dict(
                    slug="max_participants",
                    title="Max participants",
                    type="NumberField",
                    required=False,
                    propagateToAnnotation="konsti:maxAttendance",
                ),
                dict(
                    slug="is_revolving_door",
                    title="Is revolving door",
                    type="SingleCheckbox",
                    required=False,
                    propagateToAnnotation="ropecon:isRevolvingDoor",
                ),
            ],
        )
        accept_invitation_en.save()
        accept_invitation.workflow.handle_form_update()

    with transaction.atomic():
        program_offer = Response.objects.create(
            form=offer_program_en,
            form_data={
                "title": "Test Program",
                "description": "Test Description",
                "max_participants": 100,
            },
            revision_created_by=person.user,
        )
        offer_program.workflow.handle_new_response_phase1(program_offer)
    with transaction.atomic():
        offer_program.workflow.handle_new_response_phase2(program_offer)

    ea, created = UniverseAnnotation.objects.update_or_create(
        universe=meta.universe,
        annotation=Annotation.objects.get(slug="konsti:maxAttendance"),
        defaults=dict(
            is_active=True,
        ),
    )
    assert not created

    ea2, created = UniverseAnnotation.objects.update_or_create(
        universe=meta.universe,
        annotation=Annotation.objects.get(slug="ropecon:isRevolvingDoor"),
        defaults=dict(
            is_active=True,
        ),
    )
    assert not created

    program1 = Program.from_program_offer(program_offer)
    assert program1.annotations["konsti:maxAttendance"] == 100
    assert "ropecon:isRevolvingDoor" not in program1.annotations

    # Test that extract_annotations works with accepted program having multiple responses
    with transaction.atomic():
        program_offer2 = Response.objects.create(
            form=offer_program_en,
            form_data={
                "title": "Test Program 2",
                "description": "Test Description 2",
                # "max_participants": "",
            },
            revision_created_by=person2.user,
        )
        offer_program.workflow.handle_new_response_phase1(program_offer2)
    with transaction.atomic():
        offer_program.workflow.handle_new_response_phase2(program_offer2)

    with transaction.atomic():
        program2 = Program.from_program_offer(program_offer2)

    with transaction.atomic():
        invitation = program2.invite_program_host(
            person2.email,
            survey=accept_invitation,
            language="en",
            involvement_dimensions={},
        )

    with transaction.atomic():
        expected_annotations2 = {
            "konsti:maxAttendance": 0,
            "ropecon:isRevolvingDoor": True,
        }

        accept_invitation_response = Response.objects.create(
            form=accept_invitation_en,
            form_data={
                "max_participants": "0",
                "is_revolving_door": "on",
            },
            revision_created_by=person2.user,
            ip_address="127.0.0.1",
            sequence_number=accept_invitation.get_next_sequence_number(),
        )
        accept_invitation.workflow.handle_new_response_phase1(accept_invitation_response)

        invitation.mark_used()

        Involvement.from_accepted_invitation(
            response=accept_invitation_response,
            invitation=invitation,
            cache=event.involvement_universe.preload_dimensions(),
        )

        program2.refresh_cached_fields()

    with transaction.atomic():
        accept_invitation.workflow.handle_new_response_phase2(accept_invitation_response)

    # isolated test: our test annotation is extracted from responses as expected
    actual_annotations2 = extract_annotations_from_responses(
        responses=[program_offer2, accept_invitation_response],
        universe_annotations=[ea, ea2],
    )
    assert actual_annotations2 == expected_annotations2

    # integration test: our test annotation is extracted as part of program workflow as expected
    program2.refresh_from_db()
    assert set(program2.validated_annotations.items()).issuperset(expected_annotations2.items())


@pytest.mark.django_db
def test_schedule_public_from():
    meta, _ = ProgramV2EventMeta.get_or_create_dummy()
    event = meta.event

    program = Program(event=event, title="Test program")
    program.save()

    schedule_item = ScheduleItem(
        program=program,
        start_time=now(),
        duration=timedelta(hours=1),
    ).with_mandatory_fields()
    schedule_item.save()

    # public_from unset → schedule is not public
    meta.public_from = None
    meta.save(update_fields=["public_from"])
    meta.refresh_from_db()
    assert not meta.is_schedule_public

    # public_from in the future → schedule is not public
    meta.public_from = now() + timedelta(hours=1)
    meta.save(update_fields=["public_from"])
    meta.refresh_from_db()
    assert not meta.is_schedule_public

    # public_from in the past → schedule is public
    meta.public_from = now() - timedelta(seconds=1)
    meta.save(update_fields=["public_from"])
    meta.refresh_from_db()
    assert meta.is_schedule_public


@pytest.mark.django_db
def test_invite_survey_lives_in_involvement_universe_and_passes_values_forward():
    meta, _ = ProgramV2EventMeta.get_or_create_dummy()
    event = meta.event
    EmailAliasDomain.get_or_create_dummy()

    person, _ = Person.get_or_create_dummy()
    person2, _ = Person.get_or_create_dummy(another=True, superuser=False)

    offer = Survey(event=event, slug="offer", app=DimensionApp.PROGRAM, purpose=SurveyPurpose.DEFAULT)
    offer.with_mandatory_fields().save()
    offer.workflow.handle_new_survey()
    offer_en = Form(
        event=event,
        survey=offer,
        language="en",
        fields=[dict(slug="title", title="Title", type="SingleLineText", required=True)],
    )
    offer_en.save()
    offer.workflow.handle_form_update()

    invite = Survey(event=event, slug="invite", app=DimensionApp.PROGRAM, purpose=SurveyPurpose.INVITE)
    invite.with_mandatory_fields().save()
    invite.workflow.handle_new_survey()
    assert invite.universe == event.involvement_universe
    assert invite.is_in_involvement_universe
    assert offer.universe == event.program_universe

    annotation = Annotation.objects.create(
        slug="test:hostNote",
        type=AnnotationDataType.STRING,
        applies_to=AnnotationAppliesTo.INVOLVEMENT,
    )
    UniverseAnnotation.objects.create(universe=invite.universe, annotation=annotation)

    dimension = Dimension.objects.create(universe=invite.universe, slug="host-kind")
    DimensionValue.objects.create(dimension=dimension, slug="gm", title_en="GM")

    invite_en = Form(
        event=event,
        survey=invite,
        language="en",
        fields=[
            dict(slug="note", title="Note", type="SingleLineText", propagateToAnnotation="test:hostNote"),
            dict(
                slug="kind",
                title="Kind",
                type="DimensionSingleSelect",
                dimension="host-kind",
                propagateDimensionOnCreate=True,
            ),
        ],
    )
    invite_en.save()
    invite.workflow.handle_form_update()

    with transaction.atomic():
        program_offer = Response.objects.create(
            form=offer_en,
            form_data={"title": "Test program"},
            revision_created_by=person.user,
            ip_address="127.0.0.1",
            sequence_number=offer.get_next_sequence_number(),
        )
        offer.workflow.handle_new_response_phase1(program_offer)
    offer.workflow.handle_new_response_phase2(program_offer)
    program = Program.from_program_offer(program_offer)

    invitation = program.invite_program_host(
        person2.email,
        survey=invite,
        language="en",
        involvement_dimensions={},
    )

    with transaction.atomic():
        response = Response.objects.create(
            form=invite_en,
            form_data={"note": "hello", "kind": "gm"},
            revision_created_by=person2.user,
            ip_address="127.0.0.1",
            sequence_number=invite.get_next_sequence_number(),
        )
        invite.workflow.handle_new_response_phase1(response)
        invitation.mark_used()
        involvement = Involvement.from_accepted_invitation(
            response=response,
            invitation=invitation,
            cache=event.involvement_universe.preload_dimensions(),
        )
    invite.workflow.handle_new_response_phase2(response)

    assert response.cached_dimensions["host-kind"] == ["gm"]
    assert involvement.annotations["test:hostNote"] == "hello"
    assert involvement.cached_dimensions["host-kind"] == ["gm"]

    program.refresh_from_db()
    assert "test:hostNote" not in program.annotations


@pytest.mark.django_db
def test_invite_form_fields_may_refer_to_either_universe():
    """
    One invite form asks about the host (shirt size, in the involvement universe) and about the
    program item (genre, in the program universe). Host values pass to the Involvement and program
    values to the Program; the response itself holds only the values of its own universe.
    Annotations are routed by what they apply to.
    """
    meta, _ = ProgramV2EventMeta.get_or_create_dummy()
    event = meta.event
    EmailAliasDomain.get_or_create_dummy()

    person, _ = Person.get_or_create_dummy()
    person2, _ = Person.get_or_create_dummy(another=True, superuser=False)

    offer = Survey(event=event, slug="offer-mixed", app=DimensionApp.PROGRAM, purpose=SurveyPurpose.DEFAULT)
    offer.with_mandatory_fields().save()
    offer.workflow.handle_new_survey()
    offer_en = Form(
        event=event,
        survey=offer,
        language="en",
        fields=[dict(slug="title", title="Title", type="SingleLineText", required=True)],
    )
    offer_en.save()
    offer.workflow.handle_form_update()

    invite = Survey(event=event, slug="invite-mixed", app=DimensionApp.PROGRAM, purpose=SurveyPurpose.INVITE)
    invite.with_mandatory_fields().save()
    invite.workflow.handle_new_survey()
    assert invite.universe == event.involvement_universe

    host_annotation = Annotation.objects.create(
        slug="test:hostDiet",
        type=AnnotationDataType.STRING,
        applies_to=AnnotationAppliesTo.INVOLVEMENT,
    )
    program_annotation = Annotation.objects.create(
        slug="test:programStream",
        type=AnnotationDataType.STRING,
        applies_to=AnnotationAppliesTo.PROGRAM_ITEM,
    )
    for universe in (event.involvement_universe, event.program_universe):
        UniverseAnnotation.objects.create(universe=universe, annotation=host_annotation)
        UniverseAnnotation.objects.create(universe=universe, annotation=program_annotation)

    shirt_size = Dimension.objects.create(universe=event.involvement_universe, slug="shirt-size")
    DimensionValue.objects.create(dimension=shirt_size, slug="m", title_en="M")
    genre = Dimension.objects.create(universe=event.program_universe, slug="genre")
    DimensionValue.objects.create(dimension=genre, slug="fantasy", title_en="Fantasy")
    # not in the subset of the genre field, so must not be offered
    DimensionValue.objects.create(dimension=genre, slug="horror", title_en="Horror")

    invite_en = Form(
        event=event,
        survey=invite,
        language="en",
        fields=[
            dict(slug="diet", title="Diet", type="SingleLineText", propagateToAnnotation="test:hostDiet"),
            dict(
                slug="shirt_size",
                title="Shirt size",
                type="DimensionSingleSelect",
                dimension="shirt-size",
                dimensionUniverse="involvement",
                propagateDimensionOnCreate=True,
            ),
            dict(slug="stream", title="Stream", type="SingleLineText", propagateToAnnotation="test:programStream"),
            dict(
                slug="genre",
                title="Genre",
                type="DimensionSingleSelect",
                dimension="genre",
                dimensionUniverse="program",
                subsetValues=["fantasy"],
                propagateDimensionOnCreate=True,
            ),
        ],
    )
    invite_en.save()
    invite.workflow.handle_form_update()

    enriched = {field["slug"]: field for field in invite_en.cached_enriched_fields}
    assert [choice["slug"] for choice in enriched["shirt_size"]["choices"]] == ["m"]
    assert [choice["slug"] for choice in enriched["genre"]["choices"]] == ["fantasy"]

    with transaction.atomic():
        program_offer = Response.objects.create(
            form=offer_en,
            form_data={"title": "Mixed program"},
            revision_created_by=person.user,
            ip_address="127.0.0.1",
            sequence_number=offer.get_next_sequence_number(),
        )
        offer.workflow.handle_new_response_phase1(program_offer)
    offer.workflow.handle_new_response_phase2(program_offer)
    program = Program.from_program_offer(program_offer)

    invitation = program.invite_program_host(
        person2.email,
        survey=invite,
        language="en",
        involvement_dimensions={},
    )

    with transaction.atomic():
        response = Response.objects.create(
            form=invite_en,
            form_data={"diet": "vegan", "shirt_size": "m", "stream": "yes", "genre": "fantasy"},
            revision_created_by=person2.user,
            ip_address="127.0.0.1",
            sequence_number=invite.get_next_sequence_number(),
        )
        invite.workflow.handle_new_response_phase1(response)
        invitation.mark_used()
        involvement = Involvement.from_accepted_invitation(
            response=response,
            invitation=invitation,
            cache=event.involvement_universe.preload_dimensions(),
        )
    invite.workflow.handle_new_response_phase2(response)

    assert response.cached_dimensions["shirt-size"] == ["m"]
    assert "genre" not in response.cached_dimensions

    assert involvement.cached_dimensions["shirt-size"] == ["m"]
    assert "genre" not in involvement.cached_dimensions
    assert involvement.annotations["test:hostDiet"] == "vegan"
    assert "test:programStream" not in involvement.annotations

    program.refresh_from_db()
    assert program.cached_dimensions["genre"] == ["fantasy"]
    assert "shirt-size" not in program.cached_dimensions
    assert program.annotations["test:programStream"] == "yes"
    assert "test:hostDiet" not in program.annotations


@pytest.mark.django_db
def test_program_followup_is_for_hosts_and_passes_values_to_their_involvements(monkeypatch):
    meta, _ = ProgramV2EventMeta.get_or_create_dummy()
    event = meta.event
    EmailAliasDomain.get_or_create_dummy()

    host, _ = Person.get_or_create_dummy()
    outsider, _ = Person.get_or_create_dummy(another=True, superuser=False)

    offer = Survey(event=event, slug="offer", app=DimensionApp.PROGRAM, purpose=SurveyPurpose.DEFAULT)
    offer.with_mandatory_fields().save()
    offer.workflow.handle_new_survey()
    offer_en = Form(
        event=event,
        survey=offer,
        language="en",
        fields=[dict(slug="title", title="Title", type="SingleLineText", required=True)],
    )
    offer_en.save()
    offer.workflow.handle_form_update()

    followup = Survey(event=event, slug="followup", app=DimensionApp.PROGRAM, purpose=SurveyPurpose.FOLLOWUP)
    followup.with_mandatory_fields().save()
    followup.workflow.handle_new_survey()
    assert followup.universe == event.involvement_universe
    assert followup.involvement_type == InvolvementType.PROGRAM_HOST

    annotation = Annotation.objects.create(
        slug="test:diet",
        type=AnnotationDataType.STRING,
        applies_to=AnnotationAppliesTo.INVOLVEMENT,
    )
    UniverseAnnotation.objects.create(universe=followup.universe, annotation=annotation)
    followup_en = Form(
        event=event,
        survey=followup,
        language="en",
        fields=[
            dict(slug="diet", title="Diet", type="SingleLineText", propagateToAnnotation="test:diet"),
            dict(slug="note", title="Note", type="SingleLineText", propagateToAnnotation="test:diet"),
        ],
    )
    followup_en.save()
    followup.workflow.handle_form_update()

    with transaction.atomic():
        program_offer = Response.objects.create(
            form=offer_en,
            form_data={"title": "Test program"},
            revision_created_by=host.user,
            ip_address="127.0.0.1",
            sequence_number=offer.get_next_sequence_number(),
        )
        offer.workflow.handle_new_response_phase1(program_offer)
    offer.workflow.handle_new_response_phase2(program_offer)
    Program.from_program_offer(program_offer)

    def request_by(person):
        request = RequestFactory().get("/")
        request.user = person.user
        return request

    assert followup.workflow.can_be_responded_by(request_by(host))
    assert not followup.workflow.can_be_responded_by(request_by(outsider))

    with transaction.atomic():
        response = Response.objects.create(
            form=followup_en,
            form_data={"diet": "vegan"},
            revision_created_by=host.user,
            original_created_by=host.user,
            ip_address="127.0.0.1",
            sequence_number=followup.get_next_sequence_number(),
        )
        followup.workflow.handle_new_response_phase1(response)
    notified: list = []
    monkeypatch.setattr(
        ProgramFollowupWorkflow,
        "notify_subscribers",
        lambda self, response, old_version=None: notified.append(response.id),
    )
    followup.workflow.handle_new_response_phase2(response)
    assert notified == [response.id]
    assert response.admin_url.endswith(f"/program-forms/followup/responses/{response.id}")

    (host_involvement,) = event.involvements.filter(person=host, type=InvolvementType.PROGRAM_HOST)
    assert host_involvement.annotations["test:diet"] == "vegan"
    assert not event.involvements.filter(person=outsider).exists()

    # an edit does not pass the annotation forward unless the field says so
    with transaction.atomic():
        edited = Response.objects.create(
            form=followup_en,
            form_data={"diet": "omnivore"},
            revision_created_by=host.user,
            original_created_by=host.user,
            ip_address="127.0.0.1",
            sequence_number=followup.get_next_sequence_number(),
        )
        followup.workflow.handle_new_response_phase1(edited, old_version=response)
    host_involvement.refresh_from_db()
    assert host_involvement.annotations["test:diet"] == "vegan"

    # an admin changing dimensions is an edit: values marked for creation only are not passed forward again
    followup.workflow.handle_response_dimension_update(edited)
    host_involvement.refresh_from_db()
    assert host_involvement.annotations["test:diet"] == "vegan"

    # the owner may edit only while they are still a program host
    followup.responses_editable_until = now() + timedelta(days=1)
    followup.save()
    assert followup.workflow.response_can_be_edited_by_owner(edited, request_by(host))
    host_involvement.is_active = False
    host_involvement.save(update_fields=["is_active"])
    assert not followup.workflow.response_can_be_edited_by_owner(edited, request_by(host))


def _feedback_request(user=None):
    request = RequestFactory().post("/graphql")
    request.user = user if user is not None else AnonymousUser()
    request.kompassi_cache = RequestLocalCache(request)  # type: ignore
    return request


def _feedback_person(username: str) -> Person:
    user = get_user_model().objects.create(username=username)
    return Person.objects.create(
        user=user,
        first_name=username.title(),
        surname="Testinen",
        email=f"{username}@example.com",
    )


def _feedback_program(event, slug: str, start_time: datetime) -> Program:
    program = Program(event=event, slug=slug, title=slug.title())
    program.save()
    schedule_item = ScheduleItem(
        program=program,
        start_time=start_time,
        duration=timedelta(hours=1),
    ).with_mandatory_fields()
    schedule_item.save()
    program.refresh_cached_fields()
    return program


def _feedback_form(event, anonymity: str = "SOFT") -> Survey:
    survey = Survey(
        event=event,
        slug="program-feedback",
        app=DimensionApp.PROGRAM,
        purpose=SurveyPurpose.FEEDBACK,
        anonymity=anonymity,
        active_from=now() - timedelta(days=1),
    )
    survey.with_mandatory_fields().save()
    survey.workflow.handle_new_survey()
    Form(
        event=event,
        survey=survey,
        language="en",
        fields=[dict(slug="feedback", title="Feedback", type="MultiLineText", required=True)],
    ).save()
    return survey


def _give_feedback(program: Program, request, text: str = "Great program!"):
    return CreateProgramFeedback.mutate(
        None,
        SimpleNamespace(context=request),
        SimpleNamespace(
            event_slug=program.event.slug,
            program_slug=program.slug,
            locale="en",
            form_data={"feedback": text},
        ),  # type: ignore
    )


def _host(program: Program, person: Person) -> Involvement:
    return Involvement.objects.create(
        universe=program.event.involvement_universe,
        person=person,
        program=program,
        app=DimensionApp.PROGRAM,
        type=InvolvementType.PROGRAM_HOST,
        registry=program.meta.default_registry,
        is_active=True,
    )


@pytest.mark.django_db
def test_program_is_accepting_feedback():
    meta, _ = ProgramV2EventMeta.get_or_create_dummy()
    event = meta.event

    started = _feedback_program(event, "started", now() - timedelta(hours=2))
    upcoming = _feedback_program(event, "upcoming", now() + timedelta(hours=2))

    # no feedback form
    assert not started.is_accepting_feedback()

    survey = _feedback_form(event)
    assert survey.universe == event.program_universe
    assert survey.involvement_type is None
    assert not survey.login_required

    assert started.is_accepting_feedback()
    assert started.is_accepting_feedback(_feedback_request())
    assert not upcoming.is_accepting_feedback()

    # inactive feedback form
    survey.active_from = None
    survey.save()
    assert not started.is_accepting_feedback()
    assert not started.is_accepting_feedback(_feedback_request())

    # active feedback form without language versions
    survey.active_from = now() - timedelta(days=1)
    survey.save()
    survey.languages.all().delete()
    assert not started.is_accepting_feedback()


@pytest.mark.django_db
def test_create_program_feedback(monkeypatch):
    meta, _ = ProgramV2EventMeta.get_or_create_dummy()
    event = meta.event
    respondent = _feedback_person("respondent")

    started = _feedback_program(event, "started", now() - timedelta(hours=2))
    other = _feedback_program(event, "other", now() - timedelta(hours=2))
    upcoming = _feedback_program(event, "upcoming", now() + timedelta(hours=2))

    # refused without a feedback form
    with pytest.raises(Exception, match="not accepting feedback"):
        _give_feedback(started, _feedback_request())

    survey = _feedback_form(event)
    notified: list = []
    monkeypatch.setattr(
        type(survey.workflow),
        "notify_subscribers",
        lambda self, response, old_version=None: notified.append(response.id),
    )

    # refused before the program starts
    with pytest.raises(Exception, match="not accepting feedback"):
        _give_feedback(upcoming, _feedback_request())

    # anonymous
    _give_feedback(started, _feedback_request(), "Anonymous feedback")
    (anonymous_feedback,) = started.feedback.all()
    assert anonymous_feedback.response.form_data == {"feedback": "Anonymous feedback"}
    assert anonymous_feedback.response.revision_created_by is None

    # logged in
    _give_feedback(other, _feedback_request(respondent.user), "Named feedback")
    (named_feedback,) = other.feedback.all()
    assert named_feedback.response.revision_created_by == respondent.user
    assert named_feedback.response.original_created_by == respondent.user
    assert named_feedback.response.admin_url.endswith(
        f"/program-forms/program-feedback/responses/{named_feedback.response.id}"
    )

    assert started.feedback.count() == 1
    assert notified == [anonymous_feedback.response.id, named_feedback.response.id]
    assert not event.involvements.exists()

    # the limit is per program item
    survey.max_responses_per_user = 1
    survey.save()
    with pytest.raises(Exception, match="Maximum number of responses"):
        _give_feedback(other, _feedback_request(respondent.user))
    _give_feedback(started, _feedback_request(respondent.user))

    # owner cannot edit a feedback response
    survey.responses_editable_until = now() + timedelta(days=1)
    survey.save()
    assert not survey.workflow.response_can_be_edited_by_owner(
        named_feedback.response,
        _feedback_request(respondent.user),
    )

    survey.login_required = True
    survey.save()
    with pytest.raises(Exception, match="Login required"):
        _give_feedback(started, _feedback_request())

    # feedback must be given at a program item, not through the generic survey endpoint
    survey.max_responses_per_user = 0
    survey.save()
    with pytest.raises(Exception, match="Special purpose surveys"):
        CreateSurveyResponse.mutate(
            None,
            SimpleNamespace(context=_feedback_request(respondent.user)),
            SimpleNamespace(
                locale="en",
                event_slug=event.slug,
                survey_slug=survey.slug,
                edit_response_id=None,
                form_data={"feedback": "Sneaky"},
            ),  # type: ignore
        )


@pytest.mark.django_db
def test_hard_anonymous_program_feedback_is_not_linked_to_user(monkeypatch):
    meta, _ = ProgramV2EventMeta.get_or_create_dummy()
    event = meta.event
    respondent = _feedback_person("respondent")
    program = _feedback_program(event, "started", now() - timedelta(hours=2))
    survey = _feedback_form(event, anonymity="HARD")
    monkeypatch.setattr(type(survey.workflow), "notify_subscribers", lambda *args, **kwargs: None)

    _give_feedback(program, _feedback_request(respondent.user))

    (feedback,) = program.feedback.all()
    assert feedback.response.revision_created_by is None
    assert feedback.response.original_created_by is None
    assert feedback.response.ip_address == ""


@pytest.mark.django_db
def test_only_one_program_feedback_form_per_event():
    meta, _ = ProgramV2EventMeta.get_or_create_dummy()
    event = meta.event
    admin = _feedback_person("admin")
    CBACEntry.objects.create(
        user=admin.user,
        claims={"event": event.slug, "app": "program_v2"},
        valid_from=now() - timedelta(days=1),
        valid_until=now() + timedelta(days=1),
    )

    def create(slug: str):
        return schema.execute(
            """
              mutation CreateFeedbackForm($input: CreateProgramFormInput!) {
                createProgramForm(input: $input) {
                  survey {
                    slug
                  }
                }
              }
            """,
            variables=dict(input=dict(eventSlug=event.slug, surveySlug=slug, purpose="FEEDBACK")),
            context_value=_feedback_request(admin.user),
        )

    result = create("feedback")
    assert not result.errors
    assert meta.feedback_form is not None
    assert meta.feedback_form.slug == "feedback"

    result = create("more-feedback")
    assert result.errors
    assert "already has a program feedback form" in result.errors[0].message
    assert not Survey.objects.filter(event=event, slug="more-feedback").exists()


@pytest.mark.django_db
def test_login_required_can_be_set_on_feedback_forms_only():
    meta, _ = ProgramV2EventMeta.get_or_create_dummy()
    event = meta.event
    admin = _feedback_person("admin")
    CBACEntry.objects.create(
        user=admin.user,
        claims={"event": event.slug, "app": "program_v2"},
        valid_from=now() - timedelta(days=1),
        valid_until=now() + timedelta(days=1),
    )

    feedback = _feedback_form(event)
    offer = Survey(event=event, slug="offer", app=DimensionApp.PROGRAM, purpose=SurveyPurpose.DEFAULT)
    offer.with_mandatory_fields().save()

    def update(survey: Survey, form_data: dict[str, str]):
        result = schema.execute(
            """
              mutation UpdateProgramForm($input: UpdateSurveyInput!) {
                updateProgramForm(input: $input) {
                  survey {
                    loginRequired
                  }
                }
              }
            """,
            variables=dict(input=dict(eventSlug=event.slug, surveySlug=survey.slug, formData=form_data)),
            context_value=_feedback_request(admin.user),
        )
        assert not result.errors
        return result.data["updateProgramForm"]["survey"]["loginRequired"]

    assert not feedback.login_required
    assert update(feedback, {"loginRequired": "on"})

    # an unchecked checkbox is absent from the form data
    assert not update(feedback, {})

    assert update(offer, {})


PROGRAM_FEEDBACK_QUERY = """
  query ProgramFeedback($eventSlug: String!, $programSlug: String!) {
    event(slug: $eventSlug) {
      program {
        program(slug: $programSlug) {
          canReadFeedback
          feedback {
            createdAt
            language
            values
            fields
          }
        }
      }
    }
  }
"""


def _read_feedback(program: Program, user):
    result = schema.execute(
        PROGRAM_FEEDBACK_QUERY,
        variables=dict(eventSlug=program.event.slug, programSlug=program.slug),
        context_value=_feedback_request(user),
    )
    data = result.data["event"]["program"]["program"] if result.data and result.data["event"] else None
    return data, result.errors


@pytest.mark.django_db
def test_reading_program_feedback(monkeypatch):
    # a refusal is recorded in the event log
    Entry.ensure_partitions()

    meta, _ = ProgramV2EventMeta.get_or_create_dummy()
    event = meta.event

    host = _feedback_person("host")
    other_host = _feedback_person("otherhost")
    former_host = _feedback_person("formerhost")
    admin = _feedback_person("admin")
    respondent = _feedback_person("respondent")
    CBACEntry.objects.create(
        user=admin.user,
        claims={"event": event.slug, "app": "program_v2"},
        valid_from=now() - timedelta(days=1),
        valid_until=now() + timedelta(days=1),
    )

    program = _feedback_program(event, "hosted", now() - timedelta(hours=2))
    other_program = _feedback_program(event, "other", now() - timedelta(hours=2))
    _host(program, host)
    _host(other_program, other_host)
    former_involvement = _host(program, former_host)
    former_involvement.is_active = False
    former_involvement.save(update_fields=["is_active"])

    # the respondent is known and the form would show the full profile to an admin
    survey = _feedback_form(event, anonymity="FULL_PROFILE")
    monkeypatch.setattr(type(survey.workflow), "notify_subscribers", lambda *args, **kwargs: None)
    _give_feedback(program, _feedback_request(respondent.user), "For the hosted program")
    _give_feedback(other_program, _feedback_request(respondent.user), "For the other program")

    # the switch is off: hosts are refused, the admin is not
    assert not program.can_feedback_be_read_by(_feedback_request(host.user))
    data, errors = _read_feedback(program, host.user)
    assert errors
    assert isinstance(errors[0].original_error, CBACPermissionDenied)

    data, errors = _read_feedback(program, admin.user)
    assert not errors
    assert data["canReadFeedback"]
    assert [feedback["values"] for feedback in data["feedback"]] == [{"feedback": "For the hosted program"}]

    meta.is_feedback_visible_to_hosts = True
    meta.save(update_fields=["is_feedback_visible_to_hosts"])
    program = Program.objects.get(pk=program.pk)
    other_program = Program.objects.get(pk=other_program.pk)

    # the switch is on: a host sees the feedback of their own program item only
    data, errors = _read_feedback(program, host.user)
    assert not errors
    assert data["canReadFeedback"]
    (feedback,) = data["feedback"]
    assert feedback["values"] == {"feedback": "For the hosted program"}
    assert feedback["language"] == "en"
    assert [field["slug"] for field in feedback["fields"]] == ["feedback"]
    assert set(feedback) == {"createdAt", "language", "values", "fields"}

    assert not other_program.can_feedback_be_read_by(_feedback_request(host.user))
    assert _read_feedback(other_program, host.user)[1]
    assert not program.can_feedback_be_read_by(_feedback_request(other_host.user))
    assert not program.can_feedback_be_read_by(_feedback_request(former_host.user))
    assert not program.can_feedback_be_read_by(_feedback_request(respondent.user))
    assert not program.can_feedback_be_read_by(_feedback_request())
    assert _read_feedback(program, None)[1]


def test_program_feedback_type_exposes_no_respondent_data():
    """
    Hosts must not learn who gave the feedback, whatever the anonymity setting of the form.
    A new field on the type must be reviewed against that before it is added here.
    """
    feedback_type = schema.graphql_schema.type_map["ProgramFeedbackType"]
    assert set(feedback_type.fields) == {"createdAt", "language", "values", "fields"}  # type: ignore
