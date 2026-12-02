# JARVIS production update — 2026-12-02

## Delivery model

- GitHub application source of truth: `main`.
- No new GitHub branch or Supabase development branch was created for this work.
- Production Supabase project: `kiutreccucbegskxowek`.
- No application hosting deployment was performed.
- No worker, scheduler, inbox monitor, briefing, outbound email, or research automation was started.

## GitHub main

The shared JARVIS visual system was moved directly to `main` from the previously prepared UI implementation:

- Centralized `jarvis_visual_system.py` initialization in `dashboard.py`.
- Removed the former embedded global theme styles from the main dashboard.
- Unified the company research, lead review, customer, email, analytics, home, and system-control surfaces.
- Added visual-system regression tests and refreshed the UI source bundle.
- Fixed the Opportunity Center validation tab placement: `validation_tab` is now rendered only after the tab is created inside `render_opportunity_center_page`.

Static repository checks on the resulting main content:
- 59 referenced `jarvis-*` CSS classes scanned; no missing class definitions.
- Exactly one central `inject_jarvis_visual_system()` call in `dashboard.py`.
- No remaining inline `<style>` blocks in `dashboard.py`.
- CSS brace counts balanced.

These are static checks only. A GitHub Actions run and a browser/Streamlit visual acceptance check were not available/confirmed at the time this note was written.

## Production Supabase migrations

Before this update, production had 39 applied migration records and the repository had 48 migration files. Seven additive/functional migrations were then applied successfully and verified in the production schema:

1. `20261201000524_fix_worker_control_auth_and_market_pattern_index`
2. `20261201010000_capture_human_decision_prediction_snapshots`
3. `20261201020000_company_saas_recommendations`
4. `20261201021000_company_saas_recommendation_reviews`
5. `20261201022000_link_email_drafts_to_saas_recommendations`
6. `20261201100000_jarvis_database_automation_controls`
7. `20261202113000_versioned_jarvis_memory`

The migration ledger initially recorded tool-generated timestamps. After confirming all seven schema changes, the seven ledger version/name pairs were reconciled transactionally to the matching repository migration versions. The resulting production ledger contains 46 applied entries.

### Two release-gated migrations intentionally remain unapplied

- `20261125170000_enforce_atomic_task_write_privileges`: removes direct DML rights on `tasks`. Its migration comment requires the RPC-enabled application version to be deployed and smoke-tested first.
- `20261126130000_enforce_atomic_company_lead_writes`: removes direct lead identity/consent writes and performs a locked duplicate preflight. Its migration comment requires every running application instance to use `upsert_company_lead` first.

The source code path is present in `main`, but no production app deployment or authenticated admin/operator smoke test has been established. Production Auth currently has zero users. Applying these two privilege lockdowns now could break a still-running older application instance; defer them until the live application rollout and RPC smoke checks are proven.

## Automation safety

The five database-backed automation switches were verified after migration and remain disabled:

- `company_research_schedule`: `false`
- `email_inbox_monitor`: `false`
- `daily_briefing`: `false`
- `proactive_monitor`: `false`
- `global_lead_research`: `false`

No automation was enabled. No email was sent. No worker or scheduler was started.

## Next release gates

1. Run the full GitHub Actions suite against the current `main` commit.
2. Start the updated Streamlit application from the current `main` checkout and visually verify the dashboard, Opportunity Center, lead review, and mobile layouts.
3. With a valid admin/operator test identity in an approved live application environment, smoke-test task RPCs and the company lead upsert path.
4. Only then apply the two remaining privilege-lockdown migrations and verify direct table DML is denied while the RPC paths continue to work.


## Verification run

The full `JARVIS CI` workflow is triggered from the current `main` branch after this update. It includes Python compilation, the full pytest/AppTest/browser suite, responsive screenshot artifacts, isolated PostgreSQL integration, and backup/restore integration.
