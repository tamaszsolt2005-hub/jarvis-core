"""Render and database-boundary tests for the read-only workspaces."""
from contextlib import nullcontext
from types import SimpleNamespace
from datetime import datetime, timezone


class FakeUI:
    def __init__(self):
        self.calls = []
    def tabs(self, labels):
        return tuple(nullcontext() for _ in labels)
    def __getattr__(self, name):
        def record(*args, **kwargs):
            self.calls.append((name, args, kwargs))
        return record


class FakeQuery:
    def __init__(self, rows):
        self.rows = rows
    def select(self, *_args, **_kwargs):
        return self
    def order(self, *_args, **_kwargs):
        return self
    def limit(self, *_args, **_kwargs):
        return self
    def execute(self):
        return SimpleNamespace(data=self.rows)


class FakeDB:
    def __init__(self, tables=None, rpc_data=None):
        self.tables = tables or {}
        self.rpc_data = rpc_data if rpc_data is not None else {"ok": True}
    def table(self, name):
        return FakeQuery(self.tables.get(name, []))
    def rpc(self, _name, _args):
        return FakeQuery(self.rpc_data)


def test_security_audit_rpc_accepts_dict_and_rejects_missing_client():
    import pytest
    from security_reliability_dashboard import load_audit_chain_status

    assert load_audit_chain_status(FakeDB(rpc_data={"ok": True})) == {"ok": True}
    with pytest.raises(ValueError, match="authenticated database"):
        load_audit_chain_status(None)
    with pytest.raises(RuntimeError, match="unexpected response"):
        load_audit_chain_status(FakeDB(rpc_data=[]))


def test_security_page_renders_read_only_admin_overview(monkeypatch):
    import security_reliability_dashboard as page

    ui = FakeUI()
    monkeypatch.setattr(page, "st", ui)
    monkeypatch.setattr(page, "render_page_header", lambda *_a, **_k: None)
    monkeypatch.setattr(page, "render_summary_metrics", lambda *_a, **_k: None)
    monkeypatch.setattr(page, "has_permission", lambda *_a: True)
    monkeypatch.setattr(page, "get_secret", lambda _name: "configured")
    monkeypatch.setattr(page, "load_worker_control_state", lambda _db: {
        "paused": True, "updated_at": "2026-12-01T10:00:00Z",
    })
    monkeypatch.setattr(page, "_build_ops_alerts", lambda _worker: [])
    monkeypatch.setattr(page, "load_automation_controls_state", lambda _db: {
        key: {"enabled": key == "daily_briefing"}
        for key in (
            "company_research_schedule", "email_inbox_monitor",
            "daily_briefing", "proactive_monitor", "global_lead_research",
        )
    })
    monkeypatch.setattr(page, "load_audit_chain_status", lambda _db: {
        "ok": True, "total_entries": 12, "invalid_hashes": 0,
        "missing_predecessors": 0, "forks": 0,
    })
    page.render_security_reliability_page(FakeDB(), auth_enabled=True, role="admin")
    assert len([call for call in ui.calls if call[0] == "dataframe"]) == 2
    assert any(call[0] == "warning" for call in ui.calls)
    assert any(call[0] == "success" for call in ui.calls)


def test_security_page_fails_closed_for_unauthorized_and_unavailable_dependencies(monkeypatch):
    import security_reliability_dashboard as page

    ui = FakeUI()
    monkeypatch.setattr(page, "st", ui)
    monkeypatch.setattr(page, "render_page_header", lambda *_a, **_k: None)
    page.render_security_reliability_page(FakeDB(), auth_enabled=False, role="admin")
    assert any(call[0] == "error" for call in ui.calls)

    ui.calls.clear()
    monkeypatch.setattr(page, "has_permission", lambda *_a: True)
    monkeypatch.setattr(page, "get_secret", lambda _name: None)
    monkeypatch.setattr(page, "load_worker_control_state", lambda _db: (_ for _ in ()).throw(RuntimeError("worker")))
    monkeypatch.setattr(page, "load_automation_controls_state", lambda _db: (_ for _ in ()).throw(RuntimeError("automation")))
    monkeypatch.setattr(page, "load_audit_chain_status", lambda _db: (_ for _ in ()).throw(RuntimeError("audit")))
    monkeypatch.setattr(page, "render_summary_metrics", lambda *_a, **_k: None)
    page.render_security_reliability_page(FakeDB(), auth_enabled=True, role="admin")
    assert sum(call[0] == "error" for call in ui.calls) >= 2
    assert any(call[0] == "warning" for call in ui.calls)


def test_source_reliability_loader_validates_and_enriches_evidence():
    import pytest
    from source_reliability_dashboard import load_source_reliability_report

    rows = [{
        "evidence_id": "evidence-1", "source_url": "https://example.com/a",
        "source_kind": "company_dossier_fact", "entity_type": "company",
        "entity_id": "company-1", "lead_id": "lead-1", "snapshot_id": "snap-1",
        "excerpt": "A sufficiently detailed excerpt about the company and its product.",
        "evidence_type": "supporting", "observed_at": "2026-12-01T00:00:00Z",
        "captured_at": "2026-12-01T00:00:00Z",
    }]
    report = load_source_reliability_report(
        FakeDB({"intelligence_evidence": rows}),
        now=datetime(2026, 12, 2, tzinfo=timezone.utc),
    )
    assert report["evidence_limit"] == 5000
    assert report["source_domains"][0]["domain"] == "example.com"
    with pytest.raises(ValueError):
        load_source_reliability_report(None)
    with pytest.raises(RuntimeError):
        load_source_reliability_report(FakeDB({"intelligence_evidence": ["invalid"]}))


def test_source_reliability_page_renders_data_and_denies_unauthorized(monkeypatch):
    import source_reliability_dashboard as page

    ui = FakeUI()
    monkeypatch.setattr(page, "st", ui)
    monkeypatch.setattr(page, "render_page_header", lambda *_a, **_k: None)
    monkeypatch.setattr(page, "render_summary_metrics", lambda *_a, **_k: None)
    monkeypatch.setattr(page, "has_permission", lambda *_a: True)
    monkeypatch.setattr(page, "load_source_reliability_report", lambda _db: {
        "evidence": [{"domain": "example.com", "age_days": 120, "evidence_type": "contradicting"}],
        "source_domains": [{"domain": "example.com", "evidence_count": 1}],
        "evidence_count": 1, "average_metadata_quality_score": 75,
        "undated_count": 0, "evidence_limit": 5000,
    })
    page.render_source_reliability_page(FakeDB(), auth_enabled=True, role="analyst")
    assert len([call for call in ui.calls if call[0] == "dataframe"]) == 2
    assert any(call[0] == "markdown" for call in ui.calls)

    ui.calls.clear()
    monkeypatch.setattr(page, "has_permission", lambda *_a: False)
    page.render_source_reliability_page(FakeDB(), auth_enabled=True, role="viewer")
    assert any(call[0] == "error" for call in ui.calls)


def test_source_reliability_page_shows_safe_empty_state_on_load_failure(monkeypatch):
    import source_reliability_dashboard as page

    ui = FakeUI()
    monkeypatch.setattr(page, "st", ui)
    monkeypatch.setattr(page, "render_page_header", lambda *_a, **_k: None)
    monkeypatch.setattr(page, "has_permission", lambda *_a: True)
    monkeypatch.setattr(page, "load_source_reliability_report", lambda _db: (_ for _ in ()).throw(RuntimeError("db")))
    page.render_source_reliability_page(FakeDB(), auth_enabled=True, role="analyst")
    assert any(call[0] == "error" for call in ui.calls)
    assert any(call[0] == "caption" for call in ui.calls)


def test_market_loader_reads_bounded_tables_and_rejects_bad_shapes():
    import pytest
    from market_change_monitor import load_market_change_report

    report = load_market_change_report(FakeDB())
    assert report["snapshot_limit"] == 2000
    assert report["read_only"] is True
    with pytest.raises(ValueError):
        load_market_change_report(None)
    with pytest.raises(RuntimeError):
        load_market_change_report(FakeDB({"company_research_snapshots": ["invalid"]}))


def test_market_change_page_renders_all_sections_and_access_guards(monkeypatch):
    import market_change_monitor as page

    ui = FakeUI()
    monkeypatch.setattr(page, "st", ui)
    monkeypatch.setattr(page, "render_page_header", lambda *_a, **_k: None)
    monkeypatch.setattr(page, "render_summary_metrics", lambda *_a, **_k: None)
    monkeypatch.setattr(page, "has_permission", lambda *_a: True)
    monkeypatch.setattr(page, "load_market_change_report", lambda _db: {
        "snapshot_company_count": 1,
        "company_snapshot_changes": [{"lead_id": "lead-1"}],
        "stale_companies": [{"lead_id": "lead-1"}],
        "recent_market_patterns": [{"id": "pattern-1"}],
        "recent_pattern_reviews": [{"market_pattern_id": "pattern-1"}],
        "stale_after_days": 90,
    })
    page.render_market_change_page(FakeDB(), auth_enabled=True, role="analyst")
    assert len([call for call in ui.calls if call[0] == "dataframe"]) == 4
    assert any(call[0] == "warning" for call in ui.calls)
    assert any(call[0] == "caption" for call in ui.calls)

    ui.calls.clear()
    monkeypatch.setattr(page, "has_permission", lambda *_a: False)
    page.render_market_change_page(FakeDB(), auth_enabled=True, role="viewer")
    assert any(call[0] == "error" for call in ui.calls)


def test_market_change_page_uses_safe_error_state_and_empty_states(monkeypatch):
    import market_change_monitor as page

    ui = FakeUI()
    monkeypatch.setattr(page, "st", ui)
    monkeypatch.setattr(page, "render_page_header", lambda *_a, **_k: None)
    monkeypatch.setattr(page, "has_permission", lambda *_a: True)
    monkeypatch.setattr(page, "load_market_change_report", lambda _db: (_ for _ in ()).throw(RuntimeError("db")))
    page.render_market_change_page(FakeDB(), auth_enabled=True, role="analyst")
    assert any(call[0] == "error" for call in ui.calls)

    ui.calls.clear()
    monkeypatch.setattr(page, "load_market_change_report", lambda _db: {
        "snapshot_company_count": 0, "company_snapshot_changes": [],
        "stale_companies": [], "recent_market_patterns": [],
        "recent_pattern_reviews": [], "stale_after_days": 90,
    })
    monkeypatch.setattr(page, "render_summary_metrics", lambda *_a, **_k: None)
    page.render_market_change_page(FakeDB(), auth_enabled=True, role="analyst")
    assert any(call[0] == "info" for call in ui.calls)
    assert any(call[0] == "success" for call in ui.calls)
