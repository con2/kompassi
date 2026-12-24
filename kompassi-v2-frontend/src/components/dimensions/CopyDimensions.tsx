import Link from "next/link";

import { graphql } from "@/__generated__";
import { DimensionEditorFragment } from "@/__generated__/graphql";
import { getClient } from "@/apolloClient";
import type { Translations } from "@/translations/en";

const universesQuery = graphql(`
  query CopyDimensionsUniverses($locale: String!) {
    profile {
      dimensions {
        universes {
          scopeSlug
          scopeName
          slug
          title(lang: $locale)
        }
      }
    }
  }
`);

const sourceQuery = graphql(`
  query CopyDimensionsSource(
    $scopeSlug: String!
    $universeSlug: String!
    $locale: String!
  ) {
    profile {
      dimensions {
        universe(scopeSlug: $scopeSlug, universeSlug: $universeSlug) {
          scopeName
          title(lang: $locale)
          dimensions {
            slug
            title(lang: $locale)
            isTechnical
            values(lang: $locale) {
              slug
              isTechnical
            }
          }
        }
      }
    }
  }
`);

// A page that renders CopyDimensions must not use these query string parameters itself.
export interface CopyDimensionsSearchParams {
  copy?: string;
  copyFrom?: string;
}

interface Props {
  messages: Translations["Survey"]["copyDimensions"];
  locale: string;
  searchParams: CopyDimensionsSearchParams;

  /** Path of the page that renders this component, without query string. */
  path: string;
  targetScopeSlug: string;
  targetUniverseSlug: string;
  targetDimensions: DimensionEditorFragment[];

  onCopy(
    sourceScopeSlug: string,
    sourceUniverseSlug: string,
    formData: FormData,
  ): Promise<void>;
}

const universeKeySeparator = "/";

export default async function CopyDimensions({
  messages: t,
  locale,
  searchParams,
  path,
  targetScopeSlug,
  targetUniverseSlug,
  targetDimensions,
  onCopy,
}: Props) {
  if (searchParams.copyFrom) {
    const [sourceScopeSlug, sourceUniverseSlug] =
      searchParams.copyFrom.split(universeKeySeparator);
    return (
      <Card title={t.title}>
        <SelectDimensions
          messages={t}
          locale={locale}
          path={path}
          sourceScopeSlug={sourceScopeSlug ?? ""}
          sourceUniverseSlug={sourceUniverseSlug ?? ""}
          targetDimensions={targetDimensions}
          onCopy={onCopy}
        />
      </Card>
    );
  }

  if (searchParams.copy) {
    return (
      <Card title={t.title}>
        <SelectSource
          messages={t}
          locale={locale}
          path={path}
          targetScopeSlug={targetScopeSlug}
          targetUniverseSlug={targetUniverseSlug}
        />
      </Card>
    );
  }

  return (
    <div className="mb-3">
      <Link className="btn btn-outline-primary btn-sm" href={`${path}?copy=1`}>
        {t.open}
      </Link>
    </div>
  );
}

function Card({
  title,
  children,
}: {
  title: string;
  children: React.ReactNode;
}) {
  return (
    <div className="card mb-4">
      <div className="card-body">
        <h5 className="card-title">{title}</h5>
        {children}
      </div>
    </div>
  );
}

async function SelectSource({
  messages: t,
  locale,
  path,
  targetScopeSlug,
  targetUniverseSlug,
}: Pick<
  Props,
  "messages" | "locale" | "path" | "targetScopeSlug" | "targetUniverseSlug"
>) {
  const { data } = await getClient().query({
    query: universesQuery,
    variables: { locale },
  });

  const universes = (data.profile?.dimensions.universes ?? []).filter(
    (universe) =>
      universe.scopeSlug !== targetScopeSlug ||
      universe.slug !== targetUniverseSlug,
  );

  if (universes.length === 0) {
    return (
      <>
        <p>{t.source.noSources}</p>
        <Link className="btn btn-outline-secondary" href={path}>
          {t.cancel}
        </Link>
      </>
    );
  }

  const universesByScope = Map.groupBy(
    universes,
    (universe) => universe.scopeSlug,
  );

  return (
    <form method="get" action={path}>
      <label className="form-label" htmlFor="copyFrom">
        {t.source.label}
      </label>
      <select
        className="form-select mb-3"
        id="copyFrom"
        name="copyFrom"
        required
      >
        {Array.from(universesByScope.values(), (scopeUniverses) => (
          <optgroup
            key={scopeUniverses[0].scopeSlug}
            label={scopeUniverses[0].scopeName}
          >
            {scopeUniverses.map((universe) => (
              <option
                key={universe.slug}
                value={[universe.scopeSlug, universe.slug].join(
                  universeKeySeparator,
                )}
              >
                {universe.title}
              </option>
            ))}
          </optgroup>
        ))}
      </select>
      <button type="submit" className="btn btn-primary me-2">
        {t.source.submit}
      </button>
      <Link className="btn btn-outline-secondary" href={path}>
        {t.cancel}
      </Link>
    </form>
  );
}

async function SelectDimensions({
  messages: t,
  locale,
  path,
  sourceScopeSlug,
  sourceUniverseSlug,
  targetDimensions,
  onCopy,
}: Pick<
  Props,
  "messages" | "locale" | "path" | "targetDimensions" | "onCopy"
> & {
  sourceScopeSlug: string;
  sourceUniverseSlug: string;
}) {
  const { data } = await getClient().query({
    query: sourceQuery,
    variables: {
      locale,
      scopeSlug: sourceScopeSlug,
      universeSlug: sourceUniverseSlug,
    },
  });

  const source = data.profile?.dimensions.universe;
  const changeSource = (
    <Link className="btn btn-outline-secondary me-2" href={`${path}?copy=1`}>
      {t.source.change}
    </Link>
  );
  const cancel = (
    <Link className="btn btn-outline-secondary" href={path}>
      {t.cancel}
    </Link>
  );

  if (!source) {
    return (
      <>
        <div className="alert alert-danger">{t.source.notFound}</div>
        {changeSource}
        {cancel}
      </>
    );
  }

  const targetDimensionsBySlug = new Map(
    targetDimensions.map((dimension) => [dimension.slug, dimension]),
  );

  // Mirrors what the copyDimensions mutation will do with each dimension,
  // leaving out the dimensions it would skip.
  const candidates = source.dimensions.flatMap((dimension) => {
    const targetDimension = targetDimensionsBySlug.get(dimension.slug);
    const valueSlugs = dimension.values
      .filter((value) => !value.isTechnical)
      .map((value) => value.slug);

    if (!targetDimension) {
      return dimension.isTechnical
        ? []
        : [
            {
              dimension,
              status: t.dimensions.status.newDimension(valueSlugs.length),
              canCopy: true,
            },
          ];
    }

    if (!targetDimension.canAddValues) {
      return [];
    }

    const targetValueSlugs = new Set(
      targetDimension.values.map((value) => value.slug),
    );
    const countNewValues = valueSlugs.filter(
      (slug) => !targetValueSlugs.has(slug),
    ).length;

    return [
      {
        dimension,
        status:
          countNewValues > 0
            ? t.dimensions.status.newValues(countNewValues)
            : t.dimensions.status.upToDate,
        canCopy: countNewValues > 0,
      },
    ];
  });

  const sourceTitle = `${source.scopeName}: ${source.title}`;

  if (!candidates.some((candidate) => candidate.canCopy)) {
    return (
      <>
        <h6>{t.dimensions.title(sourceTitle)}</h6>
        <p>{t.dimensions.nothingToCopy}</p>
        {changeSource}
        {cancel}
      </>
    );
  }

  return (
    <form action={onCopy.bind(null, sourceScopeSlug, sourceUniverseSlug)}>
      <h6>{t.dimensions.title(sourceTitle)}</h6>
      <p className="form-text">{t.dimensions.description}</p>
      <div className="mb-3">
        {candidates.map(({ dimension, status, canCopy }) => {
          const id = `copyDimensions-${dimension.slug}`;
          return (
            <div className="form-check" key={dimension.slug}>
              <input
                className="form-check-input"
                type="checkbox"
                id={id}
                name="dimensionSlugs"
                value={dimension.slug}
                defaultChecked={canCopy}
                disabled={!canCopy}
              />
              <label className="form-check-label" htmlFor={id}>
                {dimension.title || dimension.slug}{" "}
                <code className="me-2">{dimension.slug}</code>
                <span
                  className={`badge ${canCopy ? "text-bg-primary" : "text-bg-secondary"}`}
                >
                  {status}
                </span>
              </label>
            </div>
          );
        })}
      </div>
      <button type="submit" className="btn btn-primary me-2">
        {t.submit}
      </button>
      {changeSource}
      {cancel}
    </form>
  );
}
