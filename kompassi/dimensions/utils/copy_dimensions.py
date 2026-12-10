from __future__ import annotations

from collections.abc import Collection
from dataclasses import dataclass, field
from enum import Enum

from django.db import transaction
from django.db.models import Max

from kompassi.core.middleware import RequestWithCache

from ..models.dimension import Dimension
from ..models.dimension_dto import DimensionDTO
from ..models.dimension_value import DimensionValue
from ..models.universe import Universe

ORDER_STEP = 10

# Dimensions set up by code are ordered at or beyond these bounds to put them before or after
# the user defined ones (see setup_program_dimensions and setup_involvement_dimensions).
USER_DEFINED_ORDER_RANGE = (-8999, 8999)


class CopyDimensionSkipReason(Enum):
    TECHNICAL_DIMENSION_MISSING_FROM_TARGET = "TECHNICAL_DIMENSION_MISSING_FROM_TARGET"
    VALUES_CANNOT_BE_ADDED = "VALUES_CANNOT_BE_ADDED"


@dataclass
class MergedDimension:
    slug: str
    values_added: int


@dataclass
class SkippedDimension:
    slug: str
    reason: CopyDimensionSkipReason


@dataclass
class CopyDimensionsResult:
    created: list[str] = field(default_factory=list)
    merged: list[MergedDimension] = field(default_factory=list)
    skipped: list[SkippedDimension] = field(default_factory=list)


def _next_order(queryset) -> int:
    max_order = queryset.aggregate(max_order=Max("order"))["max_order"]
    return 0 if max_order is None else max_order + ORDER_STEP


def copy_dimensions(
    source: Universe,
    target: Universe,
    dimension_slugs: Collection[str],
    request: RequestWithCache,
) -> CopyDimensionsResult:
    """
    Copies the named dimensions of `source` into `target` without changing or removing
    anything `target` already has. A dimension that `target` lacks is created with the
    values of the source dimension. A dimension that `target` already has keeps its
    settings and values and only gains the values it lacks.

    Technical dimensions are never created and technical values are never copied, because
    they are managed by the code that relies on them.

    The caller is responsible for checking that the user may read the dimensions of `source`
    and create dimensions in `target`.

    :raises Dimension.DoesNotExist: if `source` does not have all of the named dimensions.
    """
    source_dimensions = list(
        source.dimensions.filter(slug__in=dimension_slugs).prefetch_related("values").order_by("order", "slug")
    )
    if unknown_slugs := set(dimension_slugs) - {dimension.slug for dimension in source_dimensions}:
        raise Dimension.DoesNotExist(f"No such dimensions in {source}: {sorted(unknown_slugs)}")

    result = CopyDimensionsResult()
    new_dimension_dtos: list[DimensionDTO] = []
    new_values: list[DimensionValue] = []

    with transaction.atomic():
        target_dimensions = {
            dimension.slug: dimension for dimension in target.dimensions.filter(slug__in=dimension_slugs)
        }
        next_dimension_order = _next_order(target.dimensions.filter(order__range=USER_DEFINED_ORDER_RANGE))

        for source_dimension in source_dimensions:
            slug = source_dimension.slug
            source_values = [value for value in source_dimension.values.all() if not value.is_technical]
            target_dimension = target_dimensions.get(slug)

            if target_dimension is None:
                if source_dimension.is_technical:
                    result.skipped.append(
                        SkippedDimension(slug, CopyDimensionSkipReason.TECHNICAL_DIMENSION_MISSING_FROM_TARGET)
                    )
                    continue

                dimension_dto = DimensionDTO.from_dimension(source_dimension)
                dimension_dto.order = next_dimension_order
                dimension_dto.choices = [choice for choice in dimension_dto.choices or [] if not choice.is_technical]
                next_dimension_order += ORDER_STEP
                new_dimension_dtos.append(dimension_dto)
                result.created.append(slug)
                continue

            if not target_dimension.can_values_be_created_by(request):
                result.skipped.append(SkippedDimension(slug, CopyDimensionSkipReason.VALUES_CANNOT_BE_ADDED))
                continue

            existing_value_slugs = set(target_dimension.values.values_list("slug", flat=True))
            missing_values = [value for value in source_values if value.slug not in existing_value_slugs]
            next_value_order = _next_order(target_dimension.values.all())
            new_values.extend(
                DimensionValue(
                    dimension=target_dimension,
                    slug=value.slug,
                    is_subject_locked=value.is_subject_locked,
                    color=value.color,
                    # NOTE SUPPORTED_LANGUAGES
                    title_en=value.title_en,
                    title_fi=value.title_fi,
                    title_sv=value.title_sv,
                    order=next_value_order + index * ORDER_STEP,
                )
                for index, value in enumerate(missing_values)
            )
            result.merged.append(MergedDimension(slug, len(missing_values)))

        changed_dimensions: list[Dimension] = []
        if new_dimension_dtos:
            changed_dimensions.extend(DimensionDTO.save_many(target, new_dimension_dtos))
        if new_values:
            # DimensionDTO.save_many would overwrite the titles of values the target already has.
            DimensionValue.objects.bulk_create(new_values)
            changed_dimensions.extend(value.dimension for value in new_values)

        if changed_dimensions:
            # Dependents are refreshed per universe, so any one changed dimension will do.
            changed_dimensions[0].refresh_dependents()

    return result
