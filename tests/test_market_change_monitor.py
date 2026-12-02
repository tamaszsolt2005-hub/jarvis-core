from datetime import datetime, timezone

from market_change_monitor import build_market_change_report


NOW = datetime(2026, 12, 2, tzinfo=timezone.utc)


def _snapshot(snapshot_id, digest, researched, dossier):
    return {
        "snapshot_id": snapshot_id,
        "lead_id": "lead-1",
        "company_domain": "example.com",
        "content_sha256": digest,
        "researched_at": researched,
        "created_at": researched,
        "dossier": dossier,
    }


def test_market_change_report_detects_company_snapshot_differences():
    report = build_market_change_report(
        [
            _snapshot("old", "a" * 64, "2026-11-01T00:00:00Z", {"industry": "manufacturing", "size": "small"}),
            _snapshot("new", "b" * 64, "2026-12-01T00:00:00Z", {"industry": "manufacturing", "size": "medium"}),
        ],
        [],
        [],
        now=NOW,
    )
    assert len(report["company_snapshot_changes"]) == 1
    assert report["company_snapshot_changes"][0]["changed_fields"] == "size"
    assert report["stale_companies"] == []
    assert report["read_only"] is True
    assert report["external_market_feed_connected"] is False


def test_market_change_report_surfaces_new_patterns_reviews_and_stale_dossiers():
    report = build_market_change_report(
        [_snapshot("old", "a" * 64, "2026-06-01T00:00:00Z", {"industry": "retail"})],
        [{
            "id": "pattern-1",
            "title": "Repeated onboarding friction",
            "status": "candidate",
            "confidence": 0.62,
            "created_at": "2026-11-20T00:00:00Z",
            "updated_at": "2026-11-20T00:00:00Z",
        }],
        [{
            "market_pattern_id": "pattern-1",
            "decision": "under_review",
            "note": "Need more independent evidence",
            "reviewed_at": "2026-11-25T00:00:00Z",
        }],
        now=NOW,
    )
    assert len(report["recent_market_patterns"]) == 1
    assert len(report["recent_pattern_reviews"]) == 1
    assert len(report["stale_companies"]) == 1


def test_market_change_report_handles_bad_dates_and_rejects_naive_now():
    import pytest

    report = build_market_change_report(
        [_snapshot("only", "a" * 64, "not-a-date", {})],
        [],
        [],
        now=NOW,
    )
    assert report["stale_companies"][0]["age_days"] is None
    with pytest.raises(ValueError, match="timezone-aware"):
        build_market_change_report([], [], [], now=datetime(2026, 12, 2))
