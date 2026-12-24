"use server";

import { revalidatePath } from "next/cache";
import { redirect } from "next/navigation";

import { uploadFiles } from "../../../[surveySlug]/actions";
import { graphql } from "@/__generated__";
import { getClient } from "@/apolloClient";

const createProgramFeedbackMutation = graphql(`
  mutation CreateFeedback($input: CreateProgramFeedbackInput!) {
    createProgramFeedback(input: $input) {
      success
    }
  }
`);

const feedbackFormSlugQuery = graphql(`
  query ProgramFeedbackFormSlug($eventSlug: String!) {
    event(slug: $eventSlug) {
      program {
        feedbackForm {
          slug
        }
      }
    }
  }
`);

export async function createProgramFeedback(
  locale: string,
  eventSlug: string,
  programSlug: string,
  formData: FormData,
) {
  const client = getClient();

  // Uploaded files are stored under the slug of the survey they belong to.
  const { data } = await client.query({
    query: feedbackFormSlugQuery,
    variables: { eventSlug },
  });
  const surveySlug = data?.event?.program?.feedbackForm?.slug;
  if (!surveySlug) {
    throw new Error("The event has no program feedback form");
  }

  await client.mutate({
    mutation: createProgramFeedbackMutation,
    variables: {
      input: {
        locale,
        eventSlug,
        programSlug,
        formData: await uploadFiles(eventSlug, surveySlug, formData),
      },
    },
  });
  revalidatePath(`/${eventSlug}/programs/${programSlug}/feedback/responses`);
  redirect(`/${eventSlug}/programs/${programSlug}/feedback/thanks`);
}
