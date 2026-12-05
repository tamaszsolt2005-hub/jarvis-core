from types import SimpleNamespace

import pytest

import automation_control as control


class FakeRPC:
    def __init__(self, data):
        self.data = data
        self.calls = []

    def rpc(self, name, params):
        self.calls.append((name, params))
        return SimpleNamespace(execute=lambda: SimpleNamespace(data=self.data))


class FakeQuery:
    def __init__(self, rows):
        self.rows = rows
        self.filters = []

    def select(self, fields):
        self.fields = fields
        return self

    def eq(self, key, value):
        self.filters.append((key, value))
        return self

    def limit(self, value):
        self.limit_value = value
        return self

    def execute(self):
        return SimpleNamespace(data=self.rows)


class FakeTableDB:
    def __init__(self, rows):
        self.query = FakeQuery(rows)

    def table(self, name):
        self.table_name = name
        return self.query


def test_read_controls_uses_authenticated_rpc():
    db = FakeRPC({"automations": {"daily_briefing": {"enabled": False}}})
    assert control.load_automation_controls_state(db)["daily_briefing"]["enabled"] is False
    assert db.calls == [("jarvis_automation_controls_state", {})]


def test_set_controls_validates_keys_types_and_reason_before_rpc():
    db = FakeRPC({"automations": {"daily_briefing": {"enabled": True}}})
    with pytest.raises(ValueError):
        control.set_automation_controls(db, {"unknown": True}, note="valid reason")
    with pytest.raises(ValueError):
        control.set_automation_controls(db, {"daily_briefing": 1}, note="valid reason")
    with pytest.raises(ValueError):
        control.set_automation_controls(db, {"daily_briefing": True}, note="no")
    result = control.set_automation_controls(
        db, {"daily_briefing": True}, note="Approved daily briefing"
    )
    assert result["daily_briefing"]["enabled"] is True
    assert db.calls == [(
        "jarvis_automation_controls_set",
        {"p_controls": {"daily_briefing": True}, "p_note": "Approved daily briefing"},
    )]


def test_workflow_switch_read_fails_closed_for_missing_or_malformed_rows():
    assert control.is_automation_enabled(FakeTableDB([]), "daily_briefing") is False
    assert control.is_automation_enabled(
        FakeTableDB([{"enabled": "true"}]), "daily_briefing"
    ) is False
    assert control.is_automation_enabled(
        FakeTableDB([{"enabled": True}]), "daily_briefing"
    ) is True


def test_workflow_switch_rejects_unknown_key():
    with pytest.raises(ValueError, match="Unknown"):
        control.is_automation_enabled(FakeTableDB([{"enabled": True}]), "shell")


def test_cli_writes_github_output_and_skips_disabled(monkeypatch, tmp_path):
    output = tmp_path / "github-output"
    monkeypatch.setenv("GITHUB_OUTPUT", str(output))
    monkeypatch.setenv("SUPABASE_SERVICE_ROLE_KEY", "test-service-role-key")
    monkeypatch.setattr(control, "get_service_supabase", lambda: FakeTableDB([]))
    assert control.main(["daily_briefing"]) == 0
    assert output.read_text(encoding="utf-8") == "enabled=false\n"


def test_cli_refuses_public_key_fallback(monkeypatch):
    monkeypatch.delenv("SUPABASE_SERVICE_ROLE_KEY", raising=False)
    monkeypatch.setattr(
        control, "get_service_supabase",
        lambda: (_ for _ in ()).throw(AssertionError("must not create a public-key client")),
    )
    with pytest.raises(RuntimeError, match="SUPABASE_SERVICE_ROLE_KEY is required"):
        control.main(["daily_briefing"])


def test_read_controls_accepts_single_row_rpc_payload():
    db = FakeRPC([{"automations": {"proactive_monitor": {"enabled": False}}, "recent_events": []}])
    state = control.load_automation_controls_state(db)
    assert state["proactive_monitor"]["enabled"] is False
    assert state["recent_events"] == []


def test_read_controls_rejects_missing_client_and_unexpected_shape():
    with pytest.raises(ValueError, match="authenticated Supabase"):
        control.load_automation_controls_state(None)
    with pytest.raises(ValueError, match="authenticated Supabase"):
        control.load_automation_controls_state(object())
    with pytest.raises(RuntimeError, match="unexpected response shape"):
        control.load_automation_controls_state(FakeRPC({"automations": []}))


def test_set_controls_rejects_missing_client_empty_and_oversized_payloads():
    with pytest.raises(ValueError, match="authenticated Supabase"):
        control.set_automation_controls(None, {"daily_briefing": True}, note="valid reason")
    db = FakeRPC({"automations": {}})
    with pytest.raises(ValueError, match="At least one"):
        control.set_automation_controls(db, {}, note="valid reason")
    too_many = {f"unknown_{index}": True for index in range(6)}
    with pytest.raises(ValueError, match="Too many"):
        control.set_automation_controls(db, too_many, note="valid reason")
    assert db.calls == []


def test_set_controls_accepts_single_row_rpc_payload_and_normalizes_note():
    db = FakeRPC([{"automations": {"proactive_monitor": {"enabled": True}}}])
    result = control.set_automation_controls(
        db, {"proactive_monitor": True}, note="  Approved proactive monitoring  "
    )
    assert result == {"proactive_monitor": {"enabled": True}}
    assert db.calls == [(
        "jarvis_automation_controls_set",
        {"p_controls": {"proactive_monitor": True}, "p_note": "Approved proactive monitoring"},
    )]


def test_set_controls_rejects_unexpected_rpc_response_shape():
    with pytest.raises(RuntimeError, match="unexpected response shape"):
        control.set_automation_controls(
            FakeRPC({"automations": []}),
            {"daily_briefing": True},
            note="Approved daily briefing",
        )


def test_cli_prints_enabled_state_without_github_output(monkeypatch, capsys):
    monkeypatch.delenv("GITHUB_OUTPUT", raising=False)
    monkeypatch.setenv("SUPABASE_SERVICE_ROLE_KEY", "test-service-role-key")
    monkeypatch.setattr(
        control, "get_service_supabase",
        lambda: FakeTableDB([{"enabled": True}]),
    )
    assert control.main(["daily_briefing"]) == 0
    assert "enabled=true" in capsys.readouterr().out


def test_market_intelligence_watch_is_an_allowlisted_automation():
    assert "market_intelligence_watch" in control.AUTOMATION_KEYS
    db = FakeTableDB([{"enabled": True}])
    assert control.is_automation_enabled(db, "market_intelligence_watch") is True
    assert db.query.filters == [("automation_key", "market_intelligence_watch")]
