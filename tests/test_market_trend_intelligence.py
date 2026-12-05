from datetime import datetime, timezone

import pytest

from market_trend_intelligence import build_market_trend_report


def _pain(pain_id, company_id, category, created_at, *, status="hypothesis"):
    return {
        "id": pain_id,
        "lead_id": company_id,
        "category": category,
        "statement": f"Repeated {category} workflow issue across company operations",
        "status": status,
        "created_at": created_at,
        "evidence": [{
            "source_url": f"https://{company_id}.example.com/report",
            "excerpt": f"Source evidence for {category} workflow issue.",
            "evidence_type": "supporting",
        }],
    }


NOW = datetime(2026, 12, 5, 12, tzinfo=timezone.utc)


def test_market_trend_detects_rising_category_from_adjacent_windows():
    rows = [
        _pain("old-1", "co-old-1", "finance", "2026-10-20T10:00:00Z"),
        _pain("old-2", "co-old-2", "finance", "2026-11-01T10:00:00Z"),
        _pain("new-1", "co-new-1", "finance", "2026-11-20T10:00:00Z"),
        _pain("new-2", "co-new-2", "finance", "2026-11-25T10:00:00Z"),
        _pain("new-3", "co-new-3", "finance", "2026-12-01T10:00:00Z"),
        _pain("new-4", "co-new-4", "finance", "2026-12-02T10:00:00Z"),
    ]

    report = build_market_trend_report(rows, now=NOW, window_days=30)
    finance = next(item for item in report["trends"] if item["category"] == "finance")

    assert finance["direction"] == "rising"
    assert finance["current_signal_count"] == 4
    assert finance["previous_signal_count"] == 2
    assert finance["current_company_count"] == 4
    assert finance["eligible_for_interpretation"] is True
    assert report["read_only"] is True
    assert report["automatic_pattern_validation"] is False
    assert report["automatic_opportunity_rescoring"] is False


def test_new_signal_requires_minimum_signals_and_distinct_companies():
    rows = [
        _pain("new-1", "co-1", "technology", "2026-11-20T10:00:00Z"),
        _pain("new-2", "co-2", "technology", "2026-11-25T10:00:00Z"),
    ]
    report = build_market_trend_report(rows, now=NOW, window_days=30)
    trend = report["trends"][0]

    assert trend["direction"] == "insufficient_data"
    assert trend["eligible_for_interpretation"] is False


def test_rejected_unsupported_undated_and_duplicate_signals_are_excluded():
    rejected = _pain("rejected", "co-1", "finance", "2026-11-20T10:00:00Z", status="rejected")
    unsupported = _pain("unsupported", "co-2", "finance", "2026-11-20T10:00:00Z")
    unsupported["evidence"] = []
    undated = _pain("undated", "co-3", "finance", None)
    valid = _pain("valid", "co-4", "finance", "2026-11-20T10:00:00Z")

    report = build_market_trend_report(
        [rejected, unsupported, undated, valid, valid],
        now=NOW,
        window_days=30,
    )

    assert report["eligible_pain_hypotheses"] == 2
    assert report["undated_hypotheses"] == 1
    assert report["trends"][0]["current_signal_count"] == 1


@pytest.mark.parametrize("kwargs", [
    {"window_days": 6},
    {"window_days": 366},
    {"min_signals": 0},
    {"min_companies": 0},
])
def test_market_trend_rejects_invalid_thresholds(kwargs):
    with pytest.raises(ValueError):
        build_market_trend_report([], now=NOW, **kwargs)


def test_naive_reference_datetime_is_treated_as_utc():
    report = build_market_trend_report([], now=datetime(2026, 12, 5, 12), window_days=30)
    assert report["current_window_end"] == "2026-12-05T12:00:00+00:00"
