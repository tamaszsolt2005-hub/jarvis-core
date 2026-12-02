from __future__ import annotations

from types import SimpleNamespace

from jarvis_memory import (
    get_memory_history,
    memory_command,
    replace_memory,
)


def test_memory_command_parses_explicit_version_correction():
    assert memory_command(
        "Frissítsd a memóriát: Magyarország az elsődleges piacunk => Németország az elsődleges piacunk"
    ) == (
        "replace",
        "Magyarország az elsődleges piacunk => Németország az elsődleges piacunk",
    )


def test_memory_command_requires_both_sides_of_correction():
    assert memory_command("Pontosítsd a memóriát: régi emlék") == ("none", "")
    assert memory_command("Módosítsd a memóriát: => új emlék") == ("none", "")
    assert memory_command("Frissítsd a memóriát: régi emlék =>") == ("none", "")


def test_memory_history_command_is_distinct_from_active_memory_list():
    assert memory_command("Mutasd a memória történetét") == ("history", "")
    assert memory_command("Mutasd a memóriádat") == ("list", "")


class _Result:
    def __init__(self, data):
        self.data = data


class _Query:
    def __init__(self, rows):
        self.rows = rows
        self.active_filter = None
        self.limit_value = None

    def select(self, _columns):
        return self

    def eq(self, key, value):
        if key == "active":
            self.active_filter = value
        return self

    def order(self, *_args, **_kwargs):
        return self

    def limit(self, value):
        self.limit_value = value
        return self

    def execute(self):
        rows = self.rows
        if self.active_filter is not None:
            rows = [row for row in rows if row.get("active") == self.active_filter]
        return _Result([dict(row) for row in rows[: self.limit_value]])


class _DB:
    def __init__(self, rows):
        self.rows = rows
        self.rpc_calls = []

    def table(self, _name):
        return _Query(self.rows)

    def rpc(self, name, params):
        self.rpc_calls.append((name, params))
        return SimpleNamespace(execute=lambda: _Result("new-memory-id"))


def test_replace_memory_calls_atomic_rpc_for_one_exact_full_match():
    db = _DB([
        {
            "id": "old-memory-id",
            "category": "decision",
            "content": "Németország legyen a második célpiac",
            "active": True,
        },
        {
            "id": "other-id",
            "category": "lesson",
            "content": "A partneri ajánlás működött a gyártási szektorban",
            "active": True,
        },
    ])
    result = replace_memory(
        db,
        "Németország második célpiac",
        "Ausztria legyen a második célpiac",
    )
    assert result == {
        "status": "replaced",
        "old_id": "old-memory-id",
        "new_id": "new-memory-id",
        "category": "decision",
    }
    assert db.rpc_calls == [(
        "replace_jarvis_memory",
        {
            "p_old_id": "old-memory-id",
            "p_content": "Ausztria legyen a második célpiac",
        },
    )]


def test_replace_memory_refuses_ambiguous_match_without_database_write():
    db = _DB([
        {"id": "one", "category": "lesson", "content": "A partneri ajánlás működött a gyártásban", "active": True},
        {"id": "two", "category": "outcome", "content": "A partneri ajánlás működött a gyártási szektorban", "active": True},
    ])
    result = replace_memory(db, "partneri ajánlás működött gyártás", "Új megfogalmazás")
    assert result == {"status": "ambiguous", "matches": 2}
    assert db.rpc_calls == []


def test_replace_memory_refuses_partial_or_missing_match_without_write():
    db = _DB([
        {"id": "one", "category": "decision", "content": "Németország legyen a második célpiac", "active": True},
    ])
    assert replace_memory(db, "Németország Ausztria", "Ausztria legyen a második célpiac") == {
        "status": "not_found"
    }
    assert replace_memory(db, "Németország", "Ausztria legyen a második célpiac") == {
        "status": "not_found"
    }
    assert db.rpc_calls == []


def test_replace_memory_rejects_sensitive_replacement_before_database_access():
    class ForbiddenDB:
        def table(self, _name):
            raise AssertionError("Invalid replacement must not read the database")

        def rpc(self, *_args, **_kwargs):
            raise AssertionError("Invalid replacement must not write")

    assert replace_memory(
        ForbiddenDB(),
        "Németország második célpiac",
        "A jelszó: supersecret123",
    ) == {"status": "invalid"}


def test_memory_history_includes_archived_versions_and_clamps_limit():
    db = _DB([
        {"id": "new", "category": "decision", "content": "Új célpiac", "active": True, "supersedes_id": "old"},
        {"id": "old", "category": "decision", "content": "Régi célpiac", "active": False, "supersedes_id": None},
    ])
    history = get_memory_history(db, limit=500)
    assert len(history) == 2
    assert {row["active"] for row in history} == {True, False}
