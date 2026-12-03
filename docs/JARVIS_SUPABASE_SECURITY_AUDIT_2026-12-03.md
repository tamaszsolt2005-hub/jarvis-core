# JARVIS – Supabase production security audit – 2026-12-03

## Scope and environment

- Supabase production project: `kiutreccucbegskxowek` (EU West).
- Repository: `tamaszsolt2005-hub/jarvis-core`, branch: `main`.
- This audit used read-only catalog/privilege queries except for the already completed RLS policy migration recorded below.
- No Auth users, test leads, tasks, or other synthetic business records were created. No production Auth smoke test, worker, scheduler, automation, outbound email, or hosting deployment was run.

## Applied RLS performance correction

The production migration ledger contains:

- `20261203135147_optimize_recent_rls_initplans`
- `20261203135517_route_rls_auth_checks_through_private_helpers`

The second migration routes the eight affected shared-workspace policies through `private.current_user_jwt()` and `private.current_user_id()`, wrapped in scalar subqueries. The original role sets (admin/operator/reader) and the opportunity-assessment `approved_by = auth.uid()` ownership check were preserved.

Post-migration verification:
- All eight policy definitions were read back from `pg_policies`.
- Supabase Advisor no longer reports `auth_rls_initplan` warnings (previously 8).
- No live user/JWT end-to-end behavior was exercised; the verification was catalog-level.

## Privilege lockdown migrations – current production state

The production migration ledger confirms both lockdown migrations are **applied**, despite older dated notes in this repository that described them as pending:

- `20261202181005_enforce_atomic_task_write_privileges`
- `20261202181010_enforce_atomic_company_lead_writes`

The older source filenames used different timestamps. The migration files have now been renamed on `main` to match the exact production ledger versions. The SQL content was retained; no migration was re-applied as part of this filename reconciliation.

Catalog privilege verification:
- `public.tasks`: anon/authenticated/service_role have no direct INSERT or UPDATE column grants; service_role has no direct table INSERT/UPDATE/DELETE.
- `public.leads`: anon/authenticated/service_role have no direct table INSERT; no table-level UPDATE is granted. Protected identity/consent columns (including company_name, website, email, consent_basis, approved_to_contact, consent_confirmed_at) are not directly updateable by authenticated or service_role.
- `public.leads`: non-identity operational columns, including `research_evidence`, retain column-level UPDATE for authenticated and service_role as designed by the migration. This is not a blanket table UPDATE grant.
- The intended company creation route is `public.upsert_company_lead`, executable only by service_role; anon and authenticated cannot execute it.
- Application code search found the wrapper in `lead_identity.py`, used by `lead_gen.py` and `global_lead_research.py`.

**Important release caveat:** the SQL and application call sites are present, but this audit did not establish which application build is currently running in production and did not execute a real authorized RPC smoke test. Keep that runtime compatibility gate open. Do not reverse the lockdown or bypass it with direct table writes.

## SECURITY DEFINER RPC review

A catalog review covered the public SECURITY DEFINER functions and the private task-approval principal helper.

- No anon EXECUTE grants were found on the reviewed public SECURITY DEFINER functions.
- Every public SECURITY DEFINER function executable by authenticated had an identity/role check using `auth.uid()`, `auth.jwt()`, the private auth helpers, or `private.assert_task_approval_principal`.
- A follow-up catalog query found no authenticated-executable public SECURITY DEFINER function lacking those guard markers.
- Service-only internal RPCs (including intelligence graph synchronization and company-lead upsert) are not executable by authenticated or anon.
- Reviewed SECURITY DEFINER functions use an explicitly pinned `search_path` (empty or `pg_catalog`); the task-approval principal helper uses `pg_catalog`.
- `private.assert_task_approval_principal` binds authenticated callers to `auth.uid()` and the supplied `auth:<uuid>` principal, requires admin/operator for writer operations, and validates the server-side principal format for service_role callers. Direct authenticated/anon EXECUTE on the helper is revoked.

Supabase Advisor still reports 19 `authenticated_security_definer_function_executable` warnings. These are policy/heuristic warnings, not by themselves proof of a vulnerability. Do not blanket-revoke them: several are intended authenticated RPCs and the app calls them. The guards and call sites still need runtime verification with a dedicated test identity before this area can be considered fully closed.

## Remaining Advisor findings

- 6 `rls_enabled_no_policy` informational findings: the listed private/backend tables have no policies and are protected by schema/table grants; no anon/authenticated direct access was found in the prior privilege audit. Keep this intentional unless a future client-facing use case requires a policy.
- 54 `unused_index` informational findings. No indexes were removed: usage counters alone do not prove an index is unnecessary, especially on infrequent operational paths.
- The 8 RLS initplan warnings are resolved.

## Migration source-of-truth reconciliation

The production migration ledger and `supabase/migrations` on `main` were compared by exact version and name after the filename corrections.

- Production applied migrations: 50.
- Repository migration files: 50.
- Missing repository files for applied migrations: 0.
- Repository migration files not present in the production ledger: 0.

Three filename timestamps were reconciled to the production ledger versions:
- `20261125170000_enforce_atomic_task_write_privileges.sql` → `20261202181005_enforce_atomic_task_write_privileges.sql`
- `20261126130000_enforce_atomic_company_lead_writes.sql` → `20261202181010_enforce_atomic_company_lead_writes.sql`
- `20261203150000_route_rls_auth_checks_through_private_helpers.sql` → `20261203135517_route_rls_auth_checks_through_private_helpers.sql`

This avoids local migration files appearing pending when the corresponding production migrations have already been applied.

## CI state at audit time

The latest workflow run observed for the migration-file reconciliation commit `ee88782fc645b3695544af98070c1132677abdfa` had just been queued:
- JARVIS CI: run 47121266141, pending.
- CodeQL: run 47121266196, pending.
- Dependency audit: run 47121266169, pending.

Those workflow results must be checked against their exact head SHA before accepting the changes. A successful dependency audit on its own does not substitute for the full CI suite or CodeQL.

## Open release gates

1. Confirm CI, CodeQL, and dependency audit for the latest `main` head.
2. Confirm the production application version and run authorized RPC smoke tests only in a dedicated non-production test project with explicit approval.
3. Validate real Auth-issued JWT, PostgREST, RLS, task approval/idempotency, and company lead upsert flows without creating production test data.
4. Keep automation switches disabled and do not send outbound email until separately authorized.


## CI follow-up – verified main HEAD (2026-12-03)

The earlier queued-run note above is historical. The current main HEAD at verification was `f965491e3eea97d513e83fb692e5e9eaacb3dd3e`.

- JARVIS CI run [47131203632](https://github.com/tamaszsolt2005-hub/jarvis-core/actions/runs/47131203632): **SUCCESS**.
- Python/AppTest/browser tests: **1614 passed, 3 skipped**; coverage **82.17%**, meeting the 82.00% threshold.
- Company research PostgreSQL integration: **SUCCESS**.
- Backup/restore integration: **SUCCESS**.
- CodeQL run [47131203759](https://github.com/tamaszsolt2005-hub/jarvis-core/actions/runs/47131203759): **SUCCESS**.
- Dependency audit run [47131204186](https://github.com/tamaszsolt2005-hub/jarvis-core/actions/runs/47131204186): **SUCCESS**.

These are CI and isolated database results. They do not close the live Auth/JWT/PostgREST, real provider reliability, production application compatibility, or business end-to-end gates. The dedicated MVP release checklist is in [JARVIS_MVP_READINESS_2026-12-03.md](JARVIS_MVP_READINESS_2026-12-03.md).
