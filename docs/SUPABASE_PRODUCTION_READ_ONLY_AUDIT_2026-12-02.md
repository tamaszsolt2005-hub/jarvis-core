# JARVIS Supabase Production Read-only Audit

**Audit date:** 2026-12-02  
**Target:** Supabase project `Jarvis` (production)  
**Method:** Supabase management/read-only SQL/catalog queries and GitHub migration inventory  
**Safety:** No production DDL/DML, migration, user creation, privilege change, worker start, email, or deployment was performed.

## Executive summary

**Production is reachable, but the complete JARVIS business flow is not demonstrated in production.** The schema has a substantial deployed base, but the current GitHub `main` branch contains **48 migration files**, while the production migration ledger contains **39 applied migrations**. Nine migrations remain unapplied.

The most important operational blocker is Auth: production currently has **0 Auth users, 0 identities, and 0 sessions**. Consequently, admin/operator login and role-based workflows cannot be live-tested. Current business data also shows 11 leads but no research snapshots/jobs, pain hypotheses, market patterns, SaaS opportunities, assessments, tasks, or email drafts. The observed data path therefore currently stops at lead records.

## 1. Migration ledger comparison

| Item | Result |
|---|---:|
| Migration files on GitHub `main` | 48 |
| Applied production ledger entries | 39 |
| Unapplied files | 9 |
| Ledger entries without a matching GitHub file | 0 |
| Latest applied production migration | `20261128130000_crm_inbound_reply_events` |

### Unapplied migrations

1. `20261125170000_enforce_atomic_task_write_privileges.sql`
2. `20261126130000_enforce_atomic_company_lead_writes.sql`
3. `20261201000524_fix_worker_control_auth_and_market_pattern_index.sql`
4. `20261201010000_capture_human_decision_prediction_snapshots.sql`
5. `20261201020000_company_saas_recommendations.sql`
6. `20261201021000_company_saas_recommendation_reviews.sql`
7. `20261201022000_link_email_drafts_to_saas_recommendations.sql`
8. `20261201100000_jarvis_database_automation_controls.sql`
9. `20261202113000_versioned_jarvis_memory.sql`

Important consequences verified against production:
- `company_saas_recommendations` and `company_saas_recommendation_reviews` do not exist.
- `jarvis_automation_controls` and `jarvis_automation_control_events` do not exist.
- `public.jarvis_memory.supersedes_id` does not exist.
- The forward repair migration's `opportunity_assessments_market_pattern_idx` is missing; Supabase Performance Advisor reports the corresponding FK as unindexed.
- The task privilege-lockdown migration is not applied.
- The lead/company identity write-lockdown migration is not applied.

Do not apply these migrations as a batch without reviewing deployment compatibility and preflight conditions. In particular, the company/lead lockdown migration explicitly requires all application instances to use the new RPC before direct table writes are revoked.

## 2. Live schema inventory

| Object | Live result |
|---|---:|
| Public tables | 41 |
| Public columns | 364 |
| Foreign-key constraints in public | 35 |
| Public indexes | 112 |
| Invalid public indexes | 0 |
| Public tables with RLS enabled | 41 / 41 |
| Public tables with FORCE RLS | 0 |
| Public RLS policies | 64 |
| Public tables covered by policies | 39 |
| Public functions | 49 |

Two public tables have RLS enabled but no policies:
- `public.lead_company_aliases`
- `public.lead_contact_candidates`

The live privilege check showed no table-level SELECT/INSERT/UPDATE/DELETE grants for `anon`, `authenticated`, or `service_role` on these two tables. They therefore appear intentionally backend-only/fail-closed rather than accidentally exposed. Two private tables also have RLS enabled without policies; Supabase Security Advisor reports these as informational findings.

All 41 public tables have RLS enabled. FORCE RLS is not enabled on them; this is recorded as a property of the current schema, not automatically classified as a defect.

## 3. Critical table privileges

| Table | authenticated | service_role | Finding |
|---|---|---|---|
| `tasks` | SELECT only | SELECT + INSERT + UPDATE + DELETE | Service-role direct writes remain available; pending migration `20261125170000` intends to revoke them. |
| `leads` | SELECT + INSERT + UPDATE + DELETE | SELECT + INSERT + UPDATE + DELETE | Direct writes remain available to both roles; pending migration `20261126130000` intends to route company identity/consent writes through the controlled RPC. |
| `lead_company_aliases` | no table privileges | no table privileges | Backend-only; no direct API table access. |
| `lead_contact_candidates` | no table privileges | no table privileges | Backend-only; no direct API table access. |

The pending lead lockdown migration contains a duplicate-data preflight and table lock. It must not be bypassed or applied without the compatible application rollout and preflight review.

## 4. RPC and security findings

- 49 public functions exist.
- Supabase Security Advisor reports **15 SECURITY DEFINER functions executable by `authenticated`**. This is a warning requiring review, not proof that all 15 are exploitable: several functions include application-role checks in their bodies.
- The reviewed SECURITY DEFINER functions are not executable by `anon`.
- Role-aware RLS policies consistently use `app_metadata.role` values such as `admin`, `operator`, and `reader`; this is preferable to using user-editable user metadata for authorization.
- The live definitions of `company_research_worker_control_state()` and `company_research_worker_set_paused(boolean,text)` check the app-metadata role, but do not explicitly reject a missing `auth.uid()`. The unapplied migration `20261201000524` adds explicit authenticated-user checks and tightens the worker-control functions. Treat this as a high-priority pre-release security repair.
- Security Advisor also reports four RLS-enabled/no-policy tables (two public backend-only tables and two private tables). The public pair has no direct table grants to API roles, which is fail-closed.
- Performance Advisor reports one unindexed FK: `opportunity_assessments.market_pattern_id`.
- Performance Advisor reports six RLS init-plan warnings and 52 unused-index notices. Unused-index notices should not trigger automatic deletion, especially on a low-traffic or newly provisioned database.

## 5. Auth and admin/operator verification

| Check | Live result |
|---|---:|
| `auth.users` | 0 |
| `auth.identities` | 0 |
| `auth.sessions` | 0 |
| Identity providers represented by identities | none |

The database contains role-based policies and RPC checks, but there are no Auth users or sessions to exercise them. Therefore:
- Admin/operator sign-in is **not live-verified**.
- Assignment of `app_metadata.role` to an actual user is **not live-verified**.
- Admin/operator access to dashboards, review actions, CRM assignment, and worker controls is **not live-verified**.

No user was created and no credentials were requested or used.

## 6. Production data evidence and process breakpoints

Read-only row counts:

| Business object | Rows |
|---|---:|
| `leads` | 11 |
| `company_research_snapshots` | 0 |
| `company_research_jobs` | 0 |
| `business_pain_hypotheses` | 0 |
| `market_problem_patterns` | 0 |
| `saas_opportunities` | 0 |
| `opportunity_assessments` | 0 |
| `lead_review_states` | 0 |
| `tasks` | 0 |
| `lead_email_drafts` | 0 |
| `email_drafts` | 0 |

This proves that 11 lead records exist, but it does not prove how they were discovered or ingested. There is no production row evidence for the subsequent research, dossier/snapshot, pain, market-pattern, SaaS-opportunity, assessment, CRM-task, or email-draft stages.

Additional runtime observations:
- Supabase Edge Functions inventory is empty.
- The `cron` schema is absent and `pg_cron` is not installed.
- The database-backed automation-control tables are absent because their migration is unapplied.

These observations do not rule out an external worker or GitHub Actions scheduler, but no such runtime was proven by this database audit.

## 7. Priority findings

### P0 — before declaring production ready
1. Establish and verify the intended Auth admin/operator identity lifecycle. There are currently no users, identities, or sessions.
2. Keep the end-to-end production workflow classified as unproven: downstream business tables are empty.
3. Do not enable production automations or outreach as part of this audit.

### P1 — before enabling users or workers
1. Review and apply the worker-control auth repair only after validating the compatible code and rollout sequence.
2. Review all 15 authenticated-executable SECURITY DEFINER RPCs against their internal authorization checks and least-privilege intent.
3. Plan the task and lead write-lockdown migrations with application compatibility checks and their explicit preflight requirements.
4. Add the missing `opportunity_assessments.market_pattern_id` index through its reviewed forward migration.
5. Apply SaaS recommendation, review, linking, automation-control, and memory-versioning migrations only after staging validation.

### P2 — performance follow-up
1. Review six RLS init-plan warnings.
2. Reassess the 52 unused-index notices after representative production workload exists; do not remove indexes solely from this snapshot.

## 8. Next safe execution sequence

1. Complete a code-to-live-schema review for all nine pending migrations and identify application compatibility requirements.
2. Prepare an isolated staging database with the intended migration set.
3. Provision a staging-only admin/operator test identity and exercise Auth, RLS, RPCs, and role boundaries.
4. Run an isolated end-to-end workflow: company discovery/lead → research snapshot/evidence → pain hypothesis → market pattern → SaaS opportunity → company-specific recommendation → human review.
5. Verify the external worker/scheduler runtime separately; do not infer it from the existence of Python scripts or database tables.
6. Only after staging evidence and separate approval, plan production migrations, user provisioning, workers, automations, email, and deployment.

**Audit boundary:** This document records observations only. No production schema, data, Auth account, permission, migration ledger, worker, scheduler, email, or deployment state was changed.
