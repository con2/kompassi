import graphene

from kompassi.core.middleware import RequestWithCache

from ...models.universe import Universe
from ...utils.copy_dimensions import CopyDimensionSkipReason, copy_dimensions

CopyDimensionSkipReasonType = graphene.Enum.from_enum(CopyDimensionSkipReason)


class MergedDimensionType(graphene.ObjectType):
    slug = graphene.NonNull(graphene.String)
    values_added = graphene.NonNull(graphene.Int)


class SkippedDimensionType(graphene.ObjectType):
    slug = graphene.NonNull(graphene.String)
    reason = graphene.NonNull(CopyDimensionSkipReasonType)


class CopyDimensionsInput(graphene.InputObjectType):
    source_scope_slug = graphene.String(required=True)
    source_universe_slug = graphene.String(required=True)
    target_scope_slug = graphene.String(required=True)
    target_universe_slug = graphene.String(required=True)
    dimension_slugs = graphene.List(graphene.NonNull(graphene.String), required=True)


class CopyDimensions(graphene.Mutation):
    """
    Copies dimensions from one universe into another. Nothing in the target is changed or
    removed: a dimension the target already has only gains the values it lacks.
    """

    class Arguments:
        input = CopyDimensionsInput(required=True)

    created = graphene.NonNull(
        graphene.List(graphene.NonNull(graphene.String)),
        description="Slugs of the dimensions that were created in the target.",
    )
    merged = graphene.NonNull(
        graphene.List(graphene.NonNull(MergedDimensionType)),
        description="Dimensions that the target already had, with the number of values each gained.",
    )
    skipped = graphene.NonNull(graphene.List(graphene.NonNull(SkippedDimensionType)))

    @staticmethod
    def mutate(
        root,
        info,
        input: CopyDimensionsInput,
    ):
        request: RequestWithCache = info.context

        universes = Universe.objects.select_related("scope__event", "scope__organization")
        source = universes.get(scope__slug=input.source_scope_slug, slug=input.source_universe_slug)
        target = universes.get(scope__slug=input.target_scope_slug, slug=input.target_universe_slug)

        if source == target:
            raise Exception("Cannot copy dimensions from a universe into itself.")

        if not source.can_dimensions_be_queried_by(request):
            raise Exception("You cannot read the dimensions of the source universe.")

        if not target.can_dimensions_be_created_by(request):
            raise Exception("You cannot create dimensions in this universe.")

        result = copy_dimensions(source, target, input.dimension_slugs, request)  # type: ignore

        return CopyDimensions(
            created=result.created,
            merged=result.merged,
            skipped=result.skipped,
        )  # type: ignore
