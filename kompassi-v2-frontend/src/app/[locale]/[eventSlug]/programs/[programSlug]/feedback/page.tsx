import {
  ViewContainer,
  ViewHeading,
  Markdown,
  SignInRequired,
  SubmitButton,
} from "@con2/components";
import Link from "next/link";
import { notFound } from "next/navigation";

import { createProgramFeedback } from "./actions";
import { graphql } from "@/__generated__";
import { Anonymity } from "@/__generated__/graphql";
import { getClient } from "@/apolloClient";
import { auth } from "@/auth";
import { AnonymityNotice } from "@/components/forms/AnonymityNotice";
import AutosaveSchemaForm from "@/components/forms/AutosaveSchemaForm";
import { feedbackDraftKey } from "@/components/forms/draftKeys";
import { validateFields } from "@/components/forms/models";
import getPageTitle from "@/helpers/getPageTitle";
import { getTranslations } from "@/translations";

const query = graphql(`
  query ProgramFeedbackQuery(
    $eventSlug: String!
    $programSlug: String!
    $locale: String
  ) {
    profile {
      ...FullOwnProfile
    }

    event(slug: $eventSlug) {
      name
      program {
        feedbackForm {
          loginRequired
          anonymity

          profileFieldSelector {
            ...FullProfileFieldSelector
          }

          form(lang: $locale) {
            description
            fields
          }
        }

        program(slug: $programSlug) {
          title
          isAcceptingFeedback
        }
      }
    }
  }
`);

interface Props {
  params: Promise<{
    locale: string;
    eventSlug: string;
    programSlug: string;
  }>;
}

export const revalidate = 0;

export async function generateMetadata(props: Props) {
  const params = await props.params;
  const { locale, eventSlug, programSlug } = params;
  const translations = getTranslations(locale);
  const { data } = await getClient().query({
    query,
    variables: { eventSlug, programSlug, locale },
  });
  const title = getPageTitle({
    translations,
    event: data.event,
    viewTitle: translations.Program.feedback.viewTitle,
    subject: data?.event?.program?.program?.title,
  });
  return { title };
}

export default async function ProgramFeedbackPage(props: Props) {
  const params = await props.params;
  const { locale, eventSlug, programSlug } = params;
  const translations = getTranslations(locale);
  const t = translations.Program.feedback;
  const { data } = await getClient().query({
    query,
    variables: { eventSlug, programSlug, locale },
  });
  const { event, profile } = data;
  if (!event?.program?.program) {
    notFound();
  }

  const { program, feedbackForm } = event.program;

  if (!program.isAcceptingFeedback || !feedbackForm?.form) {
    return (
      <ViewContainer>
        <ViewHeading>{t.notAcceptingFeedback}</ViewHeading>
      </ViewContainer>
    );
  }

  const { loginRequired, anonymity, profileFieldSelector } = feedbackForm;
  const { description, fields } = feedbackForm.form;

  if (loginRequired) {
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
  }

  validateFields(fields);

  return (
    <ViewContainer>
      <Link
        className="link-subtle"
        href={`/${eventSlug}/programs/${programSlug}`}
      >
        &lt; {t.actions.returnToProgram}
      </Link>

      <ViewHeading>
        {program.title}
        <ViewHeading.Sub>{t.viewTitle}</ViewHeading.Sub>
      </ViewHeading>

      <Markdown input={description} />

      <form
        action={createProgramFeedback.bind(
          null,
          locale,
          eventSlug,
          programSlug,
        )}
      >
        <AnonymityNotice
          anonymity={anonymity}
          profileFieldSelector={profileFieldSelector}
          profile={profile}
          messages={translations}
        />
        <p className="text-muted">
          <small>{t.hostVisibilityNotice}</small>
        </p>
        <AutosaveSchemaForm
          draftKey={
            anonymity === Anonymity.Hard
              ? null
              : feedbackDraftKey(eventSlug, programSlug, profile)
          }
          fields={fields}
          messages={translations.SchemaForm}
          locale={locale}
        />
        <SubmitButton>{t.actions.submit}</SubmitButton>
      </form>
    </ViewContainer>
  );
}
