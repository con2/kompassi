import {
  ViewContainer,
  ViewHeading,
  SignInRequired,
  FormattedDateTime,
} from "@con2/components";
import Link from "next/link";
import { notFound } from "next/navigation";
import Card from "react-bootstrap/Card";
import CardBody from "react-bootstrap/CardBody";
import CardTitle from "react-bootstrap/CardTitle";

import { graphql } from "@/__generated__";
import { getClient } from "@/apolloClient";
import { auth } from "@/auth";
import { validateFields } from "@/components/forms/models";
import { SchemaForm } from "@/components/forms/SchemaForm";
import getPageTitle from "@/helpers/getPageTitle";
import { getTranslations } from "@/translations";

const accessQuery = graphql(`
  query ProgramFeedbackResponsesAccess(
    $eventSlug: String!
    $programSlug: String!
  ) {
    event(slug: $eventSlug) {
      name
      timezone
      program {
        program(slug: $programSlug) {
          title
          canReadFeedback
        }
      }
    }
  }
`);

// Separate from the access query because the backend refuses `feedback`
// outright for those who may not read it.
const feedbackQuery = graphql(`
  query ProgramFeedbackResponses($eventSlug: String!, $programSlug: String!) {
    event(slug: $eventSlug) {
      program {
        program(slug: $programSlug) {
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

  const session = await auth();
  if (!session) {
    return translations.SignInRequired.metadata;
  }

  const { data } = await getClient().query({
    query: accessQuery,
    variables: { eventSlug, programSlug },
  });
  const title = getPageTitle({
    translations,
    event: data.event,
    viewTitle: translations.Program.feedback.responses.title,
    subject: data?.event?.program?.program?.title,
  });
  return { title };
}

export default async function ProgramFeedbackResponsesPage(props: Props) {
  const params = await props.params;
  const { locale, eventSlug, programSlug } = params;
  const translations = getTranslations(locale);
  const t = translations.Program.feedback;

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

  const variables = { eventSlug, programSlug };
  const { data } = await getClient().query({ query: accessQuery, variables });
  const event = data.event;
  const program = event?.program?.program;
  if (!event || !program) {
    notFound();
  }

  const heading = (
    <>
      <Link
        className="link-subtle"
        href={`/${eventSlug}/programs/${programSlug}`}
      >
        &lt; {t.actions.returnToProgram}
      </Link>

      <ViewHeading>
        {program.title}
        <ViewHeading.Sub>{t.responses.title}</ViewHeading.Sub>
      </ViewHeading>
    </>
  );

  if (!program.canReadFeedback) {
    return (
      <ViewContainer>
        {heading}
        <h5>{t.responses.notVisible.title}</h5>
        <p>{t.responses.notVisible.message}</p>
      </ViewContainer>
    );
  }

  const { data: feedbackData } = await getClient().query({
    query: feedbackQuery,
    variables,
  });
  const feedback = feedbackData.event?.program?.program?.feedback ?? [];

  return (
    <ViewContainer>
      {heading}

      {feedback.length === 0 && <p>{t.responses.empty}</p>}

      {feedback.map((item, index) => {
        validateFields(item.fields);

        return (
          <Card key={index} className="mb-3">
            <CardBody>
              <CardTitle as="h6" className="text-muted">
                <FormattedDateTime
                  value={item.createdAt}
                  locale={locale}
                  timezone={event.timezone}
                />
              </CardTitle>
              <SchemaForm
                fields={item.fields}
                values={item.values as Record<string, unknown>}
                messages={translations.SchemaForm}
                locale={locale}
                readOnly
              />
            </CardBody>
          </Card>
        );
      })}

      {feedback.length > 0 && (
        <p className="text-muted">{t.responses.tableFooter(feedback.length)}</p>
      )}
    </ViewContainer>
  );
}
