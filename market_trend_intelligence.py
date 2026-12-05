"""Time-windowed market signal analysis from source-backed company pain records.

This is an observation layer, not a claim about the whole market: it measures
newly captured company signals in comparable windows and never validates a
pattern or changes opportunity scores.
"""
from __future__ import annotations

from collections import defaultdict
from datetime import datetime, timedelta, timezone
from typing import Any

from intelligence_engine import EvidenceRecord


def _parse_timestamp(value: Any) -> datetime | None:
    if not isinstance(value, str) or not value.strip():
        return None
    try:
        parsed = datetime.fromisoformat(value.strip().replace("Z", "+00:00"))
    except ValueError:
        return None
    if parsed.tzinfo is None:
        parsed = parsed.replace(tzinfo=timezone.utc)
    return parsed.astimezone(timezone.utc)


def _has_source_evidence(row: dict[str, Any]) -> bool:
    evidence = row.get("evidence")
    if not isinstance(evidence, list):
        return False
    for item in evidence:
        if not isinstance(item, dict):
            continue
        try:
            EvidenceRecord.from_dict(item, default_source_kind="company_pain_hypothesis")
        except (TypeError, ValueError):
            continue
        else:
            return True
    return False


def build_market_trend_report(
    pain_hypotheses: list[dict[str, Any]],
    *,
    now: datetime | None = None,
    window_days: int = 30,
    min_signals: int = 3,
    min_companies: int = 2,
) -> dict[str, Any]:
    """Compare source-backed pain captures in adjacent equal-length windows."""
    if isinstance(window_days, bool) or not isinstance(window_days, int) or not 7 <= window_days <= 365:
        raise ValueError("window_days must be between 7 and 365")
    if isinstance(min_signals, bool) or not isinstance(min_signals, int) or min_signals < 1:
        raise ValueError("min_signals must be a positive integer")
    if isinstance(min_companies, bool) or not isinstance(min_companies, int) or min_companies < 1:
        raise ValueError("min_companies must be a positive integer")
    reference = now or datetime.now(timezone.utc)
    if reference.tzinfo is None:
        reference = reference.replace(tzinfo=timezone.utc)
    reference = reference.astimezone(timezone.utc)
    current_start = reference - timedelta(days=window_days)
    previous_start = current_start - timedelta(days=window_days)

    groups: dict[str, dict[str, list[dict[str, Any]]]] = defaultdict(
        lambda: {"current": [], "previous": []}
    )
    seen_ids: set[str] = set()
    eligible_count = 0
    undated_count = 0
    for row in pain_hypotheses:
        if not isinstance(row, dict):
            continue
        pain_id = str(row.get("id") or "")
        company_id = str(row.get("lead_id") or "")
        category = str(row.get("category") or "other").strip().casefold() or "other"
        if not pain_id or not company_id or pain_id in seen_ids:
            continue
        if row.get("status") == "rejected" or not _has_source_evidence(row):
            continue
        seen_ids.add(pain_id)
        eligible_count += 1
        captured_at = _parse_timestamp(row.get("created_at"))
        if captured_at is None:
            undated_count += 1
            continue
        bucket = "current" if current_start <= captured_at <= reference else (
            "previous" if previous_start <= captured_at < current_start else None
        )
        if bucket:
            groups[category][bucket].append({
                "pain_id": pain_id,
                "company_id": company_id,
                "captured_at": captured_at,
            })

    trends = []
    for category, buckets in groups.items():
        current_rows = buckets["current"]
        previous_rows = buckets["previous"]
        current_companies = {row["company_id"] for row in current_rows}
        previous_companies = {row["company_id"] for row in previous_rows}
        current_count = len(current_rows)
        previous_count = len(previous_rows)
        eligible = current_count >= min_signals and len(current_companies) >= min_companies
        if not eligible:
            direction = "insufficient_data"
        elif previous_count == 0:
            direction = "new_signal"
        elif current_count - previous_count >= 2 and current_count >= previous_count * 1.5:
            direction = "rising"
        elif previous_count - current_count >= 2 and previous_count >= current_count * 1.5:
            direction = "declining"
        else:
            direction = "stable"
        change_pct = (
            round((current_count - previous_count) / previous_count * 100, 1)
            if previous_count else None
        )
        trends.append({
            "category": category,
            "direction": direction,
            "current_signal_count": current_count,
            "previous_signal_count": previous_count,
            "current_company_count": len(current_companies),
            "previous_company_count": len(previous_companies),
            "change_percent": change_pct,
            "eligible_for_interpretation": eligible,
            "minimum_signals": min_signals,
            "minimum_companies": min_companies,
        })

    order = {"rising": 0, "new_signal": 1, "stable": 2, "declining": 3, "insufficient_data": 4}
    trends.sort(key=lambda item: (
        order[item["direction"]],
        -item["current_signal_count"],
        item["category"],
    ))
    return {
        "window_days": window_days,
        "current_window_start": current_start.isoformat(),
        "current_window_end": reference.isoformat(),
        "previous_window_start": previous_start.isoformat(),
        "previous_window_end": current_start.isoformat(),
        "eligible_pain_hypotheses": eligible_count,
        "undated_hypotheses": undated_count,
        "trend_count": len(trends),
        "trends": trends,
        "observation_scope": "newly_captured_source_backed_company_signals",
        "read_only": True,
        "automatic_pattern_validation": False,
        "automatic_opportunity_rescoring": False,
    }
