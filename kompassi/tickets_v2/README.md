# Tickets V2

This is the V2 ticket shop, optimized for performance and reliability to withstand the Hunger Games.

For more information, please refer to [Tickets V2 in Con2 Outline](https://outline.con2.fi/s/da0b8d5a-d812-47c9-9752-87184b81fd30).

## Paytrail secret

The Paytrail credentials belong to the organization (`PaymentsOrganizationMeta`), not the event, so the secret applies to all events of the organization, and to V1 payments and membership fees too.

- **Who can change it:** anyone with the organization-wide `tickets_v2` grant that event admin groups create (a tickets admin of any current event of the organization), on the event's ticket settings page (`tickets-preferences`) in the V2 frontend, through the `updatePaytrailSecret` mutation. Other organizations' admins and anonymous users are refused.
- **Write-only:** the secret is never returned by GraphQL (`paytrailSettings` only says whether one is set), never put in the event log (`tickets_v2.paytrail_secret.updated` records who changed it, from which event) and never logged.
- **Check before saving:** the mutation signs `GET /merchants/payment-providers` with the current merchant ID and the new secret (`check_paytrail_credentials`). Nothing is saved if Paytrail refuses it or cannot be reached. The check is skipped when `DEBUG` is on.
- **Propagation:** the ticket purchase server caches events for 5 minutes, so new payments use the new secret within 5 minutes.
- **Merchant ID:** not editable here; it stays in the Django admin (superusers only), as does creating the `PaymentsOrganizationMeta` row.
