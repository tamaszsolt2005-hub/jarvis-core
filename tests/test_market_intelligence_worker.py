from types import SimpleNamespace

import pytest

import market_intelligence_worker


def test_worker_skips_when_database_switch_is_disabled(monkeypatch, capsys):
    monkeypatch.setenv("SUPABASE_SERVICE_ROLE_KEY", "test-service-key")
    monkeypatch.setattr("jarvis_common.get_service_supabase", lambda: object())
    monkeypatch.setattr("automation_control.is_automation_enabled", lambda _db, key: key == "market_intelligence_watch" and False)
    monkeypatch.setattr(
        "market_external_intelligence.run_market_intelligence_cycle",
        lambda _db: (_ for _ in ()).throw(AssertionError("collector must not run")),
    )

    assert market_intelligence_worker.main() == 0
    assert '"status": "disabled"' in capsys.readouterr().out


def test_worker_requires_service_role_key(monkeypatch):
    monkeypatch.delenv("SUPABASE_SERVICE_ROLE_KEY", raising=False)
    monkeypatch.setattr(
        "jarvis_common.get_service_supabase",
        lambda: (_ for _ in ()).throw(AssertionError("database client must not be created")),
    )
    with pytest.raises(RuntimeError, match="SUPABASE_SERVICE_ROLE_KEY"):
        market_intelligence_worker.run_once()


def test_worker_runs_collector_only_after_switch_is_enabled(monkeypatch):
    db = object()
    monkeypatch.setenv("SUPABASE_SERVICE_ROLE_KEY", "test-service-key")
    monkeypatch.setattr("jarvis_common.get_service_supabase", lambda: db)
    monkeypatch.setattr("automation_control.is_automation_enabled", lambda _db, key: key == "market_intelligence_watch")
    expected = {"status": "succeeded", "items_inserted": 4}
    calls = []
    monkeypatch.setattr(
        "market_external_intelligence.run_market_intelligence_cycle",
        lambda received: calls.append(received) or expected,
    )

    assert market_intelligence_worker.run_once() == expected
    assert calls == [db]
