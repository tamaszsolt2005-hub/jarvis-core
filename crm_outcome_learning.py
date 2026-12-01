"""Read-only CRM outcome learning from human-verified lead and task history.

This module produces an explainable offline feedback report. It never writes to
Supabase, changes lead scores, or triggers outreach. No-response is kept neutral,
and contradictory CRM/task signals are excluded from cohort learning.
"""
from __future__ import annotations

import re
from collections import defaultdict
from typing import Any

from intelligent_lead_scoring import score_researched_lead


_STAGE_POSITIVE = {"qualified", "proposal", "pilot", "customer"}
_STAGE_NEGATIVE = {"lost"}
_STAGE_ENGAGEMENT = {"responded"}
_STAGE_MARKER = re.compile(r"\[JARVIS_STAGE:([a-z_]+)\]")
_OUTCOME = re.compile(
    r"(?:^|\s)Eredmény:\s*(pozitív|negatív|nincs\s+válasz)\s*:",
    re.IGNORECASE,
)
_INDUSTRY = re.compile(r"iparág:\s*([^.;]+)", re.IGNORECASE)
_OUTCOME_MAP = {
    "pozitív": "positive",
    "negatív": "negative",
    "nincs válasz": "no_response",
}


def _text(value: Any, limit: int = 500) -> str:
    return re.sub(r"\s+", " ", str(value or "")).strip()[:limit]


def _timestamp(row: dict[str, Any]) -> str:
    return _text(row.get("completed_at") or row.get("created_at") or "", 80)


def _latest(rows: list[dict[str, Any]]) -> dict[str, Any] | None:
    return max(rows, key=lambda row: (_timestamp(row), _text(row.get("id"), 80)), default=None)


def _latest_crm_stage(
    lead_id: str,
    lifecycle_states: list[dict[str, Any]],
    lifecycle_events: list[dict[str, Any]],
) -> str | None:
    state = next((row for row in lifecycle_states if _text(row.get("lead_id"), 80) == lead_id), None)
    if state and _text(state.get("stage"), 40):
        return _text(state.get("stage"), 40).casefold()
    changes = [
        row for row in lifecycle_events
        if _text(row.get("lead_id"), 80) == lead_id
        and _text(row.get("event_type"), 40) == "stage_changed"
        and _text(row.get("to_stage"), 40)
    ]
    latest = _latest(changes)
    return _text(latest.get("to_stage"), 40).casefold() if latest else None


def _latest_task_signals(lead_id: str, tasks: list[dict[str, Any]]) -> tuple[str | None, str | None]:
    linked = [row for row in tasks if _text(row.get("lead_id"), 80) == lead_id]
    staged = []
    measurements = []
    for task in linked:
        notes = str(task.get("notes") or "")
        marker = _STAGE_MARKER.search(notes)
        if marker:
            # Outcome review tasks describe the result, not the upstream
            # recommendation whose value we want to measure.
            if (
                not marker.group(1).startswith("outcome_")
                and _text(task.get("status"), 30).casefold() == "done"
            ):
                staged.append((task, marker.group(1)))
            if marker.group(1) == "outcome_measurement" and _text(task.get("status"), 30).casefold() == "done":
                outcome = _OUTCOME.search(notes)
                if outcome:
                    category = re.sub(r"\s+", " ", outcome.group(1).casefold())
                    measurements.append((task, _OUTCOME_MAP[category]))
    latest_stage = _latest([item[0] for item in staged])
    recommendation_stage = None
    if latest_stage:
        recommendation_stage = next(stage for task, stage in staged if task is latest_stage)
    latest_measurement = _latest([item[0] for item in measurements])
    task_outcome = None
    if latest_measurement:
        task_outcome = next(category for task, category in measurements if task is latest_measurement)
    return recommendation_stage, task_outcome


def _classify(stage: str | None, task_outcome: str | None) -> tuple[str, bool]:
    crm_signal = None
    if stage in _STAGE_POSITIVE:
        crm_signal = "positive"
    elif stage in _STAGE_NEGATIVE:
        crm_signal = "negative"
    elif stage in _STAGE_ENGAGEMENT:
        crm_signal = "engagement"

    if crm_signal in {"positive", "negative"} and task_outcome in {"positive", "negative"} and crm_signal != task_outcome:
        return "conflict", True
    if crm_signal == "positive":
        return "positive", False
    if crm_signal == "negative":
        return "negative", False
    # A later explicit outcome-measurement can refine an earlier
    # "responded" stage (response is engagement, not the final result).
    if task_outcome:
        return task_outcome, False
    if crm_signal == "engagement":
        return "engagement", False
    return "unknown", False


def _outcome_timestamp(
    lead_id: str,
    tasks: list[dict[str, Any]],
    lifecycle_states: list[dict[str, Any]],
    lifecycle_events: list[dict[str, Any]],
) -> str | None:
    """Return the latest explicit terminal-outcome timestamp, never a response timestamp."""
    candidates: list[str] = []
    state = next((row for row in lifecycle_states if _text(row.get("lead_id"), 80) == lead_id), None)
    if state and _text(state.get("stage"), 40).casefold() in _STAGE_POSITIVE | _STAGE_NEGATIVE:
        stamp = _text(state.get("updated_at"), 80)
        if stamp:
            candidates.append(stamp)
    for event in lifecycle_events:
        if (
            _text(event.get("lead_id"), 80) == lead_id
            and _text(event.get("event_type"), 40) == "stage_changed"
            and _text(event.get("to_stage"), 40).casefold() in _STAGE_POSITIVE | _STAGE_NEGATIVE
        ):
            stamp = _text(event.get("created_at"), 80)
            if stamp:
                candidates.append(stamp)
    for task in tasks:
        if (
            _text(task.get("lead_id"), 80) != lead_id
            or _text(task.get("status"), 30).casefold() != "done"
        ):
            continue
        marker = _STAGE_MARKER.search(str(task.get("notes") or ""))
        if not marker or marker.group(1) != "outcome_measurement":
            continue
        outcome = _OUTCOME.search(str(task.get("notes") or ""))
        if outcome:
            stamp = _text(task.get("completed_at") or task.get("created_at"), 80)
            if stamp:
                candidates.append(stamp)
    return max(candidates) if candidates else None


def _segment_value(row: dict[str, Any], dimension: str) -> str:
    if dimension == "industry":
        return row["industry"]
    if dimension == "research_confidence":
        return row["research_confidence"] or "unknown"
    return row["recommendation_stage"] or "unknown"


def _build_segments(rows: list[dict[str, Any]], dimension: str, min_cohort_size: int) -> list[dict[str, Any]]:
    groups: dict[str, list[dict[str, Any]]] = defaultdict(list)
    for row in rows:
        value = _segment_value(row, dimension)
        if value and value != "unknown" and row["learning_label"] != "conflict":
            groups[value].append(row)

    segments = []
    for value, members in sorted(groups.items()):
        positive = sum(row["learning_label"] == "positive" for row in members)
        negative = sum(row["learning_label"] == "negative" for row in members)
        engagement = sum(row["learning_label"] == "engagement" for row in members)
        no_response = sum(row["learning_label"] == "no_response" for row in members)
        decision_count = positive + negative
        segments.append({
            "dimension": dimension,
            "value": value,
            "sample_count": len(members),
            "decision_sample_count": decision_count,
            "positive_count": positive,
            "negative_count": negative,
            "engagement_count": engagement,
            "no_response_count": no_response,
            "positive_rate": round(positive / decision_count, 4) if decision_count else None,
            "eligible_for_learning": decision_count >= min_cohort_size,
            "minimum_decision_samples": min_cohort_size,
        })
    return segments


def build_crm_outcome_learning_report(
    leads: list[dict[str, Any]],
    tasks: list[dict[str, Any]],
    lifecycle_states: list[dict[str, Any]],
    lifecycle_events: list[dict[str, Any]],
    *,
    min_cohort_size: int = 3,
) -> dict[str, Any]:
    """Build a deterministic, read-only feedback report from existing records.

    Positive means qualified/proposal/pilot/customer or an explicit positive
    completed outcome-measurement task. Negative means lost or an explicit
    negative completed outcome-measurement task. Responded and no-response are
    separate neutral signals. Contradictions are reported but never trained on.
    """
    if isinstance(min_cohort_size, bool) or not isinstance(min_cohort_size, int) or min_cohort_size < 2:
        raise ValueError("min_cohort_size must be an integer >= 2")

    results = []
    counts = {
        "positive": 0, "negative": 0, "engagement": 0,
        "no_response": 0, "unknown": 0, "conflict": 0,
    }
    for lead in leads:
        lead_id = _text(lead.get("id"), 80)
        if not lead_id:
            continue
        stage = _latest_crm_stage(lead_id, lifecycle_states, lifecycle_events)
        recommendation_stage, task_outcome = _latest_task_signals(lead_id, tasks)
        label, conflict = _classify(stage, task_outcome)
        research = _text(lead.get("research_intelligence") or lead.get("notes"), 3500)
        research_score = score_researched_lead({"research_intelligence": research})
        industry_match = _INDUSTRY.search(research)
        industry = _text(industry_match.group(1), 120) if industry_match else "unknown"
        counts[label] += 1
        results.append({
            "lead_id": lead_id,
            "company_name": _text(lead.get("company_name"), 180) or "Ismeretlen cég",
            "crm_stage": stage or "unknown",
            "recommendation_stage": recommendation_stage,
            "task_outcome": task_outcome,
            "learning_label": label,
            "conflicting_signals": conflict,
            "outcome_at": _outcome_timestamp(lead_id, tasks, lifecycle_states, lifecycle_events),
            "industry": industry,
            "research_priority_score": research_score.get("priority_score") if research_score.get("scored") else None,
            "research_confidence": research_score.get("research_confidence") if research_score.get("scored") else None,
            "research_evidence_count": research_score.get("evidence_count", 0) if research_score.get("scored") else 0,
            "eligible_for_cohort_learning": label in {"positive", "negative"} and not conflict,
        })

    results.sort(key=lambda row: (row["learning_label"], row["company_name"].casefold(), row["lead_id"]))
    cohort_rows = [row for row in results if row["learning_label"] != "conflict"]
    segments = []
    for dimension in ("industry", "research_confidence", "recommendation_stage"):
        segments.extend(_build_segments(cohort_rows, dimension, min_cohort_size))

    return {
        "total_leads": len(results),
        "classified_leads": sum(counts[key] for key in ("positive", "negative", "engagement", "no_response")),
        "counts": counts,
        "minimum_decision_samples": min_cohort_size,
        "segments": segments,
        "leads": results,
        "read_only": True,
        "automatic_score_updates": False,
        "outreach_triggered": False,
    }
