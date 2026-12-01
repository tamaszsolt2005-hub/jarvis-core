"""Read-only evidence quality and confidence calibration.

Quality dimensions are transparent heuristics, not claims that a source is true.
Outcome calibration uses only human-recorded positive/negative CRM outcomes and
requires a minimum decision sample. This module never writes or retrains models.
"""
from __future__ import annotations

from collections import defaultdict
from datetime import datetime, timezone
from typing import Any
from urllib.parse import urlparse


def _text(value: Any, limit: int = 1200) -> str:
    return str(value or "").strip()[:limit]


def _domain(url: str) -> str:
    try:
        return (urlparse(url).hostname or "").casefold().removeprefix("www.")
    except ValueError:
        return ""


def _age_days(value: Any, now: datetime) -> float | None:
    raw = _text(value, 80)
    if not raw or raw.casefold() == "undated":
        return None
    try:
        parsed = datetime.fromisoformat(raw.replace("Z", "+00:00"))
        if parsed.tzinfo is None:
            return None
        age = (now - parsed.astimezone(timezone.utc)).total_seconds() / 86400
        return age if age >= 0 else None
    except (TypeError, ValueError, OverflowError):
        return None


def _freshness_score(age_days: float | None) -> int:
    if age_days is None:
        return 0
    if age_days <= 30:
        return 100
    if age_days <= 90:
        return 80
    if age_days <= 180:
        return 60
    if age_days <= 365:
        return 35
    return 15


def _confidence_bucket(value: Any) -> str:
    normalized = _text(value, 20).casefold()
    return normalized if normalized in {"high", "medium", "low"} else "unknown"


def build_evidence_quality_report(
    evidence_rows: list[dict[str, Any]],
    outcome_report: dict[str, Any] | None = None,
    *,
    min_decision_samples: int = 3,
    now: datetime | None = None,
) -> dict[str, Any]:
    """Score evidence metadata and summarize empirical confidence outcomes.

    Source-domain performance is withheld below the minimum positive/negative
    sample count. A source score is metadata completeness/freshness only; it is
    not a truthfulness or publisher reputation score.
    """
    if isinstance(min_decision_samples, bool) or not isinstance(min_decision_samples, int) or min_decision_samples < 2:
        raise ValueError("min_decision_samples must be an integer >= 2")
    reference = now or datetime.now(timezone.utc)
    if reference.tzinfo is None:
        raise ValueError("now must be timezone-aware")

    rows = [row for row in evidence_rows if isinstance(row, dict)]
    domains_by_lead: dict[str, set[str]] = defaultdict(set)
    per_domain: dict[str, list[dict[str, Any]]] = defaultdict(list)
    evidence_items = []
    for row in rows:
        url = _text(row.get("source_url"), 2048)
        domain = _domain(url)
        lead_id = _text(row.get("lead_id"), 80)
        observed = row.get("observed_at")
        captured = row.get("captured_at")
        age = _age_days(observed, reference)
        excerpt = _text(row.get("excerpt"))
        provenance_fields = sum(bool(_text(row.get(key), 200)) for key in (
            "source_kind", "entity_type", "entity_id", "snapshot_id", "observed_at", "captured_at"
        ))
        provenance_score = round(provenance_fields / 6 * 100)
        excerpt_score = 100 if len(excerpt) >= 160 else 70 if len(excerpt) >= 60 else 35 if excerpt else 0
        freshness = _freshness_score(age)
        # Equal-weight transparent metadata dimensions; deliberately not called truth confidence.
        metadata_score = round((freshness + provenance_score + excerpt_score) / 3)
        if domain and lead_id:
            domains_by_lead[lead_id].add(domain)
        if domain:
            per_domain[domain].append(row)
        evidence_items.append({
            "evidence_id": _text(row.get("evidence_id"), 64),
            "domain": domain or "unknown",
            "lead_id": lead_id,
            "evidence_type": _text(row.get("evidence_type"), 30) or "unknown",
            "age_days": round(age, 1) if age is not None else None,
            "freshness_score": freshness,
            "provenance_score": provenance_score,
            "excerpt_score": excerpt_score,
            "metadata_quality_score": metadata_score,
            "quality_label": "strong_metadata" if metadata_score >= 80 else "partial_metadata" if metadata_score >= 50 else "weak_or_undated",
        })

    lead_domains = [
        {"lead_id": lead_id, "independent_source_domains": len(domains)}
        for lead_id, domains in sorted(domains_by_lead.items())
    ]
    outcomes = {
        row.get("lead_id"): row
        for row in (outcome_report or {}).get("leads", [])
        if row.get("lead_id")
    }
    source_outcomes = []
    for domain, domain_rows in sorted(per_domain.items()):
        linked = {
            row.get("lead_id"): outcomes.get(row.get("lead_id"))
            for row in domain_rows if row.get("lead_id") in outcomes
        }
        labels = [item.get("learning_label") for item in linked.values() if item]
        positive = sum(label == "positive" for label in labels)
        negative = sum(label == "negative" for label in labels)
        decisions = positive + negative
        source_outcomes.append({
            "domain": domain,
            "evidence_count": len(domain_rows),
            "linked_lead_count": len(linked),
            "decision_sample_count": decisions,
            "positive_count": positive,
            "negative_count": negative,
            "positive_rate": round(positive / decisions, 4) if decisions else None,
            "eligible_for_outcome_analysis": decisions >= min_decision_samples,
            "minimum_decision_samples": min_decision_samples,
            "interpretation": (
                "observed_outcomes_not_source_truth"
                if decisions >= min_decision_samples else "insufficient_outcome_sample"
            ),
        })

    confidence_groups: dict[str, list[dict[str, Any]]] = defaultdict(list)
    for row in (outcome_report or {}).get("leads", []):
        if row.get("learning_label") in {"positive", "negative"} and not row.get("conflicting_signals"):
            confidence_groups[_confidence_bucket(row.get("research_confidence"))].append(row)
    calibration = []
    for bucket in ("high", "medium", "low", "unknown"):
        members = confidence_groups.get(bucket, [])
        positive = sum(row.get("learning_label") == "positive" for row in members)
        negative = sum(row.get("learning_label") == "negative" for row in members)
        decisions = positive + negative
        calibration.append({
            "confidence_bucket": bucket,
            "decision_sample_count": decisions,
            "positive_count": positive,
            "negative_count": negative,
            "observed_positive_rate": round(positive / decisions, 4) if decisions else None,
            "eligible_for_calibration": decisions >= min_decision_samples,
            "minimum_decision_samples": min_decision_samples,
        })

    scored = [row["metadata_quality_score"] for row in evidence_items]
    return {
        "evidence_count": len(evidence_items),
        "average_metadata_quality_score": round(sum(scored) / len(scored), 1) if scored else None,
        "undated_count": sum(row["age_days"] is None for row in evidence_items),
        "domain_count": len(per_domain),
        "lead_source_diversity": lead_domains,
        "evidence": evidence_items,
        "source_outcomes": source_outcomes,
        "confidence_calibration": calibration,
        "minimum_decision_samples": min_decision_samples,
        "read_only": True,
        "automatic_source_reputation_updates": False,
        "automatic_confidence_updates": False,
    }
