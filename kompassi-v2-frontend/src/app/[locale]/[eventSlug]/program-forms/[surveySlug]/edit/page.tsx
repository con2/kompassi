import { SignInRequired, SubmitButton } from "@con2/components";
import { notFound } from "next/navigation";

import { updateProgramForm } from "./actions";
import ProgramFormEditorView from "./ProgramFormEditorView";
import { graphql } from "@/__generated__";
import { SurveyPurpose } from "@/__generated__/graphql";
import { getClient } from "@/apolloClient";
import { auth } from "@/auth";
import { Field } from "@/components/forms/models";
import { SchemaForm } from "@/components/forms/SchemaForm";
import getPageTitle from "@/helpers/getPageTitle";
import { getTranslations } from "@/translations";

graphql(`
  fragment EditProgramForm on FullSurveyType {
    slug
    title(lang: $locale)
    activeFrom
    activeUntil
    loginRequired
    canRemove
    canGrantAccess
    purpose

    languages {
      title
      language
      canRemove
    }
  }
`);

const query = graphql(`
  query EditProgramFormPage(
    $eventSlug: String!
    $surveySlug: String!
    $locale: String
  ) {
    event(slug: $eventSlug) {
      name
      slug

      forms {
        survey(slug: $surveySlug, app: PROGRAM) {
          ...EditProgramForm
        }
      }
    }
  }
`);

interface Props {
  params: Promise<{
    locale: string;
    eventSlug: string;
    surveySlug: string;
  }>;
}

export const revalidate = 0;

export async function generateMetadata(props: Props) {
  const params = await props.params;
  const { locale, eventSlug, surveySlug } = params;
  const translations = getTranslations(locale);

  // TODO encap
  const session = await auth();
  if (!session) {
    return translations.SignInRequired.metadata;
  }

  const t = translations.Survey;

  const { data } = await getClient().query({
    query,
    variables: { eventSlug, surveySlug, locale },
  });

  if (!data.event?.forms?.survey) {
    notFound();
  }

  const title = getPageTitle({
    translations,
    event: data.event,
    subject: data.event.forms.survey.title,
    viewTitle: t.editSurveyPage.title,
  });

  return { title };
}

export default async function EditSurveyPage(props: Props) {
  const params = await props.params;
  const { locale, eventSlug, surveySlug } = params;
  const translations = getTranslations(locale);
  const t = translations.Program.ProgramForm;
  const surveyT = translations.Survey;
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
    variables: { eventSlug, surveySlug, locale },
  });

  if (!data?.event?.forms?.survey) {
    notFound();
  }

  const survey = data?.event?.forms?.survey;

  const fields: Field[] = [
    {
      slug: "purpose",
      type: "SingleSelect",
      presentation: "dropdown",
      readOnly: true,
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
    {
      slug: "activeFrom",
      type: "DateTimeField",
      ...surveyT.attributes.activeFrom,
    },
    {
      slug: "activeUntil",
      type: "DateTimeField",
      ...surveyT.attributes.activeUntil,
    },
  ];

  // Other program forms always require sign-in.
  if (survey.purpose === SurveyPurpose.Feedback) {
    fields.push({
      slug: "loginRequired",
      type: "SingleCheckbox",
      ...surveyT.attributes.loginRequired,
    });
  }

  return (
    <ProgramFormEditorView
      translations={translations}
      event={data.event}
      survey={survey}
      activeTab="properties"
    >
      <form action={updateProgramForm.bind(null, eventSlug, surveySlug)}>
        <SchemaForm
          fields={fields}
          values={survey}
          messages={translations.SchemaForm}
          locale={locale}
        />
        <SubmitButton>{surveyT.actions.saveProperties}</SubmitButton>
      </form>
    </ProgramFormEditorView>
  );
}
