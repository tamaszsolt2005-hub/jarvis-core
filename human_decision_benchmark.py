"""Offline benchmark against human decisions and later business outcomes.

Only scores explicit prediction snapshots captured before the decision/outcome.
Never substitutes current mutable scores for missing historical snapshots.
"""
from __future__ import annotations

import math
from collections import defaultdict
from datetime import datetime
from typing import Any

POSITIVE = {"approved", "validated", "shortlisted", "positive"}
NEGATIVE = {"rejected", "negative"}


def _probability(value: Any) -> float | None:
    if isinstance(value, bool) or not isinstance(value, (int, float)) or not math.isfinite(value):
        return None
    if 0 <= value <= 1:
        return float(value)
    if 0 <= value <= 100:
        return float(value) / 100
    return None


def _instant(value: Any) -> datetime | None:
    try:
        parsed = datetime.fromisoformat(str(value).replace("Z", "+00:00"))
        return parsed if parsed.tzinfo is not None else None
    except (TypeError, ValueError):
        return None


def _metrics(rows: list[dict[str, Any]], threshold: float, minimum: int) -> dict[str, Any]:
    tp = fp = tn = fn = 0
    bins: dict[int, list[tuple[float, int]]] = defaultdict(list)
    brier = 0.0
    for row in rows:
        p = row["probability"]
        y = int(row["label"] == "positive")
        pred = p >= threshold
        if pred and y: tp += 1
        elif pred: fp += 1
        elif not y: tn += 1
        else: fn += 1
        brier += (p - y) ** 2
        bins[min(int(p * 10), 9)].append((p, y))
    n = len(rows)
    precision = tp / (tp + fp) if tp + fp else None
    recall = tp / (tp + fn) if tp + fn else None
    specificity = tn / (tn + fp) if tn + fp else None
    f1 = 2 * precision * recall / (precision + recall) if precision is not None and recall is not None and precision + recall else None
    calibration, ece = [], 0.0
    for i, members in sorted(bins.items()):
        mean_p = sum(x[0] for x in members) / len(members)
        observed = sum(x[1] for x in members) / len(members)
        ece += len(members) / n * abs(mean_p - observed)
        calibration.append({"bucket": f"{i / 10:.1f}-{(i + 1) / 10:.1f}", "count": len(members),
                            "mean_prediction": round(mean_p, 4), "observed_rate": round(observed, 4)})
    eligible = n >= minimum and tp + fn > 0 and tn + fp > 0
    return {
        "sample_count": n, "positive_count": tp + fn, "negative_count": tn + fp,
        "confusion_matrix": {"tp": tp, "fp": fp, "tn": tn, "fn": fn},
        "accuracy": round((tp + tn) / n, 4) if n else None,
        "precision": round(precision, 4) if precision is not None else None,
        "recall": round(recall, 4) if recall is not None else None,
        "specificity": round(specificity, 4) if specificity is not None else None,
        "f1": round(f1, 4) if f1 is not None else None,
        "brier_score": round(brier / n, 4) if n else None,
        "expected_calibration_error": round(ece, 4) if n else None,
        "calibration_bins": calibration, "eligible_for_interpretation": eligible,
        "minimum_sample_size": minimum,
        "limitations": [] if eligible else ["Kis minta vagy hiányzó pozitív/negatív osztály; csak leíró mutatók."]
    }


def build_human_decision_benchmark(
    review_events: list[dict[str, Any]],
    outcome_rows: list[dict[str, Any]] | None = None,
    *, min_sample_size: int = 10, threshold: float = 0.5,
) -> dict[str, Any]:
    """Evaluate only point-in-time prediction_snapshot records, never current scores."""
    if isinstance(min_sample_size, bool) or not isinstance(min_sample_size, int) or min_sample_size < 2:
        raise ValueError("min_sample_size must be an integer >= 2")
    if isinstance(threshold, bool) or not isinstance(threshold, (int, float)) or not math.isfinite(threshold) or not 0 < threshold < 1:
        raise ValueError("threshold must be between 0 and 1")

    decisions, outcomes = [], []
    excluded = {"missing_prediction_snapshot": 0, "invalid_prediction_score": 0,
                "prediction_not_predecision": 0, "nonterminal_decision": 0,
                "unknown_outcome": 0, "conflicting_outcome": 0,
                "no_response": 0, "duplicate_event": 0}
    seen = set()
    source_counts: dict[str, dict[str, int]] = defaultdict(lambda: {"events": 0, "scorable": 0})

    def add(source: str, item_id: str, label: str | None, observed_at: Any,
            snapshot: Any, target: list[dict[str, Any]]) -> None:
        source_counts[source]["events"] += 1
        if label is None:
            excluded["nonterminal_decision"] += 1
            return
        key = (source, item_id)
        if item_id and key in seen:
            excluded["duplicate_event"] += 1
            return
        if item_id:
            seen.add(key)
        if not isinstance(snapshot, dict):
            excluded["missing_prediction_snapshot"] += 1
            return
        if "probability" in snapshot:
            probability = _probability(snapshot.get("probability"))
            if probability is not None and probability > 1:
                probability = None
        else:
            raw_score = snapshot.get("score")
            probability = (
                float(raw_score) / 100
                if isinstance(raw_score, (int, float)) and not isinstance(raw_score, bool)
                and math.isfinite(raw_score) and 0 <= raw_score <= 100
                else None
            )
        if probability is None:
            excluded["invalid_prediction_score"] += 1
            return
        captured = _instant(snapshot.get("captured_at") or snapshot.get("created_at"))
        decided = _instant(observed_at)
        if captured is None or decided is None or captured > decided:
            excluded["prediction_not_predecision"] += 1
            return
        target.append({"probability": probability, "label": label, "item_id": item_id, "source": source})
        source_counts[source]["scorable"] += 1

    for event in review_events:
        if not isinstance(event, dict):
            continue
        decision = str(event.get("decision") or event.get("event_type") or "").casefold()
        label = "positive" if decision in POSITIVE else "negative" if decision in NEGATIVE else None
        source = str(event.get("source") or event.get("entity_type") or "review")
        add(source, str(event.get("entity_id") or event.get("id") or ""), label,
            event.get("reviewed_at") or event.get("created_at"), event.get("prediction_snapshot"), decisions)

    for row in outcome_rows or []:
        if not isinstance(row, dict):
            continue
        label = str(row.get("learning_label") or "").casefold()
        if label == "no_response":
            excluded["no_response"] += 1
            continue
        if label == "conflict" or row.get("conflicting_signals"):
            excluded["conflicting_outcome"] += 1
            continue
        if label not in {"positive", "negative"}:
            excluded["unknown_outcome"] += 1
            continue
        add("later_business_outcome", str(row.get("lead_id") or ""), label,
            row.get("outcome_at") or row.get("completed_at") or row.get("reviewed_at"),
            row.get("prediction_snapshot"), outcomes)

    return {
        "human_decision": _metrics(decisions, float(threshold), min_sample_size),
        "later_business_outcome": _metrics(outcomes, float(threshold), min_sample_size),
        "review_event_count": len(review_events), "scorable_review_count": len(decisions),
        "outcome_candidate_count": len(outcome_rows or []), "scorable_outcome_count": len(outcomes),
        "source_coverage": [{"source": k, **v} for k, v in sorted(source_counts.items())],
        "excluded": excluded, "minimum_sample_size": min_sample_size, "threshold": float(threshold),
        "read_only": True, "automatic_model_training": False,
        "automatic_score_updates": False, "production_data_mutated": False,
    }
