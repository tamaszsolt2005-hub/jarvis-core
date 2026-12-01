from datetime import datetime, timedelta, timezone
from types import SimpleNamespace

import pytest

import data_quality_guardian as guardian


class Query:
    def __init__(self, rows):
        self.rows = rows
        self.columns = None
        self.row_limit = None
        self.row_start = 0
        self.row_end = None

    def select(self, columns):
        self.columns = columns
        return self

    def limit(self, value):
        self.row_limit = value
        return self

    def range(self, start, end):
        self.row_start = start
        self.row_end = end
        return self

    def execute(self):
        if self.row_end is not None:
            return SimpleNamespace(data=self.rows[self.row_start:self.row_end + 1])
        return SimpleNamespace(data=self.rows[:self.row_limit])


class ReadOnlyDB:
    def __init__(self, tables):
        self.tables = tables
        self.writes = []

    def table(self, name):
        return Query(self.tables.get(name, []))

    def rpc(self, *_args, **_kwargs):
        self.writes.append(("rpc", _args))
        raise AssertionError("Guardian must not call RPCs")


def test_guardian_detects_duplicate_companies_and_orphan_records():
    tables = {
        "leads": [
            {"id": "l1", "company_name": "Example Ltd", "website": "https://www.example.com", "email": "A@example.com"},
            {"id": "l2", "company_name": " example   ltd ", "website": "example.com/", "email": "a@example.com"},
        ],
        "business_pain_hypotheses": [
            {"id": "p1", "lead_id": "missing-lead", "snapshot_id": None, "status": "hypothesis"},
        ],
        "market_problem_patterns": [{"id": "m1", "title": "Pattern", "status": "candidate"}],
        "market_pattern_pains": [{"market_pattern_id": "missing-pattern", "company_pain_id": "missing-pain"}],
    }
    report = guardian.analyze_data_quality(tables, now=datetime(2026, 12, 1, tzinfo=timezone.utc))
    codes = {item["code"] for item in report["findings"]}
    assert {"duplicate_company_name", "duplicate_website", "duplicate_email",
            "orphan_pain_lead", "orphan_pattern_link", "orphan_pain_link"} <= codes
    assert report["counts"]["critical"] == 3


def test_guardian_detects_invalid_lifecycle_transitions_and_state_mismatch():
    tables = {
        "leads": [{"id": "lead-1", "company_name": "Example"}],
        "lead_customer_lifecycle": [{"lead_id": "lead-1", "stage": "contacted"}],
        "lead_customer_lifecycle_events": [{
            "id": "event-1", "lead_id": "lead-1", "event_type": "stage_changed",
            "from_stage": "approved_lead", "to_stage": "not-a-stage",
            "created_at": "2026-11-30T10:00:00Z",
        }],
    }
    report = guardian.analyze_data_quality(tables)
    codes = {item["code"] for item in report["findings"]}
    assert "invalid_lifecycle_transition" in codes
    assert "lifecycle_state_mismatch" in codes


def test_guardian_detects_stale_research_and_incomplete_scored_opportunity():
    now = datetime(2026, 12, 1, tzinfo=timezone.utc)
    tables = {
        "leads": [{"id": "lead-1", "company_name": "Example"}],
        "company_research_snapshots": [{
            "lead_id": "lead-1", "snapshot_id": "snapshot-1",
            "researched_at": (now - timedelta(days=120)).isoformat(),
            "dossier": {"evidence_records": []},
        }],
        "saas_opportunities": [{
            "id": "opp-1", "scoring_status": "scored",
            "score_problem_evidence": 50, "score_business_value": None,
            "score_willingness_to_pay": 50, "score_feasibility": 50,
            "score_reusability": 50, "score_risk": 10,
            "assessment_confidence": 0.8, "weighted_score": None,
        }],
    }
    report = guardian.analyze_data_quality(tables, now=now)
    codes = {item["code"] for item in report["findings"]}
    assert "stale_research" in codes
    assert "incomplete_scored_opportunity" in codes


def test_guardian_marks_missing_tables_and_truncated_scans_as_incomplete():
    status = {
        "leads": {"available": True, "rows": 2, "truncated": True},
        "intelligence_evidence": {"available": False, "rows": 0, "truncated": False, "error": "RuntimeError"},
    }
    report = guardian.analyze_data_quality({"leads": []}, status, row_limit=2)
    codes = {item["code"] for item in report["findings"]}
    assert "schema_unavailable" in codes
    assert "scan_truncated" in codes
    assert report["truncated"] is True


def test_guardian_queries_only_bounded_selected_columns_and_never_writes():
    db = ReadOnlyDB({"leads": [{"id": "lead-1", "company_name": "Example"}]})
    report = guardian.run_data_quality_guardian(db, limit=10)
    assert report["table_status"]["leads"]["available"] is True
    assert db.writes == []


def test_guardian_rejects_unbounded_or_invalid_scan_limit():
    db = ReadOnlyDB({})
    with pytest.raises(ValueError):
        guardian.run_data_quality_guardian(db, limit=guardian.MAX_ROWS + 1)
    with pytest.raises(ValueError):
        guardian.run_data_quality_guardian(db, limit=0)


def test_guardian_detects_duplicate_and_contradictory_evidence():
    tables = {
        "leads": [{"id": "lead-1", "company_name": "Example"}],
        "intelligence_evidence": [
            {"evidence_id": "evidence-1", "source_domain": "lead", "entity_id": "lead-1",
             "source_url": "https://example.com/report", "excerpt": "Revenue increased",
             "evidence_type": "supporting", "lead_id": "lead-1"},
            {"evidence_id": "evidence-2", "source_domain": "lead", "entity_id": "lead-1",
             "source_url": "https://example.com/report/", "excerpt": "Revenue increased",
             "evidence_type": "contradicting", "lead_id": "lead-1"},
            {"evidence_id": "evidence-3", "source_domain": "lead", "entity_id": "lead-1",
             "source_url": "https://example.com/report", "excerpt": "Revenue increased",
             "evidence_type": "supporting", "lead_id": "lead-1"},
        ],
    }
    report = guardian.analyze_data_quality(tables)
    codes = {item["code"] for item in report["findings"]}
    assert "duplicate_evidence" in codes
    assert "contradictory_evidence" in codes


def test_guardian_detects_snapshot_fingerprint_mismatch_and_orphan_graph_entity():
    tables = {
        "leads": [{"id": "lead-1", "company_name": "Example"}],
        "company_research_snapshots": [{
            "lead_id": "lead-1", "snapshot_id": "snapshot-1",
            "researched_at": "2026-11-30T10:00:00Z", "content_sha256": "0" * 64,
            "dossier": {"facts": [], "decision_maker": {}},
        }],
        "intelligence_entities": [{"id": "entity-1", "lead_id": "missing-lead"}],
    }
    report = guardian.analyze_data_quality(tables)
    codes = {item["code"] for item in report["findings"]}
    assert "snapshot_fingerprint_mismatch" in codes
    assert "orphan_graph_entity_lead" in codes


def test_guardian_reads_large_tables_in_pages_and_marks_limit_reached():
    rows = [{"id": f"lead-{index}", "company_name": f"Company {index}"} for index in range(1200)]
    db = ReadOnlyDB({"leads": rows})
    report = guardian.run_data_quality_guardian(db, limit=1200)
    assert report["table_status"]["leads"]["rows"] == 1200
    assert report["table_status"]["leads"]["truncated"] is True


def test_guardian_does_not_infer_orphans_when_parent_table_is_unavailable():
    tables = {
        "business_pain_hypotheses": [{"id": "pain-1", "lead_id": "lead-unknown", "status": "hypothesis"}],
    }
    status = {
        "leads": {"available": False, "rows": 0, "truncated": False, "error": "RuntimeError"},
        "business_pain_hypotheses": {"available": True, "rows": 1, "truncated": False},
    }
    report = guardian.analyze_data_quality(tables, status)
    assert "orphan_pain_lead" not in {item["code"] for item in report["findings"]}
