# JARVIS – Confidence & Decision Learning Loop

**Status:** implementation on `feature/confidence-learning-loop-2026-12-02`  
**Scope:** combine evidence-based confidence calibration and human decision/outcome memory in company-specific SaaS recommendations.

## What already existed

- `crm_outcome_learning.py` classifies human-recorded CRM/task outcomes as positive, negative, engagement, no-response, unknown or conflict. Conflicts are excluded from learning; no-response is neutral.
- `human_decision_benchmark.py` evaluates point-in-time review snapshots. Raw ranking scores are not represented as calibrated probabilities; probability metrics require an explicit probability field.
- `evidence_quality_calibration.py` reports evidence metadata quality and confidence-bucket outcomes with minimum-sample gates.
- `company_saas_recommendation.py` already retrieved anonymized similar-company precedents and exact-company pricing validation, but historical recommendation records were assigned `observed_outcome="unknown"` in the dashboard integration.
- `jarvis_memory.py` remains the explicit user-directed operating-preference/decision memory; it is not repurposed as evidence about a target company.

## What this implementation adds

1. Prior recommendation records are linked to their source lead IDs internally.
2. The dashboard reads only the relevant prior leads, their task outcomes and CRM lifecycle events, then runs the existing deterministic CRM outcome classifier.
3. Only non-conflicting, human-recorded positive/negative terminal outcomes are attached to anonymized precedents. Engagement/no-response remains neutral; missing or conflicting data remains unknown.
4. Similarity retrieval used as recommendation precedent continues to exclude rejected and privacy-excluded cases. A separate learning-only retrieval can include rejected reviews, so the system can learn from negative decisions without presenting rejected cases as endorsed precedents.
5. The recommendation prompt receives a bounded historical context:
   - similar-company positive/negative outcome counts, with observed rates hidden below the minimum sample;
   - accepted/rejected review counts kept distinct from actual CRM outcomes;
   - verified pricing signal counts kept distinct from target-company willingness-to-pay;
   - only confidence buckets that passed the calibration sample gate.
6. The model is explicitly instructed to treat this as directional context, not causal proof, a purchase probability, or permission to change scores.

## Safety and interpretation

- Minimum cohort size defaults to 3 for directional summaries.
- Conflicting CRM/task signals are never treated as training labels.
- No-response is never treated as a negative outcome.
- Public vendor prices and other companies' paid pilots never transfer willingness-to-pay to the target company.
- No model training, automatic confidence/lead-score changes, recommendation auto-approval, outreach, worker, scheduler or database write is added by this feedback path.
- The existing append-only recommendation write still occurs only as part of the user-triggered recommendation flow; this change adds read-only historical context to that flow.
- The integration is best-effort on older schemas: if prior CRM history cannot be read, the recommendation continues without learned context.

## Tests

`tests/test_company_saas_recommendation.py` covers:
- outcome attribution and conflict/unknown exclusion;
- minimum-sample gating;
- separate review-decision, terminal-outcome and pricing-signal counts;
- confidence calibration filtering;
- rejected-case isolation between precedent retrieval and learning-only retrieval;
- prompt inclusion and guardrail language.

## Release boundary

This is repository code only. It does not apply Supabase migrations, change production data, deploy the app, enable workers/schedulers, or send email. Production calibration quality still depends on sufficient real CRM outcomes and review snapshots.
