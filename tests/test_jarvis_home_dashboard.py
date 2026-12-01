from types import SimpleNamespace

from jarvis_home_dashboard import (
    _format_timestamp,
    _read_rows,
    _snapshot_evidence_count,
)


def test_home_evidence_count_deduplicates_structured_evidence_ids():
    snapshots = [
        {"dossier": {"evidence_records": [
            {"evidence_id": "e1", "source_url": "https://example.com/a"},
            {"evidence_id": "e1", "source_url": "https://example.com/a"},
            {"evidence_id": "e2", "source_url": "https://example.com/b"},
        ]}},
    ]
    assert _snapshot_evidence_count(snapshots) == 2


def test_home_evidence_count_falls_back_to_fact_and_leader_sources():
    snapshots = [
        {"dossier": {
            "evidence_records": [],
            "facts": [
                {"source_url": "https://example.com/company"},
                {"source_url": "https://example.com/company"},
                {"source_url": "https://example.com/team"},
            ],
            "decision_maker": {"source_url": "https://example.com/team"},
        }},
    ]
    assert _snapshot_evidence_count(snapshots) == 2


def test_home_evidence_count_keeps_unavailable_distinct_from_zero():
    assert _snapshot_evidence_count(None) is None
    assert _snapshot_evidence_count([]) == 0


def test_home_read_rows_returns_only_mapping_rows():
    class Query:
        def select(self, *_args, **_kwargs):
            return self

        def limit(self, _limit):
            return self

        def execute(self):
            return SimpleNamespace(data=[{"id": "1"}, "invalid", {"id": "2"}])

    class DB:
        def table(self, _name):
            return Query()

    assert _read_rows(DB(), "leads", "id") == [{"id": "1"}, {"id": "2"}]


def test_home_read_rows_reports_unavailable_without_fabricating_empty_data():
    class DB:
        def table(self, _name):
            raise RuntimeError("unavailable")

    assert _read_rows(DB(), "leads", "id") is None
    assert _read_rows(None, "leads", "id") is None


def test_home_timestamp_is_formatted_and_invalid_values_remain_visible():
    assert _format_timestamp("not-a-date") == "not-a-date"
    assert _format_timestamp("") == "Időpont nem érhető el"
