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


## Verification status — 2026-12-02 (rechecked)

The production migration ledger was queried directly after the earlier update:

- All seven repository migration versions listed above are present under their exact version/name pairs.
- The two release-gated privilege migrations below are absent from the production ledger.
- The ledger contains 46 applied migrations in total.
- No migration was re-applied during this verification.

The GitHub Actions run list was queried for the then-current `main` commit `5f22d90e3e4620928b797f0adc94a0b0938c2911` with the `push` event. It returned no workflow run. Therefore the full CI suite has **not** been confirmed as run against that commit. The previous wording that the workflow had been triggered is withdrawn; a push-triggered run was not visible in GitHub Actions.

A current-main Streamlit browser preview was also not available for inspection in this session. The static CSS checks above do not substitute for Python compilation, automated tests, or visual acceptance.

### Current status and safe next actions

| Area | Status |
|---|---|
| GitHub source on `main` | Updated; latest recorded commit: `5f22d90e3e4620928b797f0adc94a0b0938c2911` |
| Static visual-system checks | Passed |
| Full CI against that commit | Not run / not confirmed |
| Streamlit visual acceptance on current `main` | Pending |
| Seven additive production migrations | Verified present |
| Two privilege-lockdown migrations | Intentionally pending |
| Automation switches | Disabled; no workers or schedulers started |
| Hosting deployment | Not performed |

Recommended sequence:

1. Open the existing GitHub Codespace for `tamaszsolt2005-hub/jarvis-core` on the `main` branch and synchronize it to the latest `origin/main`. Do not create a branch.
2. Run the repository's full CI workflow from that exact checkout. Record the commit SHA and the complete test result, including PostgreSQL and backup/restore integration.
3. Start Streamlit in that same checkout and inspect the Dashboard, Opportunity Center, lead review, and responsive/mobile layouts. Share the preview URL and the commit SHA used for the preview so visual acceptance can be completed.
4. Verify the task-write RPCs and `upsert_company_lead` against the actual deployed application version, with an authorized test identity.
5. Only after steps 2–4 pass, apply the two pending privilege migrations and verify that direct table writes are denied while the RPC flows still work.

Until those prerequisites are met, keep the two privilege migrations unapplied. This avoids locking out an older running application. No deployment, automation start, or additional production schema change is authorized by this verification note.


## 2026-12-03 – dokumentációs/CI állapotkiegészítés

Ez a production update a 2026-12-02-i állapotfelvétel történeti dokumentuma. A 2026-12-03-i kód- és coverage-változásokat, a 82,00%-os coverage kaput és az aktuális GitHub Actions eredményeket a [JARVIS 2026-12-03-i fejlesztési napló](JARVIS_CURRENT_PROGRESS_2026-12-03.md) tartalmazza. A coverage-tesztek hozzáadása nem jelentett production adatbázis-változtatást, deployt, worker/scheduler indítást vagy e-mailküldést.
