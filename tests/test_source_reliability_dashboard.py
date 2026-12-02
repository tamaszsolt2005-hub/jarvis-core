from datetime import datetime, timezone

from source_reliability_dashboard import build_source_domain_summary
from evidence_quality_calibration import build_evidence_quality_report


NOW = datetime(2026, 12, 2, tzinfo=timezone.utc)


def _row(domain, lead, observed):
    return {
        "evidence_id": (lead + "x" * 40)[:40],
        "source_url": f"https://{domain}/article",
        "source_kind": "company_dossier_fact",
        "entity_type": "company",
        "entity_id": lead,
        "lead_id": lead,
        "snapshot_id": "snapshot-1",
        "excerpt": "A detailed source excerpt describing a documented business fact and its context.",
        "evidence_type": "supporting",
        "observed_at": observed,
        "captured_at": "2026-12-01T00:00:00Z",
    }


def test_domain_summary_exposes_freshness_and_contradiction_counts_without_truth_claims():
    rows = [
        _row("fresh.example", "lead-a", "2026-11-30T00:00:00Z"),
        _row("fresh.example", "lead-b", "2026-11-20T00:00:00Z"),
        {
            **_row("stale.example", "lead-c", "2026-01-01T00:00:00Z"),
            "evidence_type": "contradicting",
        },
        _row("undated.example", "lead-d", "undated"),
    ]
    report = build_evidence_quality_report(rows, now=NOW)
    domains = {row["domain"]: row for row in build_source_domain_summary(report)}
    assert domains["fresh.example"]["evidence_count"] == 2
    assert domains["fresh.example"]["stale_over_90_days"] == 0
    assert domains["stale.example"]["contradicting_evidence"] == 1
    assert domains["stale.example"]["stale_over_90_days"] == 1
    assert domains["undated.example"]["undated_count"] == 1
