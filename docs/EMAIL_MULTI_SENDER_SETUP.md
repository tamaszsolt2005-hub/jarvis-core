# Multi-sender email configuration

The multi-sender registry supports three initial sender accounts and any number of
additional accounts. Each sender has its own daily limit and daily usage record.
The selector chooses the eligible sender with the lowest combination of sent and
currently reserved messages; a reservation is made atomically in PostgreSQL so
parallel approvals cannot overshoot the configured limit.

## Sender account setup

Open **E-mail központ → Feladói fiókok** and add one account per sending address:

- Normalize the sender address to lowercase.
- Choose `smtp` or `resend`.
- Set a distinct secret prefix, for example `EMAIL_ACCOUNT_ONE`.
- Set the daily limit for that sender.
- For SMTP, set the SMTP host and port.

The account registry stores only the secret prefix, never a password or API key.
Configure the corresponding values in the server's private Streamlit secrets or
environment configuration (never commit these values):

For an SMTP account with prefix `EMAIL_ACCOUNT_ONE`:

```toml
EMAIL_ACCOUNT_ONE_PASSWORD = "provider-app-password"
```

For a Resend account with the same prefix:

```toml
EMAIL_ACCOUNT_ONE_API_KEY = "re_..."
```

Repeat with a unique prefix for each sender. Do not reuse the same provider
credential unless the provider explicitly supports sending as each configured
address. The provider must authorize the configured sender/domain.

Optional:

```toml
EMAIL_STATS_TIMEZONE = "Europe/Budapest"
```

The default statistics timezone is `Europe/Budapest`. The daily counter resets
at midnight in this timezone.

## Quota accounting

- The sender with the fewest sent + in-flight reservations is selected first.
- A sender at its daily limit is skipped.
- If all enabled senders have reached their limits, the send is blocked.
- A confirmed delivery increments that sender's daily sent count.
- A known pre-delivery failure releases the reservation.
- An ambiguous provider outcome is counted conservatively as sent to avoid
  exceeding a quota or retrying a message that may already have been delivered.
- The email event ledger retains the sender, recipient, operation ID and final
  delivery outcome; the aggregate daily total is the sum of per-sender counts.

## Safety status

The repository's global `EMAIL_DELIVERY_ENABLED` code-level kill switch remains
`False`. This change does not enable live sending or run a provider smoke test.
The new sender-management UI and routing code are groundwork only until a
separate security review and explicit approval to enable a real provider.

## Approval workflow scope

Both approval paths are wired to the rotating sender selector:
- Chat-initiated email approval uses the existing chat delivery flow.
- Lead-linked Email Center approval invokes a service-role-only final eligibility
  gate, then the same rotating sender selector.

The final gate rechecks that the lead and draft are approved, the recipient
matches a current non-expired authorized contact permission, the recipient is
not globally suppressed, and the draft has a secure HTTPS source. A failed
check blocks delivery. The sender reservation then enforces the per-account
daily limit and records the outcome. The provider kill switch remains hard
disabled, so neither path can currently send live email. Do not enable it
without a separate review and explicit approval.

## Test evidence

The isolated local database and targeted Python test results are recorded in
[`EMAIL_MULTI_SENDER_TEST_EVIDENCE_2026-12-05.md`](EMAIL_MULTI_SENDER_TEST_EVIDENCE_2026-12-05.md).
