from __future__ import annotations

import dataclasses
import logging
from collections import defaultdict
from collections.abc import Collection, Iterable, Mapping
from dataclasses import dataclass
from datetime import datetime, timedelta
from functools import cached_property
from typing import TYPE_CHECKING, Any, Self

import yaml
from django.conf import settings
from django.contrib.auth.models import AbstractBaseUser
from django.contrib.postgres.fields import ArrayField
from django.db import models, transaction
from django.http import HttpRequest
from django.utils.translation import gettext_lazy as _
from django_enum import EnumField

from kompassi.core.models import Event
from kompassi.core.utils import NONUNIQUE_SLUG_FIELD_PARAMS, is_within_period, log_get_or_create
from kompassi.core.utils.pkg_resources_compat import resource_stream
from kompassi.dimensions.models.dimension import Dimension
from kompassi.dimensions.models.dimension_dto import DimensionDTO
from kompassi.dimensions.models.enums import DimensionApp
from kompassi.dimensions.models.scope import Scope
from kompassi.dimensions.models.universe import Universe
from kompassi.dimensions.utils.build_cached_dimensions import build_cached_dimensions
from kompassi.dimensions.utils.dimension_cache import DimensionCache
from kompassi.dimensions.utils.set_dimension_values import set_dimension_values
from kompassi.graphql_api.language import DEFAULT_LANGUAGE, SUPPORTED_LANGUAGES
from kompassi.involvement.models.enums import InvolvementType
from kompassi.involvement.models.profile_field_selector import ProfileFieldSelector
from kompassi.involvement.models.registry import Registry

from ..utils.merge_form_fields import merge_fields
from .enums import Anonymity, CanResponsesBeDeleted, SurveyPurpose

if TYPE_CHECKING:
    from kompassi.badges.models.survey_to_badge import SurveyToBadgeMapping

    from .form import Form
    from .survey import Survey
    from .survey_default_involvement_dimension_value import SurveyDefaultInvolvementDimensionValue
    from .survey_default_response_dimension_value import SurveyDefaultResponseDimensionValue
    from .workflow import Workflow

logger = logging.getLogger(__name__)

DIMENSION_FIELD_TYPES = ("DimensionSingleSelect", "DimensionMultiSelect", "DimensionSingleCheckbox")


class Survey(models.Model):
    event: models.ForeignKey[Event] = models.ForeignKey(Event, on_delete=models.CASCADE, related_name="surveys")
    slug = models.CharField(**NONUNIQUE_SLUG_FIELD_PARAMS)  # type: ignore

    app: DimensionApp = EnumField(  # type: ignore
        DimensionApp,
        default=DimensionApp.FORMS,
        help_text="Which app manages this survey?",
    )
    purpose: SurveyPurpose = EnumField(  # type: ignore
        SurveyPurpose,
        default=SurveyPurpose.DEFAULT,
        help_text=(
            "Generic surveys and program offers are DEFAULT, program host invitations are INVITE, "
            "follow-up questions to existing program hosts are FOLLOWUP, "
            "feedback on program items is FEEDBACK."
        ),
    )
    parent = models.ForeignKey(
        "self",
        on_delete=models.PROTECT,
        null=True,
        blank=True,
        related_name="followups",
        help_text="Reserved for follow-up surveys that follow up on the responses of a parent survey.",
    )

    login_required = models.BooleanField(
        default=False,
        verbose_name=_("Login required"),
    )

    max_responses_per_user = models.PositiveIntegerField(
        default=0,
        verbose_name=_("max responses per user"),
        help_text=_(
            "Maximum number of responses per user. 0 = unlimited. "
            "Note that if login_required is not set, this only takes effect for logged in users."
            "Has no effect if the survey is hard anonymous."
        ),
    )

    anonymity = models.CharField(
        max_length=max(len(a.value) for a in Anonymity),
        choices=Anonymity.choices,
        default=Anonymity.SOFT.value,
        verbose_name=_("anonymity"),
        help_text=_(
            "Hard anonymous: responses are not linked to user accounts and IP addresses are not recorded. "
            "Soft anonymous: responses are linked to user accounts but not shown to survey owners. "
            "Name and email: responses are linked to user accounts and shown to survey owners."
        ),
    )

    active_from = models.DateTimeField(
        null=True,
        blank=True,
        verbose_name=_("active from"),
        help_text=_("The form will be available from this date onwards. If not set, the form will not be available."),
    )

    active_until = models.DateTimeField(
        null=True,
        blank=True,
        verbose_name=_("active until"),
        help_text=_(
            "The form will be available until this date. "
            "If not set, the form will be available indefinitely "
            "provided that active_from is set and has passed."
        ),
    )

    responses_editable_until = models.DateTimeField(
        null=True,
        blank=True,
        verbose_name=_("responses editable until"),
        help_text=_(
            "If set, responses to this survey can be edited by whomever sent them until this date, "
            "provided that the response is not locked by a dimension value that is set to lock subjects. "
            "If unset, responses cannnot be edited at all. "
        ),
    )

    cached_key_fields = ArrayField(
        models.CharField(max_length=255),
        blank=True,
        default=list,
        verbose_name=_("key fields"),
        help_text=_(
            "Key fields will be shown in the response list. "
            "This field is denormalized from the isKeyField flag of the form fields "
            "and should not be edited directly."
        ),
    )

    subscribers = models.ManyToManyField(
        settings.AUTH_USER_MODEL,
        related_name="subscribed_surveys",
        verbose_name=_("subscribers"),
        help_text=_("Users who will receive notifications when new responses are submitted."),
        blank=True,
    )

    protect_responses = models.BooleanField(
        default=False,
        help_text=_("If enabled, responses cannot be deleted from the UI without disabling this first."),
    )

    registry = models.ForeignKey(
        Registry,
        blank=True,
        null=True,
        on_delete=models.SET_NULL,
        related_name="surveys",
    )

    retention_period = models.DurationField(
        null=True,
        blank=True,
        verbose_name=_("retention period"),
        help_text=_(
            "Overrides the default retention period of the registry for the responses of this survey. "
            "Counted from the end of the year in which the event ends or, lacking that, in which the response was created."
        ),
    )

    universe = models.ForeignKey(
        Universe,
        on_delete=models.CASCADE,
        related_name="surveys",
    )

    default_response_dimensions: models.QuerySet[SurveyDefaultResponseDimensionValue]
    cached_default_response_dimensions = models.JSONField(blank=True, default=dict)

    default_involvement_dimensions: models.QuerySet[SurveyDefaultInvolvementDimensionValue]
    cached_default_involvement_dimensions = models.JSONField(blank=True, default=dict)

    created_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    languages: models.QuerySet[Form]
    badge_mappings: models.QuerySet[SurveyToBadgeMapping]
    id: int
    universe_id: int | None

    class Meta:
        unique_together = [("event", "slug")]  # noqa: RUF012

    def __str__(self):
        return f"{self.event.slug}/{self.slug}"

    def save(self, **kwargs):
        self.with_mandatory_fields()
        super().save(**kwargs)

    def delete(self, **kwargs):
        """
        A stand-alone survey (app=FORMS) owns a Universe named after its slug. Its Universe
        goes with it, or a survey later created with the same slug would collide with it
        (Survey.clone) or silently inherit its dimensions (Survey._get_universe).
        Program forms share the event's program or involvement Universe, which stays.
        """
        universe = self.universe if self.app == DimensionApp.FORMS else None
        result = super().delete(**kwargs)
        if universe is not None and not universe.surveys.exists():
            universe.delete()
        return result

    @cached_property
    def profile_field_selector(self) -> ProfileFieldSelector:
        return ProfileFieldSelector.from_anonymity(self.anonymity)

    @property
    def involvement_type(self) -> InvolvementType | None:
        # there cannot be Involvement without Registry
        if self.registry is None:
            return None

        match self.app, self.purpose:
            case DimensionApp.PROGRAM, SurveyPurpose.FEEDBACK:
                return None
            case DimensionApp.PROGRAM, SurveyPurpose.DEFAULT:
                return InvolvementType.PROGRAM_OFFER
            case DimensionApp.PROGRAM, SurveyPurpose.INVITE | SurveyPurpose.FOLLOWUP:
                return InvolvementType.PROGRAM_HOST
            case DimensionApp.FORMS, _:
                return InvolvementType.SURVEY_RESPONSE
            case _:
                raise NotImplementedError(f"{self.app=} {self.purpose=} is not implemented")

    @property
    def effective_retention_period(self) -> timedelta | None:
        """
        The retention period that applies to the responses of this survey, or None if they are
        to be retained indefinitely.
        """
        if self.retention_period is not None:
            return self.retention_period
        if self.registry is not None:
            return self.registry.default_retention_period
        return None

    @property
    def dimensions(self) -> models.QuerySet[Dimension]:
        return self.universe.dimensions.all()

    @property
    def scope(self) -> Scope:
        """
        NOTE: Used by CBAC via HasScope protocol
        """
        return self.event.scope

    def _get_universe(self) -> Universe:
        match self.app:
            case DimensionApp.FORMS:
                return Universe.objects.get_or_create(
                    scope=self.scope,
                    slug=self.slug,
                    app=self.app,
                )[0]
            case DimensionApp.PROGRAM:
                # Invite fields describe the program host, not the program item.
                if self.purpose in (SurveyPurpose.INVITE, SurveyPurpose.FOLLOWUP):
                    return self.event.involvement_universe
                return self.event.program_universe
            case _:
                raise NotImplementedError(self.app)

    def resolve_dimension_universe(self, dimension_universe: DimensionApp | str | None) -> Universe:
        """
        The universe a dimension field of this survey refers to. Fields of program forms may
        name the event's program or involvement universe; unqualified fields use the survey's own.
        """
        if dimension_universe is None:
            return self.universe

        if self.app != DimensionApp.PROGRAM:
            raise ValueError(f"Only program forms may qualify the universe of a dimension field ({self})")

        match DimensionApp(dimension_universe):
            case DimensionApp.PROGRAM:
                return self.event.program_universe
            case DimensionApp.INVOLVEMENT:
                return self.event.involvement_universe
            case other:
                raise ValueError(f"Dimension fields cannot refer to the {other} universe ({self})")

    @staticmethod
    def get_selectable_dimension_slug(field: dict[str, Any]) -> str | None:
        """
        Only the select types offer the values of their dimension as choices, so only they
        need the dimension resolved when the form is saved. Resolving it for a checkbox
        field would make a dangling dimension there fail the save.
        """
        if field.get("type") in ("DimensionSingleSelect", "DimensionMultiSelect"):
            return field.get("dimension") or None
        return None

    def preload_field_dimensions(self, fields: Iterable[dict[str, Any]]) -> dict[str | None, DimensionCache]:
        """
        The dimensions the dimension select fields of `fields` refer to, keyed by the dimensionUniverse
        qualifier of the field. A form of many dimension fields resolves them with one pair of
        queries per universe instead of a pair per field.
        """
        slugs_by_universe: dict[str | None, set[str]] = defaultdict(set)
        for field in fields:
            if dimension_slug := self.get_selectable_dimension_slug(field):
                slugs_by_universe[field.get("dimensionUniverse")].add(dimension_slug)

        return {
            dimension_universe: self.resolve_dimension_universe(dimension_universe).preload_dimensions(slugs)
            for dimension_universe, slugs in slugs_by_universe.items()
        }

    def prune_subset_values(
        self,
        fields: list[dict[str, Any]],
        caches: dict[str | None, DimensionCache] | None = None,
    ) -> list[dict[str, Any]]:
        """
        Drops from the subsetValues of dimension fields the values that do not exist in the
        dimension the field refers to, eg. after the value was deleted or the form was cloned
        into an event whose dimension has different values. A subset left empty is cleared,
        so the field offers every value of the dimension instead of none.

        :param caches: The result of preload_field_dimensions(fields), if the caller already has it.
        """
        if caches is None:
            caches = self.preload_field_dimensions(fields)

        pruned_fields = []
        for field in fields:
            if field.get("subsetValues") and (dimension_slug := self.get_selectable_dimension_slug(field)):
                existing_slugs = caches[field.get("dimensionUniverse")].values_by_dimension[dimension_slug]
                subset_values = [slug for slug in field["subsetValues"] if slug in existing_slugs]
                field = dict(field, subsetValues=subset_values or None)
            pruned_fields.append(field)
        return pruned_fields

    @property
    def is_in_involvement_universe(self) -> bool:
        """
        False for program invite surveys created before they moved to the involvement universe.
        Those cannot pass values forward to the involvement.
        """
        return self.universe.app == DimensionApp.INVOLVEMENT

    @cached_property
    def workflow(self) -> Workflow:
        """
        Returns the workflow for this survey. The workflow is used to
        automatically update dimensions and possibly do other things in the future.
        """
        from .workflow import Workflow

        return Workflow.get_workflow(self)

    @property
    def is_active(self):
        return is_within_period(self.active_from, self.active_until)

    def admin_is_active(self):
        return self.is_active

    admin_is_active.short_description = "active"  # type: ignore
    admin_is_active.boolean = True  # type: ignore

    @property
    def combined_fields(self):
        return self.get_combined_fields()

    def get_combined_fields(self, base_language: str = DEFAULT_LANGUAGE):
        """
        See ../graphql.py:FullSurveyType.resolve_combined_fields
        for documentation.
        """
        # TODO as an optimization, store boolean field in survey model that indicates
        # whether the fields are the same across languages. If so, return the fields
        # from the base language directly.

        # if a specific language is requested, put it first
        languages = sorted(
            self.languages.all().only("language", "fields"),
            key=lambda form: form.language != base_language,
        )

        return merge_fields(languages)

    def refresh_cached_key_fields(self, form: Form) -> None:
        """
        cached_key_fields is denormalized from the isKeyField flag of the fields of the
        language version (Form) being edited. Key field status is a survey-level concept,
        so the flag is also synced to the other language versions.
        """
        key_field_slugs = [field["slug"] for field in form.fields if field.get("isKeyField")]
        key_fields_changed = self.cached_key_fields != key_field_slugs

        self.cached_key_fields = key_field_slugs
        self.save(update_fields=["cached_key_fields"])

        for other_form in self.languages.exclude(pk=form.pk):
            changed = False
            for field in other_form.fields:
                desired = field["slug"] in key_field_slugs
                if bool(field.get("isKeyField")) != desired:
                    if desired:
                        field["isKeyField"] = True
                    else:
                        field.pop("isKeyField", None)
                    changed = True
            if changed:
                other_form.save(update_fields=["fields", "cached_enriched_fields"])

        if key_fields_changed:
            from .response import Response

            Response.refresh_cached_fields_qs(self.current_responses)

    def get_form(self, requested_language: str) -> Form | None:
        from .form import Form

        try:
            return self.languages.get(language=requested_language)
        except Form.DoesNotExist:
            pass

        for language in SUPPORTED_LANGUAGES:
            if language.code == requested_language:
                # already tried above, skip one extra query
                continue

            try:
                return self.languages.get(language=language.code)
            except Form.DoesNotExist:
                pass

        return None

    def get_title(self, lang: str = DEFAULT_LANGUAGE) -> str | None:
        form = self.get_form(lang)
        return form.title if form is not None else None

    @property
    def current_responses(self):
        from .response import Response

        return Response.objects.filter(
            form__in=self.languages.all(),
            superseded_by=None,
        ).order_by("revision_created_at")

    @property
    def all_responses(self):
        from .response import Response

        return Response.objects.filter(
            form__in=self.languages.all(),
        ).order_by("revision_created_at")

    @cached_property
    def title_dict(self):
        """
        Returns a dict of language code -> title for this survey.
        """
        return {form.language: form.title for form in self.languages.all()}

    def can_be_deleted_by(self, request: HttpRequest):
        return self.workflow.is_allowed(request, operation="delete") and not self.languages.exists()

    def can_responses_be_deleted_by(self, request: HttpRequest) -> CanResponsesBeDeleted:
        return self.workflow.responses_can_be_deleted_by(request)

    def get_next_sequence_number(self):
        return (self.current_responses.all().aggregate(models.Max("sequence_number"))["sequence_number__max"] or 0) + 1

    def with_mandatory_fields(self) -> Self:
        if not self.slug:
            raise ValueError("slug must be set before calling with_mandatory_fields")
        if self.app is None:
            raise ValueError("app must be set before calling with_mandatory_fields")
        if self.purpose is None:
            raise ValueError("purpose must be set before calling with_mandatory_fields")

        if self.universe_id is None:
            self.universe = self._get_universe()

        match self.app:
            case DimensionApp.PROGRAM if self.purpose == SurveyPurpose.FEEDBACK:
                # Feedback comes from the audience, not from people the event already has a
                # relationship with, so the login, profile and registry requirements of the
                # other program forms must not be forced on it.
                if self.event.program_v2_event_meta is None:
                    raise ValueError(f"Event {self.event} does not have a program v2 event meta")

                if self.anonymity == Anonymity.NAME_AND_EMAIL:
                    self.login_required = True

            case DimensionApp.PROGRAM:
                meta = self.event.program_v2_event_meta
                if meta is None:
                    raise ValueError(f"Event {self.event} does not have a program v2 event meta")

                if meta.default_registry is None:
                    raise ValueError(f"Event {self.event} does not have a default registry for program v2")

                self.login_required = True
                self.anonymity = Anonymity.FULL_PROFILE
                self.registry = meta.default_registry

                if self.purpose == SurveyPurpose.DEFAULT:
                    # The program offer workflow uses a dimension to lock responses from editing.
                    self.responses_editable_until = self.event.end_time

            case DimensionApp.FORMS:
                if self.purpose != SurveyPurpose.DEFAULT:
                    raise ValueError(f"{self.purpose} is not a valid purpose for FORMS app")

                if self.anonymity == Anonymity.NAME_AND_EMAIL:
                    self.login_required = True

            case _:
                raise NotImplementedError(self.app)

        if self.parent is not None and self.profile_field_selector | self.parent.profile_field_selector != (
            self.profile_field_selector
        ):
            raise ValueError("A follow-up survey must select at least the profile fields its parent selects")

        return self

    @transaction.atomic
    def clone(
        self,
        event: Event,
        slug: str,
        app: DimensionApp,
        purpose: SurveyPurpose,
        anonymity: Anonymity | None = None,
        created_by: AbstractBaseUser | None = None,
        registry: Registry | None = None,
    ):
        """
        Clones this survey with its language versions (but not responses). A stand-alone
        survey (app=FORMS) gets a fresh clone of this survey's Universe, including its
        dimensions and values. A program form (app=PROGRAM) uses the target event's shared
        program Universe (an invite uses the involvement Universe); dimensions its fields
        refer to that the target Universe lacks are copied over, existing ones are kept as is.
        Some fields are not copied over because they make no sense or might cause data leaks.
        """
        survey = Survey(
            event=event,
            slug=slug,
            app=app,
            purpose=purpose,
            anonymity=self.anonymity if anonymity is None else anonymity,
            login_required=self.login_required,
            max_responses_per_user=self.max_responses_per_user,
            protect_responses=self.protect_responses,
            retention_period=self.retention_period,
            created_by=created_by,
            registry=self.registry if registry is None else registry,
        )

        if app == DimensionApp.FORMS:
            survey.universe = self.universe.clone(scope=event.scope, slug=slug)

        survey.with_mandatory_fields()
        survey.save()

        if app == DimensionApp.FORMS:
            field_overrides = {}
        else:
            field_overrides = self._qualify_dimension_fields_for_clone(survey)
            self._copy_missing_field_dimensions(survey, field_overrides)

        cloned_forms = [
            form.clone(survey, created_by=created_by, field_overrides=field_overrides) for form in self.languages.all()
        ]

        # cached_key_fields is denormalized from the isKeyField flag of the (cloned) form fields.
        if cloned_forms:
            survey.refresh_cached_key_fields(cloned_forms[0])

        return survey

    def _qualify_dimension_fields_for_clone(self, target: Survey) -> dict[str, dict]:
        """
        Returns per field slug the attributes to override in the cloned forms so that each
        dimension field keeps referring to the same kind of universe it referred to in this
        survey. Needed when the clone lives in a different universe app than the source, eg.
        when a legacy invite form in the program universe is cloned into the involvement universe.
        """
        from kompassi.program_v2.dimensions import LEGACY_INVITE_HOST_DIMENSION_SLUGS

        if self.universe.app == target.universe.app:
            return {}

        overrides: dict[str, dict] = {}
        for form in self.languages.all():
            for field in form.fields:
                if field.get("type") not in DIMENSION_FIELD_TYPES or field.get("dimensionUniverse"):
                    continue

                dimension_slug = field.get("dimension", "")
                if self.universe.app == DimensionApp.PROGRAM and dimension_slug in LEGACY_INVITE_HOST_DIMENSION_SLUGS:
                    universe_app = DimensionApp.INVOLVEMENT
                else:
                    universe_app = self.universe.app

                overrides[field["slug"]] = dict(dimensionUniverse=universe_app.value)

        return overrides

    def _copy_missing_field_dimensions(self, target: Survey, field_overrides: dict[str, dict]) -> list[Dimension]:
        """
        Saving a Form resolves the dimension of each dimension field in the universe the
        field refers to, so a cloned form can only be saved once every dimension it refers
        to exists in the universe the cloned field refers to. Each missing dimension is copied
        from the universe the source field refers to.
        """
        sources_by_target: dict[Universe, dict[str, Universe]] = {}
        for form in self.languages.all():
            for field in form.fields:
                if field.get("type") not in DIMENSION_FIELD_TYPES or not (dimension_slug := field.get("dimension")):
                    continue
                source_universe = self.resolve_dimension_universe(field.get("dimensionUniverse"))
                cloned_field = {**field, **field_overrides.get(field["slug"], {})}
                target_universe = target.resolve_dimension_universe(cloned_field.get("dimensionUniverse"))
                sources_by_target.setdefault(target_universe, {})[dimension_slug] = source_universe

        copied: list[Dimension] = []
        for target_universe, sources in sources_by_target.items():
            existing_slugs = set(target_universe.dimensions.filter(slug__in=sources).values_list("slug", flat=True))
            missing_dimensions = [
                dimension
                for source_universe in set(sources.values())
                for dimension in source_universe.dimensions.filter(
                    slug__in={slug for slug, source in sources.items() if source == source_universe} - existing_slugs
                )
                .prefetch_related("values")
                .order_by("order")
            ]
            dimension_dtos = [DimensionDTO.from_dimension(dimension) for dimension in missing_dimensions]
            if dimension_dtos:
                copied.extend(DimensionDTO.save_many(target_universe, dimension_dtos))

        return copied

    @transaction.atomic
    def set_default_response_dimension_values(
        self,
        values_to_set: Mapping[str, Collection[str]],
        cache: DimensionCache,
    ):
        from .survey_default_response_dimension_value import SurveyDefaultResponseDimensionValue

        if cache.universe.id != self.universe_id:
            raise AssertionError(f"Expected cache to be of the survey universe ({cache.universe} != {self.universe})")

        set_dimension_values(SurveyDefaultResponseDimensionValue, self, values_to_set, cache)

    @transaction.atomic
    def set_default_involvement_dimension_values(
        self,
        values_to_set: Mapping[str, Collection[str]],
        cache: DimensionCache,
    ):
        from .survey_default_involvement_dimension_value import SurveyDefaultInvolvementDimensionValue

        if cache.universe.app != DimensionApp.INVOLVEMENT:
            raise AssertionError(f"Expected involvement dimensions cache, got {cache.universe.app}")

        set_dimension_values(SurveyDefaultInvolvementDimensionValue, self, values_to_set, cache)

    def refresh_cached_default_dimensions(self):
        self.cached_default_response_dimensions = build_cached_dimensions(self.default_response_dimensions.all())
        self.cached_default_involvement_dimensions = build_cached_dimensions(self.default_involvement_dimensions.all())
        self.save(
            update_fields=[
                "cached_default_response_dimensions",
                "cached_default_involvement_dimensions",
            ]
        )

    @classmethod
    def refresh_cached_default_dimensions_qs(
        cls,
        surveys: models.QuerySet[Survey],
        batch_size: int = 100,
    ):
        bulk_update = []
        for survey in surveys:
            try:
                survey.cached_default_response_dimensions = build_cached_dimensions(
                    survey.default_response_dimensions.all()
                )
                survey.cached_default_involvement_dimensions = build_cached_dimensions(
                    survey.default_involvement_dimensions.all()
                )
            except Exception as e:
                logger.error(f"Error refreshing cached dimensions for survey {survey}", exc_info=e)
            else:
                bulk_update.append(survey)
        Survey.objects.bulk_update(
            bulk_update,
            [
                "cached_default_response_dimensions",
                "cached_default_involvement_dimensions",
            ],
            batch_size=batch_size,
        )


@dataclass
class SurveyDTO:
    """
    A helper to ergonomically create surveys in setup scripts.

    For a survey of event tracon2024 and slug hackathon-signup that is available in English and Finnish,
    the following files should be created:
    - forms/hackathon-signup-fi.yml
    - forms/hackathon-signup-en.yml
    - an optional forms/hackathon-signup-dimensions.yml for dimensions

    If the survey already exists, its settings are not updated.
    If a language version (form) already exists, only fields are updated - other settings are not updated.
    If dimensions already exist, they are not updated.
    This is to avoid overwriting user data.
    """

    slug: str
    login_required: bool = False
    max_responses_per_user: int = 0
    anonymity: str = "SOFT"
    active_from: datetime | None = None
    active_until: datetime | None = None

    def save(self, event: Event, overwrite=False) -> Survey:
        from .form import Form

        defaults = dataclasses.asdict(self)  # type: ignore
        slug = defaults.pop("slug")

        if not overwrite and Survey.objects.filter(event=event, slug=slug).exists():
            return Survey.objects.get(event=event, slug=slug)

        survey, created = Survey.objects.update_or_create(event=event, slug=slug, defaults=defaults)
        log_get_or_create(logger, survey, created)

        # TODO resource_stream must die
        try:
            with resource_stream(f"kompassi.events.{event.slug}", f"forms/{slug}-dimensions.yml") as f:
                data = yaml.safe_load(f)
        except FileNotFoundError:
            pass
        else:
            dimensions = [DimensionDTO.model_validate(dimension) for dimension in data]
            DimensionDTO.save_many(survey.universe, dimensions)

        last_form: Form | None = None
        for language in SUPPORTED_LANGUAGES:
            try:
                with resource_stream(f"kompassi.events.{event.slug}", f"forms/{slug}-{language.code}.yml") as f:
                    data = yaml.safe_load(f)
            except FileNotFoundError:
                continue

            form, created = Form.objects.update_or_create(
                event=event,
                survey=survey,
                language=language.code,
                defaults=data,
            )
            log_get_or_create(logger, form, created)
            last_form = form

        # cached_key_fields is denormalized from the isKeyField flag of the form fields.
        if last_form is not None:
            survey.refresh_cached_key_fields(last_form)

        return survey
