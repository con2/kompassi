"use server";

import { revalidatePath } from "next/cache";
import { redirect } from "next/navigation";
import { graphql } from "@/__generated__";
import { getClient, graphqlErrorCode } from "@/apolloClient";

const mutation = graphql(`
  mutation UpdateTicketsPreferences($input: UpdateTicketsPreferencesInput!) {
    updateTicketsPreferences(input: $input) {
      preferences {
        contactEmail
        termsAndConditionsUrlEn
        termsAndConditionsUrlFi
        termsAndConditionsUrlSv
        cancellationPeriodDays
        unpaidOrderCancellationDelayMinutes
      }
    }
  }
`);

export async function updateTicketsPreferences(
  locale: string,
  eventSlug: string,
  formData: FormData,
) {
  const cancellationPeriodDays =
    parseInt("" + formData.get("cancellationPeriodDays"), 10) || 0;
  const unpaidOrderCancellationDelayMinutes =
    parseInt("" + formData.get("unpaidOrderCancellationDelayMinutes"), 10) || 0;

  await getClient().mutate({
    mutation,
    variables: {
      input: {
        eventSlug,
        contactEmail: "" + (formData.get("contactEmail") ?? ""),
        termsAndConditionsUrlEn:
          "" + (formData.get("termsAndConditionsUrlEn") ?? ""),
        termsAndConditionsUrlFi:
          "" + (formData.get("termsAndConditionsUrlFi") ?? ""),
        termsAndConditionsUrlSv:
          "" + (formData.get("termsAndConditionsUrlSv") ?? ""),
        cancellationPeriodDays,
        unpaidOrderCancellationDelayMinutes,
      },
    },
  });

  revalidatePath(`/${locale}/${eventSlug}/tickets-preferences`);
}

// NOTE: The secret is write-only. It is never selected back, put in the URL,
// or kept in the Apollo cache (hence `no-cache`).
const updatePaytrailSecretMutation = graphql(`
  mutation UpdatePaytrailSecret($input: UpdatePaytrailSecretInput!) {
    updatePaytrailSecret(input: $input) {
      paytrailSettings {
        isSecretSet
      }
    }
  }
`);

/// Refusals of UpdatePaytrailSecret (see kompassi/tickets_v2/graphql/errors.py),
/// mapped to the `?error=` key whose message Tickets.admin.messages carries.
const paytrailSecretErrorByCode: Record<string, string> = {
  PAYTRAIL_SECRET_REFUSED: "paytrailSecretRefused",
  PAYTRAIL_UNREACHABLE: "paytrailUnreachable",
  PAYMENTS_NOT_CONFIGURED: "paymentsNotConfigured",
  INVALID_PAYTRAIL_SECRET_INPUT: "invalidPaytrailSecretInput",
  PAYTRAIL_TEST_MERCHANT: "paytrailTestMerchant",
  PAYTRAIL_MERCHANT_CHANGED: "paytrailMerchantChanged",
};

/// forbidden(), notFound() and redirect() inside getClient() throw Next.js
/// interrupts that must not be swallowed by the catch below.
function isNextInterrupt(error: unknown) {
  const digest = (error as { digest?: unknown } | null)?.digest;
  return typeof digest === "string" && digest.startsWith("NEXT_");
}

export async function updatePaytrailSecret(
  locale: string,
  eventSlug: string,
  formData: FormData,
) {
  const secret = "" + (formData.get("secret") ?? "");
  let errorKey: string | undefined;

  try {
    await getClient().mutate({
      mutation: updatePaytrailSecretMutation,
      variables: { input: { eventSlug, secret } },
      fetchPolicy: "no-cache",
    });
  } catch (error) {
    if (isNextInterrupt(error)) {
      throw error;
    }
    const code = graphqlErrorCode(error);
    errorKey =
      (code && paytrailSecretErrorByCode[code]) || "paytrailSecretUnknownError";
  }

  // redirect() throws, so it must stay outside the try block.
  revalidatePath(`/${locale}/${eventSlug}/tickets-preferences`);
  redirect(
    `/${eventSlug}/tickets-preferences?${
      errorKey ? `error=${errorKey}` : "success=paytrailSecretUpdated"
    }`,
  );
}
