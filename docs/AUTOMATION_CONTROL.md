# JARVIS automation controls

The scheduled automation switches are stored in Supabase, not in GitHub Actions
repository variables or secrets. The database is the source of truth.

## Controlled automations

| Key | Workflow | Purpose |
| --- | --- | --- |
| `company_research_schedule` | `company-research-refresh.yml` | Refresh company dossiers and process bounded research jobs |
| `email_inbox_monitor` | `email-automation.yml` | Read inbound replies and unsubscribe requests only |
| `daily_briefing` | `daily-briefing.yml` | Generate a read-only executive briefing |
| `proactive_monitor` | `proactive-monitor.yml` | Generate a proactive report and refresh one dedicated technical snapshot row; no lead/task/CRM changes or outbound messages |
| `global_lead_research` | `global-lead-research.yml` | Research public company information |

All five rows are created with `enabled = false`. Missing rows, malformed
responses, and database connection failures never authorize work. GitHub
Actions reads the allow-listed switch with `SUPABASE_SERVICE_ROLE_KEY` only.
A public/anon `SUPABASE_KEY` is not accepted as a fallback; a missing service
credential stops the gate before any automation work. The credential is never
exposed to the Streamlit app.

## Changing a switch

The System Control page uses a verified Supabase Auth session and the
`research.manage` permission. A single database RPC validates the allow-listed
keys and boolean values, applies the requested changes atomically, and records
the actor, timestamp, new state, and mandatory 5–500 character reason in an
append-only event table. The base tables are not directly writable by
`anon` or `authenticated`; authenticated changes are available only through
the guarded RPC.

The GitHub Actions job checks the database switch before running the scheduled
task. Each Python entry point checks the same switch again immediately before
its work, so manually invoking a script does not bypass the control. The daily
briefing and proactive monitor are independent scheduled jobs; the briefing
does not invoke the monitor, preventing duplicate monitor execution when both
switches are enabled. A database
read failure stops the job; a disabled switch is a clean skip.

Changing a switch does not immediately dispatch a workflow. It affects the
next scheduled run and any manual workflow dispatch. Enabling a switch may
therefore cause the next scheduled run to perform its documented work.

## Independent safety gates

- The company-research worker pause/resume control and server-side daily
  research budget remain independent gates.
- The proactive monitor refreshes only its dedicated technical snapshot in
  `jarvis_proactive_state`; it does not change leads, tasks, CRM records, or
  contact permissions.
- Inbound email monitoring does not enable replies or outbound delivery.
- Outbound email remains hard-disabled in code and is not represented by an
  enableable switch.
- The legacy GitHub Actions environment variables/secrets are not the source
  of truth for these five scheduled automations.

## Rollout

The migration must be reviewed and applied before deploying the matching app
and workflow code. This change only adds the migration to the repository; it
does not apply it to the production database, change GitHub secrets/variables,
run scheduled workflows, start workers, or deploy the dashboard.
