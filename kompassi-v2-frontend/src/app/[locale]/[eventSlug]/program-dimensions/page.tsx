import { SignInRequired } from "@con2/components";
import { notFound } from "next/navigation";

import {
  copyDimensions,
  createDimension,
  createDimensionValue,
  deleteDimension,
  deleteDimensionValue,
  reorderDimensions,
  reorderDimensionValues,
  updateDimension,
  updateDimensionValue,
} from "./actions";
import { graphql } from "@/__generated__";
import { getClient } from "@/apolloClient";
import { auth } from "@/auth";
import CopyDimensions from "@/components/dimensions/CopyDimensions";
import { DimensionEditor } from "@/components/dimensions/DimensionEditor";
import ProgramAdminView from "@/components/program/ProgramAdminView";
import getPageTitle from "@/helpers/getPageTitle";
import { getTranslations } from "@/translations";

const query = graphql(`
  query ProgramDimensionsList($eventSlug: String!, $locale: String!) {
    event(slug: $eventSlug) {
      name
      slug

      program {
        dimensions(publicOnly: false) {
          ...DimensionEditor
        }
      }
    }
  }
`);

interface Props {
  params: Promise<{
    locale: string;
    eventSlug: string;
  }>;
  searchParams: Promise<Record<string, string>>;
}

export const revalidate = 0;

export async function generateMetadata(props: Props) {
  const params = await props.params;
  const { locale, eventSlug } = params;
  const translations = getTranslations(locale);

  // TODO encap
  const session = await auth();
  if (!session) {
    return translations.SignInRequired.metadata;
  }

  const t = translations.Survey;

  const resp = await getClient().query({
    query,
    variables: { locale, eventSlug },
  });
  const data = resp.data;

  if (!data.event?.program?.dimensions) {
    notFound();
  }

  const title = getPageTitle({
    translations,
    event: data.event,
    viewTitle: t.attributes.dimensions,
  });

  return { title };
}

export default async function ProgramDimensionsPage(props: Props) {
  // The admin tabs forward the query string to the other tabs, where every parameter
  // is a dimension filter, so the copy flow parameters must not reach them.
  const { copy, copyFrom, ...searchParams } = await props.searchParams;
  const params = await props.params;
  const { locale, eventSlug } = params;
  const translations = getTranslations(locale);

  // TODO encap
  const session = await auth();
  if (!session) {
    return (
      <SignInRequired
        messages={translations.SignInRequired}
        providerId="kompassi"
        locale={locale}
      />
    );
  }

  const { data } = await getClient().query({
    query,
    variables: { locale, eventSlug },
  });

  if (!data.event?.program?.dimensions) {
    notFound();
  }

  const dimensions = data.event.program.dimensions;

  return (
    <ProgramAdminView
      translations={translations}
      event={data.event}
      active="dimensions"
      searchParams={searchParams}
    >
      <CopyDimensions
        messages={translations.Survey.copyDimensions}
        locale={locale}
        searchParams={{ copy, copyFrom }}
        path={`/${eventSlug}/program-dimensions`}
        targetScopeSlug={eventSlug}
        targetUniverseSlug="program"
        targetDimensions={dimensions}
        onCopy={copyDimensions.bind(null, locale, eventSlug)}
      />
      <DimensionEditor
        dimensions={dimensions}
        translations={translations}
        onCreateDimension={createDimension.bind(null, locale, eventSlug)}
        onUpdateDimension={updateDimension.bind(null, locale, eventSlug)}
        onDeleteDimension={deleteDimension.bind(null, locale, eventSlug)}
        onReorderDimensions={reorderDimensions.bind(null, locale, eventSlug)}
        onCreateDimensionValue={createDimensionValue.bind(
          null,
          locale,
          eventSlug,
        )}
        onUpdateDimensionValue={updateDimensionValue.bind(
          null,
          locale,
          eventSlug,
        )}
        onDeleteDimensionValue={deleteDimensionValue.bind(
          null,
          locale,
          eventSlug,
        )}
        onReorderDimensionValues={reorderDimensionValues.bind(
          null,
          locale,
          eventSlug,
        )}
      />
    </ProgramAdminView>
  );
}
