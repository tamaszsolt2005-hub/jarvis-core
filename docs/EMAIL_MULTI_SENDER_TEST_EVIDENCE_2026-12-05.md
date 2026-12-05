# Multi-sender email – isolated test evidence

**Date:** 2026-12-05  
**Branch:** `feat/multi-sender-email-accounts`  
**Tested commit:** `717d6b932aa567b27b5e568bca4bd0b07096e434`  
**Environment:** User-operated local Supabase Docker stack; PostgreSQL 17. No hosted or production Supabase project was used.

## Scope

This record covers the initial multi-sender email implementation: sender registry, per-sender daily accounting, atomic reservations, delivery outcome accounting, and the final eligibility gate for lead-linked email delivery.

## Database migrations

The following migrations were applied successfully to the isolated local database:

- `20261205100000_multi_sender_email_accounts_and_daily_limits.sql`
- `20261205110000_lead_email_final_delivery_eligibility_gate.sql`
- `20261205120000_fix_email_sender_reservation_conflict_target.sql`

The third migration was added after the first reservation test exposed an ambiguous PL/pgSQL identifier in the `ON CONFLICT` target. The function was replaced using the named primary-key constraint. A catalog check confirmed the deployed local function definition contains `ON CONFLICT ON CONSTRAINT email_sender_daily_stats_pkey`.

## Authorization and schema checks

Local catalog checks confirmed:

- Row-level security is enabled on all three new sender tables: `email_sender_accounts`, `email_sender_daily_stats`, and `email_sender_delivery_events`.
- The three RPCs `reserve_email_sender`, `complete_email_sender_reservation`, and `get_approved_lead_email_for_delivery` are not executable by `anon` or `authenticated`; execution is granted to `service_role`.
- The delivery-event operation ID has a unique constraint, and the event status constraint includes `reserved`, `sent`, `failed`, and `unknown`.

## SQL behavior tests

All SQL behavior tests ran inside explicit transactions and ended with `ROLLBACK`; synthetic sender accounts and events were not retained.

1. **Three-sender rotation and quota exhaustion – passed.** With three synthetic accounts each limited to one message, three reservations selected three different senders. A `sent` result and an `unknown` result both consumed quota. A fourth reservation was rejected with the daily-limit exhaustion condition.
2. **Known failure and idempotency – passed.** Completing a reservation as `failed` returned both `sent_count` and `reserved_count` to zero. Reusing the same operation ID was rejected by the unique constraint.

The initial run exposed the ambiguous conflict target described above; the forward migration fixed it, and both SQL behavior tests passed after the fix.

## Python tests

Executed from the isolated worktree at the tested commit:

```text
python -m pytest -q \
  tests/test_email_sender_accounts.py \
  tests/test_email_sender_account_credentials.py \
  tests/test_email_sender_migration_contract.py \
  tests/test_approved_lead_email_delivery.py

9 passed in 1.60s
```

This covers the sender routing/accounting unit tests, per-account credential lookup, migration contract checks, and approved lead email delivery gate tests.

## Safety boundaries and limitations

- The global `EMAIL_DELIVERY_ENABLED` code-level kill switch remains disabled.
- No SMTP or Resend provider was contacted; no real email was sent.
- No hosted or production database was accessed or changed.
- No GitHub Actions workflow was dispatched as part of this test.
- These results establish local migration and targeted behavior-test success, not production readiness, provider deliverability, spam avoidance, or an uptime guarantee.
- The daily limits distribute volume across configured senders; they do not guarantee inbox placement or prevent provider spam classification.
- A separate review and explicit approval are required before enabling live outbound email.

## Result

**Targeted isolated multi-sender database and Python tests passed after the forward-migration fix.** The feature remains on its development branch and has not been released or merged.
