# JARVIS Business Validation Engine

## Scope

The Business Validation Engine turns the existing Opportunity Engine's market patterns,
company pain hypotheses, first-party customer interviews, commercial/WTP signals and
pilot records into one deterministic validation plan.

It extends, rather than replaces:
- `opportunity_customer_validation.py` (interview, WTP and pilot input validation);
- `opportunity_evaluator.py` (source-backed opportunity score proposal);
- `opportunity_evidence_audit.py` (provenance and missing-evidence audit);
- the CRM lifecycle and decision-learning reports.

## What is implemented in this branch

- `business_validation_engine.py`: read-only validation planner with configurable
  interview and distinct-company minimums, contradiction detection, WTP tier progression,
  pilot readiness checks and explicit blockers/next actions.
- `tests/test_business_validation_engine.py`: focused unit tests for missing evidence,
  sample thresholds, WTP progression, mismatched opportunity/pattern and invalid records.
- `20261206100000_opportunity_business_validation.sql`: persistent validation cycles,
  anonymized customer interview notes, commercial signals and pilot records.
- `20261206110000_align_business_validation_workspace_access.sql`: aligns storage
  column/table names with the existing Opportunity Center validation read view and
  permits authenticated shared-workspace INSERT operations.
- `20261206120000_validation_cycle_market_pattern_link.sql`: direct market-pattern link.

The storage model is one shared workspace: authenticated sessions can read and insert;
the evidence tables are append-only. No user/tenant ownership or assignment is introduced.

## Decision rules

- Desk research and AI evaluation are hypotheses, not customer validation.
- Customer interview counts only when the record passes the existing validation contract.
- Contradictory customer evidence is surfaced as a blocker, not silently discarded.
- WTP is reported by the existing W0-W5 evidence ladder; positive price reaction,
  budget/procurement, written intent and verified payment remain distinct.
- A pilot is ready only when the existing pilot gate's dates, KPIs, scope, stop conditions
  and both approvals pass.
- A plan is not a market-size or revenue forecast.
- No automatic opportunity score changes, approval, outreach, email sending or provider calls.

## Current integration boundary / activation checklist

The Opportunity Center already contains an **Ügyfélvalidáció** read-only tab. It reads
these four tables and intentionally does not write temporary/session-only evidence.
The migrations above align its expected schema. The deterministic planner is a separate
pure module and is ready to be called by that view or a future authenticated workflow.

Before enabling data entry in a live workspace:
1. Apply the three migrations in order in the isolated local Supabase environment.
2. Verify table columns, RLS, authenticated SELECT/INSERT and service_role access.
3. Add/verify authenticated UI forms for creating cycles, interviews, WTP signals and
   pilot proposals; the current Opportunity Center tab is still read-only.
4. Wire bounded reads from the four tables into `build_business_validation_plan` and
   render its blockers/next steps.
5. Run the new focused tests and relevant existing Opportunity/CRM tests locally.
6. Only after local verification, separately approve any hosted/production migration.

No migration has been applied to a hosted or production database. No external provider,
real customer contact, email send, CI workflow, PR merge or deployment was performed.
The new focused tests have not yet been executed in this development environment.
