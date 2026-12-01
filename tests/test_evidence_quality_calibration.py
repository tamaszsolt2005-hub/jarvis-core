from datetime import datetime, timezone

import pytest

from evidence_quality_calibration import build_evidence_quality_report


NOW = datetime(2026, 12, 1, tzinfo=timezone.utc)


def _evidence(domain="example.com", lead_id="lead-1", observed="2026-11-15T00:00:00Z", **overrides):
    row = {
        "evidence_id": "e" * 32,
        "source_url": f"https://{domain}/case-study",
        "source_kind": "company_case_study",
        "entity_type": "lead",
        "entity_id": lead_id,
        "lead_id": lead_id,
        "snapshot_id": "snapshot-1",
        "excerpt": "A sufficiently detailed excerpt describing a concrete operational business fact and its context.",
        "evidence_type": "supporting",
        "observed_at": observed,
        "captured_at": "2026-11-16T00:00:00Z",
    }
    row.update(overrides)
    return row


def test_freshness_and_provenance_are_scored_as_metadata_not_truth():
    report = build_evidence_quality_report([_evidence()], now=NOW)
    item = report["evidence"][0]
    assert item["freshness_score"] == 100
    assert item["provenance_score"] == 100
    assert item["excerpt_score"] == 70
    assert report["average_metadata_quality_score"] == 90
    assert report["read_only"] is True
    assert report["automatic_source_reputation_updates"] is False
    assert report["automatic_confidence_updates"] is False


def test_undated_and_future_evidence_fail_closed_on_freshness():
    rows = [_evidence(observed="undated"), _evidence(domain="future.example", observed="2027-01-01T00:00:00Z")]
    report = build_evidence_quality_report(rows, now=NOW)
    assert report["undated_count"] == 2
    assert all(row["freshness_score"] == 0 for row in report["evidence"])


def test_confidence_calibration_requires_minimum_decision_sample():
    outcomes = {"leads": [
        {"lead_id": f"lead-{i}", "learning_label": label, "research_confidence": "high"}
        for i, label in enumerate(["positive", "negative", "positive"])
    ]}
    report = build_evidence_quality_report([], outcomes, min_decision_samples=3, now=NOW)
    high = next(row for row in report["confidence_calibration"] if row["confidence_bucket"] == "high")
    assert high["decision_sample_count"] == 3
    assert high["observed_positive_rate"] == pytest.approx(0.6667)
    assert high["eligible_for_calibration"] is True


def test_small_or_conflicting_samples_are_not_used_for_calibration():
    outcomes = {"leads": [
        {"lead_id": "a", "learning_label": "positive", "research_confidence": "high"},
        {"lead_id": "b", "learning_label": "negative", "research_confidence": "high"},
        {"lead_id": "c", "learning_label": "positive", "research_confidence": "high", "conflicting_signals": True},
    ]}
    report = build_evidence_quality_report([], outcomes, min_decision_samples=3, now=NOW)
    high = next(row for row in report["confidence_calibration"] if row["confidence_bucket"] == "high")
    assert high["decision_sample_count"] == 2
    assert high["eligible_for_calibration"] is False


def test_source_outcome_analysis_is_withheld_until_minimum_sample():
    rows = [_evidence("publisher.example", f"lead-{i}") for i in range(2)]
    outcomes = {"leads": [
        {"lead_id": f"lead-{i}", "learning_label": "positive" if i == 0 else "negative"}
        for i in range(2)
    ]}
    report = build_evidence_quality_report(rows, outcomes, min_decision_samples=3, now=NOW)
    source = report["source_outcomes"][0]
    assert source["decision_sample_count"] == 2
    assert source["eligible_for_outcome_analysis"] is False
    assert source["interpretation"] == "insufficient_outcome_sample"


def test_source_outcome_analysis_reports_observed_lead_outcomes_not_truth():
    rows = [_evidence("publisher.example", f"lead-{i}") for i in range(3)]
    outcomes = {"leads": [
        {"lead_id": f"lead-{i}", "learning_label": label}
        for i, label in enumerate(["positive", "positive", "negative"])
    ]}
    report = build_evidence_quality_report(rows, outcomes, min_decision_samples=3, now=NOW)
    source = report["source_outcomes"][0]
    assert source["eligible_for_outcome_analysis"] is True
    assert source["positive_rate"] == pytest.approx(0.6667)
    assert source["interpretation"] == "observed_outcomes_not_source_truth"


def test_invalid_minimum_sample_and_naive_now_are_rejected():
    with pytest.raises(ValueError, match="min_decision_samples"):
        build_evidence_quality_report([], min_decision_samples=1, now=NOW)
    with pytest.raises(ValueError, match="timezone-aware"):
        build_evidence_quality_report([], now=datetime(2026, 12, 1))
