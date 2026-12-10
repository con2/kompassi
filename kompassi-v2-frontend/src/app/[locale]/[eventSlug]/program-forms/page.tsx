import {
  Column,
  DataTable,
  SignInRequired,
  CopyButton,
  formatDateTime,
  ModalButton,
} from "@con2/components";
import { Temporal } from "@js-temporal/polyfill";
import Link from "next/link";
import { notFound } from "next/navigation";

import { ButtonGroup } from "react-bootstrap";
import { createProgramForm } from "./actions";
import { graphql } from "@/__generated__";
import { OfferFormFragment, SurveyPurpose } from "@/__generated__/graphql";
import { getClient } from "@/apolloClient";
import { auth } from "@/auth";
import { Field } from "@/components/forms/models";
import { slugPattern } from "@/components/forms/slugPatterns";
import { SchemaForm } from "@/components/forms/SchemaForm";
import ProgramAdminView from "@/components/program/ProgramAdminView";
import { publicUrl } from "@/config";
import getPageTitle from "@/helpers/getPageTitle";
import { getTranslations } from "@/translations";
import { getCopyFromDropdown } from "../surveys/fields";

// this fragment is just to give a name to the type so that we can import it from generated
graphql(`
  fragment OfferForm on FullSurveyType {
    slug
    title(lang: $locale)
    isActive
    activeFrom
    activeUntil
    countResponses
    purpose

    languages {
      language
    }
  }
`);

const query = graphql(`
  query ProgramFormsPage($eventSlug: String!, $locale: String) {
    profile {
      forms {
        surveys(relation: ACCESSIBLE) {
          ...ProfileSurvey
        }
      }
    }

    event(slug: $eventSlug) {
      slug
      name

      forms {
        surveys(
          includeInactive: true
          app: PROGRAM
          purpose: [DEFAULT, INVITE, FOLLOWUP, FEEDBACK]
        ) {
          ...OfferForm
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

export async function generateMetadata(props: Props) {
  const params = await props.params;
  const { locale, eventSlug } = params;
  const translations = getTranslations(locale);

  // TODO encap
  const session = await auth();
  if (!session) {
    return translations.SignInRequired.metadata;
  }

  const t = translations.Program.ProgramForm;

  const { data } = await getClient().query({
    query,
    variables: { eventSlug, locale },
  });

  if (!data.event?.forms?.surveys) {
    notFound();
  }

  const event = data.event;

  const title = getPageTitle({
    event,
    translations,
    viewTitle: t.listTitle,
  });

  return { title };
}

export const revalidate = 0;

export default async function ProgramFormsPage(props: Props) {
  const params = await props.params;
  const { locale, eventSlug } = params;
  const translations = getTranslations(locale);
  const session = await auth();

  // TODO encap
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
    variables: { eventSlug, locale },
  });

  if (!data.event?.forms?.surveys) {
    notFound();
  }

  const surveyT = translations.Survey;
  const t = translations.Program.ProgramForm;

  const columns: Column<OfferFormFragment>[] = [
    {
      slug: "slug",
      getCellContents: (survey) => <em>{survey.slug}</em>,
      ...surveyT.attributes.slug,
    },
    {
      slug: "title",
      title: surveyT.attributes.title,
    },
    {
      slug: "purpose",
      title: t.attributes.purpose.shortTitle,
      getCellContents: (survey) => {
        const purpose = survey.purpose;
        return t.attributes.purpose.choices[purpose].shortTitle;
      },
    },
    {
      slug: "isActive",
      title: surveyT.attributes.isActive.title,
      getCellContents: (survey) => {
        let activityEmoji = survey.isActive ? "✅" : "❌";
        let message = "";

        // TODO(#436) proper handling of event & session time zones
        // Change untilTime(t: String): String to UntilTime(props: { children: ReactNode }): ReactNode
        // and init as <….UntilTime><FormattedDateTime … /></UntilTime>?
        if (survey.isActive) {
          if (survey.activeUntil) {
            message = surveyT.attributes.isActive.untilTime(
              formatDateTime(survey.activeUntil, locale),
            );
          } else {
            message = surveyT.attributes.isActive.untilFurtherNotice;
          }
        } else {
          if (
            survey.activeFrom &&
            Temporal.Instant.compare(
              Temporal.Instant.from(survey.activeFrom),
              Temporal.Now.instant(),
            ) > 0
          ) {
            activityEmoji = "⏳";
            message = surveyT.attributes.isActive.openingAt(
              formatDateTime(survey.activeFrom, locale),
            );
          } else {
            message = surveyT.attributes.isActive.closed;
          }
        }

        return `${activityEmoji} ${message}`;
      },
    },
    {
      slug: "countResponses",
      title: surveyT.attributes.countResponses,
    },
    {
      slug: "languages",
      title: surveyT.attributes.languages,
      getCellContents: (survey) =>
        survey.languages
          .map((language) => language.language.toLowerCase())
          .join(", "),
    },
    {
      slug: "actions",
      title: surveyT.attributes.actions,
      getCellContents: (programForm) => {
        const fillInUrl = `/${eventSlug}/${programForm.slug}`;
        const adminUrl = `/${eventSlug}/program-forms/${programForm.slug}`;
        const absoluteUrl = `${publicUrl}${fillInUrl}`;
        const editButton = (
          <Link
            href={`${adminUrl}/edit`}
            className="btn btn-sm btn-outline-primary"
          >
            {surveyT.actions.editSurvey}…
          </Link>
        );

        // Neither is filled in at the address of the form: an invitation is accepted
        // at the invitation link, feedback is given at the program item.
        if (
          programForm.purpose === SurveyPurpose.Invite ||
          programForm.purpose === SurveyPurpose.Feedback
        ) {
          return (
            <ButtonGroup>
              {editButton}
              <Link
                href={`${adminUrl}/responses`}
                className="btn btn-sm btn-outline-primary"
              >
                {surveyT.actions.viewResponses}…
              </Link>
            </ButtonGroup>
          );
        }

        return (
          <ButtonGroup>
            {programForm.isActive ? (
              <Link href={fillInUrl} className="btn btn-sm btn-outline-primary">
                {surveyT.actions.fillIn.title}…
              </Link>
            ) : (
              <button
                disabled
                className="btn btn-sm btn-outline-primary"
                title={surveyT.actions.fillIn.disabledTooltip}
              >
                {surveyT.actions.fillIn.title}…
              </button>
            )}
            <CopyButton
              className="btn btn-sm btn-outline-primary"
              data={absoluteUrl}
              messages={surveyT.actions.share}
            />
            {editButton}
            {programForm.purpose === SurveyPurpose.Followup ? (
              <Link
                href={`${adminUrl}/responses`}
                className="btn btn-sm btn-outline-primary"
              >
                {surveyT.actions.viewResponses}…
              </Link>
            ) : (
              <Link
                href={`/${eventSlug}/program-offers/?form=${programForm.slug}`}
                className="btn btn-sm btn-outline-primary"
              >
                {t.actions.viewOffers}…
              </Link>
            )}
          </ButtonGroup>
        );
      },
    },
  ];

  const ProgramForms = data.event.forms.surveys;

  const createOfferFormFields: Field[] = [
    {
      slug: "slug",
      type: "SingleLineText",
      required: true,
      pattern: slugPattern,
      ...t.attributes.slug,
    },
    {
      slug: "purpose",
      type: "SingleSelect",
      presentation: "dropdown",
      required: true,
      title: t.attributes.purpose.title,
      helpText: t.attributes.purpose.helpText,
      choices: [
        {
          slug: "DEFAULT",
          title: t.attributes.purpose.choices.DEFAULT.title,
        },
        {
          slug: "INVITE",
          title: t.attributes.purpose.choices.INVITE.title,
        },
        {
          slug: "FOLLOWUP",
          title: t.attributes.purpose.choices.FOLLOWUP.title,
        },
        {
          slug: "FEEDBACK",
          title: t.attributes.purpose.choices.FEEDBACK.title,
        },
      ],
    },
    getCopyFromDropdown(surveyT, data.profile?.forms.surveys || []),
  ];

  const createOfferFormDefaults = {
    purpose: "DEFAULT",
  };

  return (
    <ProgramAdminView
      translations={translations}
      event={data.event}
      active="programForms"
      searchParams={{}} // Program dimension filters do not apply to program forms
      actions={
        <ModalButton
          className="btn btn-outline-primary"
          label={t.actions.createOfferForm.title + "…"}
          title={t.actions.createOfferForm.title}
          messages={t.actions.createOfferForm.modalActions}
          action={createProgramForm.bind(null, eventSlug)}
        >
          <SchemaForm
            fields={createOfferFormFields}
            values={createOfferFormDefaults}
            messages={translations.SchemaForm}
          />
        </ModalButton>
      }
    >
      <DataTable rows={ProgramForms} columns={columns}>
        <tfoot>
          <tr>
            <td colSpan={columns.length}>
              {t.tableFooter(ProgramForms.length)}
            </td>
          </tr>
        </tfoot>
      </DataTable>
    </ProgramAdminView>
  );
}
