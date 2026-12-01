"""Offline benchmark for versioned, point-in-time human-review predictions.

Raw ranking scores are evaluated with ROC AUC, not misrepresented as calibrated
probabilities. Probability metrics are calculated only for an explicit
prediction_snapshot.probability field.
"""
from __future__ import annotations

import math
from collections import defaultdict
from datetime import datetime
from typing import Any

POSITIVE = {"approved", "validated", "shortlisted", "positive"}
NEGATIVE = {"rejected", "negative"}


def _instant(value: Any) -> datetime | None:
    try:
        parsed = datetime.fromisoformat(str(value).replace("Z", "+00:00"))
        return parsed if parsed.tzinfo is not None else None
    except (TypeError, ValueError):
        return None


def _normalised_score(snapshot: dict[str, Any]) -> float | None:
    raw = snapshot.get("score")
    if isinstance(raw, bool) or not isinstance(raw, (int, float)) or not math.isfinite(raw):
        return None
    scale = snapshot.get("score_scale")
    if scale == "0_to_1" and 0 <= raw <= 1:
        return float(raw)
    if scale == "0_to_100" and 0 <= raw <= 100:
        return float(raw) / 100
    return None


def _probability(snapshot: dict[str, Any]) -> float | None:
    # Only an explicitly calibrated probability is eligible for Brier/ECE.
    raw = snapshot.get("probability")
    if isinstance(raw, bool) or not isinstance(raw, (int, float)) or not math.isfinite(raw):
        return None
    return float(raw) if 0 <= raw <= 1 else None


def _metrics(rows: list[dict[str, Any]], threshold: float, minimum: int) -> dict[str, Any]:
    positives = [row["score"] for row in rows if row["label"] == "positive"]
    negatives = [row["score"] for row in rows if row["label"] == "negative"]
    pairs = [(p, n) for p in positives for n in negatives]
    auc = (
        sum(1.0 if p > n else 0.5 if p == n else 0.0 for p, n in pairs) / len(pairs)
        if pairs else None
    )
    ranked = sorted(rows, key=lambda row: (-row["score"], row["item_id"]))
    seen_positive = 0
    precision_sum = 0.0
    for index, row in enumerate(ranked, 1):
        if row["label"] == "positive":
            seen_positive += 1
            precision_sum += seen_positive / index
    average_precision = precision_sum / len(positives) if positives else None

    probability_rows = [row for row in rows if row["probability"] is not None]
    tp = fp = tn = fn = 0
    brier = 0.0
    bins: dict[int, list[tuple[float, int]]] = defaultdict(list)
    for row in probability_rows:
        p = row["probability"]
        y = int(row["label"] == "positive")
        predicted = p >= threshold
        if predicted and y: tp += 1
        elif predicted: fp += 1
        elif not y: tn += 1
        else: fn += 1
        brier += (p - y) ** 2
        bins[min(int(p * 10), 9)].append((p, y))
    p_count = len(probability_rows)
    precision = tp / (tp + fp) if tp + fp else None
    recall = tp / (tp + fn) if tp + fn else None
    specificity = tn / (tn + fp) if tn + fp else None
    f1 = 2 * precision * recall / (precision + recall) if precision is not None and recall is not None and precision + recall else None
    calibration, ece = [], 0.0
    for index, members in sorted(bins.items()):
        mean_p = sum(item[0] for item in members) / len(members)
        observed = sum(item[1] for item in members) / len(members)
        ece += len(members) / p_count * abs(mean_p - observed)
        calibration.append({
            "bucket": f"{index / 10:.1f}-{(index + 1) / 10:.1f}",
            "count": len(members), "mean_prediction": round(mean_p, 4),
            "observed_rate": round(observed, 4),
        })

    ranking_eligible = len(rows) >= minimum and bool(positives) and bool(negatives)
    calibration_eligible = p_count >= minimum and tp + fn > 0 and tn + fp > 0
    return {
        "sample_count": len(rows),
        "positive_count": len(positives),
        "negative_count": len(negatives),
        "roc_auc": round(auc, 4) if auc is not None else None,
        "average_precision": round(average_precision, 4) if average_precision is not None else None,
        "mean_positive_score": round(sum(positives) / len(positives), 4) if positives else None,
        "mean_negative_score": round(sum(negatives) / len(negatives), 4) if negatives else None,
        "ranking_eligible_for_interpretation": ranking_eligible,
        "probability_sample_count": p_count,
        "confusion_matrix": {"tp": tp, "fp": fp, "tn": tn, "fn": fn} if p_count else None,
        "accuracy": round((tp + tn) / p_count, 4) if p_count else None,
        "precision": round(precision, 4) if precision is not None else None,
        "recall": round(recall, 4) if recall is not None else None,
        "specificity": round(specificity, 4) if specificity is not None else None,
        "f1": round(f1, 4) if f1 is not None else None,
        "brier_score": round(brier / p_count, 4) if p_count else None,
        "expected_calibration_error": round(ece, 4) if p_count else None,
        "calibration_bins": calibration,
        "calibration_eligible_for_interpretation": calibration_eligible,
        "minimum_sample_size": minimum,
        "limitations": [] if ranking_eligible else [
            "Kevés minta vagy hiányzó pozitív/negatív osztály; a rangsorolási mutatók csak leíró jellegűek."
        ],
    }


def attach_lead_review_predictions_to_outcomes(
    outcome_rows: list[dict[str, Any]],
    review_events: list[dict[str, Any]],
) -> list[dict[str, Any]]:
    """Attach the latest lead review snapshot captured before each terminal CRM outcome."""
    candidates: dict[str, list[tuple[datetime, dict[str, Any]]]] = defaultdict(list)
    for event in review_events:
        if not isinstance(event, dict):
            continue
        if event.get("source") not in {"lead_review", "lead_review_events"}:
            continue
        if str(event.get("event_type") or "").casefold() not in {"approved", "rejected"}:
            continue
        lead_id = str(event.get("lead_id") or "")
        snapshot = event.get("prediction_snapshot")
        captured = _instant(snapshot.get("captured_at")) if isinstance(snapshot, dict) else None
        if lead_id and captured is not None:
            candidates[lead_id].append((captured, snapshot))

    enriched = []
    for original in outcome_rows:
        row = dict(original)
        if not isinstance(row.get("prediction_snapshot"), dict):
            outcome_at = _instant(row.get("outcome_at"))
            lead_id = str(row.get("lead_id") or "")
            eligible = [
                (captured, snapshot)
                for captured, snapshot in candidates.get(lead_id, [])
                if outcome_at is not None and captured <= outcome_at
            ]
            if eligible:
                row["prediction_snapshot"] = max(eligible, key=lambda item: item[0])[1]
        enriched.append(row)
    return enriched


def build_human_decision_benchmark(
    review_events: list[dict[str, Any]],
    outcome_rows: list[dict[str, Any]] | None = None,
    *, min_sample_size: int = 10, threshold: float = 0.5,
) -> dict[str, Any]:
    """Evaluate only explicit snapshots captured no later than their label."""
    if isinstance(min_sample_size, bool) or not isinstance(min_sample_size, int) or min_sample_size < 2:
        raise ValueError("min_sample_size must be an integer >= 2")
    if isinstance(threshold, bool) or not isinstance(threshold, (int, float)) or not math.isfinite(threshold) or not 0 < threshold < 1:
        raise ValueError("threshold must be between 0 and 1")

    decisions: list[dict[str, Any]] = []
    outcomes: list[dict[str, Any]] = []
    excluded = {"missing_prediction_snapshot": 0, "invalid_prediction_score": 0,
                "prediction_not_predecision": 0, "nonterminal_decision": 0,
                "unknown_outcome": 0, "conflicting_outcome": 0,
                "no_response": 0, "duplicate_event": 0}
    seen: set[tuple[str, str]] = set()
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
        score = _normalised_score(snapshot)
        if score is None:
            excluded["invalid_prediction_score"] += 1
            return
        captured = _instant(snapshot.get("captured_at"))
        decided = _instant(observed_at)
        if captured is None or decided is None or captured > decided:
            excluded["prediction_not_predecision"] += 1
            return
        target.append({
            "score": score, "probability": _probability(snapshot),
            "label": label, "item_id": item_id, "source": source,
            "score_family": str(snapshot.get("score_kind") or "unknown"),
        })
        source_counts[source]["scorable"] += 1

    decision_groups: dict[str, list[dict[str, Any]]] = defaultdict(list)
    for event in review_events:
        if not isinstance(event, dict):
            continue
        decision = str(event.get("decision") or event.get("event_type") or "").casefold()
        label = "positive" if decision in POSITIVE else "negative" if decision in NEGATIVE else None
        source = str(event.get("source") or event.get("entity_type") or "review")
        add(source, str(event.get("entity_id") or event.get("id") or ""), label,
            event.get("reviewed_at") or event.get("created_at"),
            event.get("prediction_snapshot"), decisions)
    for row in decisions:
        decision_groups[f"{row['source']}:{row['score_family']}"].append(row)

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
            row.get("outcome_at"), row.get("prediction_snapshot"), outcomes)

    by_source = {
        source: _metrics(rows, float(threshold), min_sample_size)
        for source, rows in sorted(decision_groups.items())
    }
    return {
        "human_decision_by_source": by_source,
        "human_decision": {
            "sample_count": len(decisions),
            "source_count": len(by_source),
            "metrics_pooled": False,
            "reason": "Eltérő pontozási rendszerekből származó review score-okat nem vonunk össze; forrásonkénti metrikák használhatók.",
        },
        "later_business_outcome": _metrics(outcomes, float(threshold), min_sample_size),
        "review_event_count": len(review_events),
        "scorable_review_count": len(decisions),
        "outcome_candidate_count": len(outcome_rows or []),
        "scorable_outcome_count": len(outcomes),
        "source_coverage": [{"source": key, **value} for key, value in sorted(source_counts.items())],
        "excluded": excluded,
        "minimum_sample_size": min_sample_size,
        "threshold": float(threshold),
        "read_only": True,
        "automatic_model_training": False,
        "automatic_score_updates": False,
        "production_data_mutated": False,
    }
