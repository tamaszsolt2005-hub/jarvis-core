from types import SimpleNamespace

from jarvis_home_dashboard import (
    _format_timestamp,
    _read_rows,
)


def test_home_read_rows_returns_only_mapping_rows():
    class Query:
        def select(self, *_args, **_kwargs):
            return self

        def order(self, *_args, **_kwargs):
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



def test_home_read_rows_orders_newest_records_before_applying_limit():
    calls = []

    class Query:
        def select(self, *_args, **_kwargs):
            return self

        def order(self, column, desc=False):
            calls.append((column, desc))
            return self

        def limit(self, count):
            calls.append(("limit", count))
            return self

        def execute(self):
            return SimpleNamespace(data=[{"id": "newest"}])

    class DB:
        def table(self, _name):
            return Query()

    rows = _read_rows(DB(), "company_research_snapshots", "id", order_by="researched_at")
    assert rows == [{"id": "newest"}]
    assert calls == [("researched_at", True), ("limit", 1000)]


def test_home_read_rows_rejects_unbounded_or_invalid_limits():
    class DB:
        def table(self, _name):
            raise AssertionError("Invalid limits must be rejected before DB access")

    assert _read_rows(DB(), "leads", "id", limit=0) is None
    assert _read_rows(DB(), "leads", "id", limit=1001) is None
    assert _read_rows(DB(), "leads", "id", limit=True) is None
