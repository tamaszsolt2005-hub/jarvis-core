from __future__ import annotations

import system_control_dashboard as page
from automation_control import AUTOMATION_KEYS


class _Context:
    def __enter__(self):
        return self

    def __exit__(self, *_args):
        return False


class _Column(_Context):
    def __init__(self, owner):
        self.owner = owner

    def metric(self, label, value):
        self.owner.messages.append(("metric", label, value))


class FakeStreamlit:
    def __init__(self, *, toggles=None, submit_labels=(), note="Approved operational change"):
        self.toggles = toggles or {}
        self.submit_labels = set(submit_labels)
        self.note = note
        self.messages = []
        self.rerun_called = False

    def _record(self, name, *args, **kwargs):
        self.messages.append((name, *args))

    def title(self, *args, **kwargs): self._record("title", *args, **kwargs)
    def caption(self, *args, **kwargs): self._record("caption", *args, **kwargs)
    def markdown(self, *args, **kwargs): self._record("markdown", *args, **kwargs)
    def info(self, *args, **kwargs): self._record("info", *args, **kwargs)
    def warning(self, *args, **kwargs): self._record("warning", *args, **kwargs)
    def success(self, *args, **kwargs): self._record("success", *args, **kwargs)
    def error(self, *args, **kwargs): self._record("error", *args, **kwargs)
    def divider(self, *args, **kwargs): self._record("divider", *args, **kwargs)
    def dataframe(self, *args, **kwargs): self._record("dataframe", *args, **kwargs)

    def columns(self, count, **_kwargs):
        return [_Column(self) for _ in range(count)]

    def container(self, **_kwargs):
        return _Context()

    def form(self, *_args, **_kwargs):
        return _Context()

    def toggle(self, _label, *, value, key, **_kwargs):
        return self.toggles.get(key, value)

    def text_input(self, *_args, **_kwargs):
        return self.note

    def form_submit_button(self, label, **_kwargs):
        return label in self.submit_labels

    def rerun(self):
        self.rerun_called = True


def _automation_state():
    return {
        key: {"enabled": False, "updated_at": "2026-12-01T10:00:00Z"}
        for key in AUTOMATION_KEYS
    } | {
        "recent_events": [
            {
                "event_id": 1,
                "automation_key": "daily_briefing",
                "enabled": False,
                "note": "Disabled after review",
                "actor_id": "admin-fixture",
                "created_at": "2026-12-01T10:00:00Z",
            }
        ]
    }


def _worker_state():
    return {
        "paused": True,
        "updated_at": "2026-12-01T10:00:00Z",
        "counts": {"queued": 2, "running": 1, "retry_wait": 0, "succeeded": 4, "dead_letter": 0},
        "budget_today": {
            "reserved_microusd": 100000,
            "committed_microusd": 200000,
            "actual_microusd": 50000,
            "limit_microusd": 1000000,
        },
    }


def _prepare(monkeypatch, *, fake_st=None, automation_state=None, worker_state=None):
    fake_st = fake_st or FakeStreamlit()
    monkeypatch.setattr(page, "st", fake_st)
    monkeypatch.setattr(page, "render_workspace_eyebrow", lambda *_args, **_kwargs: None)
    monkeypatch.setattr(page, "has_permission", lambda role, permission: role in {"admin", "operator"} and permission == "research.manage")
    monkeypatch.setattr(page, "load_automation_controls_state", lambda _db: automation_state if automation_state is not None else _automation_state())
    monkeypatch.setattr(page, "load_worker_control_state", lambda _db: worker_state if worker_state is not None else _worker_state())
    return fake_st


def test_system_control_page_denies_legacy_or_unauthenticated_sessions(monkeypatch):
    fake_st = _prepare(monkeypatch)
    monkeypatch.setattr(page, "load_automation_controls_state", lambda _db: (_ for _ in ()).throw(AssertionError("must not read controls")))
    page.render_system_control_page(object(), auth_enabled=False, role="admin")
    assert any(item[0] == "error" for item in fake_st.messages)


def test_system_control_page_renders_switches_audit_and_worker_budget(monkeypatch):
    fake_st = _prepare(monkeypatch)
    page.render_system_control_page(object(), auth_enabled=True, role="operator")
    assert any(item[0] == "title" and item[1] == "Rendszervezérlő" for item in fake_st.messages)
    assert any(item[0] == "dataframe" for item in fake_st.messages)
    assert any(
        item[0] == "markdown"
        and "jarvis-summary-grid-compact" in item[1]
        and "Napi keret" in item[1]
        for item in fake_st.messages
    )
    assert any(item[0] == "error" and item[1] == "Kódszinten tiltva" for item in fake_st.messages)
    assert not fake_st.rerun_called


def test_system_control_page_saves_only_changed_switches_with_reason(monkeypatch):
    fake_st = FakeStreamlit(
        toggles={"jarvis_automation_toggle_daily_briefing": True},
        submit_labels={"Automatizmusok mentése"},
    )
    _prepare(monkeypatch, fake_st=fake_st)
    saved = []
    monkeypatch.setattr(page, "set_automation_controls", lambda db, controls, *, note: saved.append((db, controls, note)))
    db = object()
    page.render_system_control_page(db, auth_enabled=True, role="admin")
    assert saved == [(db, {"daily_briefing": True}, "Approved operational change")]
    assert fake_st.rerun_called


def test_system_control_page_rejects_short_automation_reason(monkeypatch):
    fake_st = FakeStreamlit(
        toggles={"jarvis_automation_toggle_daily_briefing": True},
        submit_labels={"Automatizmusok mentése"},
        note="no",
    )
    _prepare(monkeypatch, fake_st=fake_st)
    monkeypatch.setattr(page, "set_automation_controls", lambda *_args, **_kwargs: (_ for _ in ()).throw(AssertionError("must not save")))
    page.render_system_control_page(object(), auth_enabled=True, role="admin")
    assert any(item[0] == "error" and "legalább 5 karakter" in item[1] for item in fake_st.messages)


def test_system_control_page_fails_closed_when_automation_state_is_unavailable(monkeypatch):
    fake_st = _prepare(monkeypatch)
    monkeypatch.setattr(page, "load_automation_controls_state", lambda _db: (_ for _ in ()).throw(ConnectionError("db down")))
    monkeypatch.setattr(page, "load_worker_control_state", lambda _db: (_ for _ in ()).throw(AssertionError("worker state must not be read")))
    page.render_system_control_page(object(), auth_enabled=True, role="admin")
    assert any(item[0] == "error" and "adatbázis-állapota nem olvasható" in item[1] for item in fake_st.messages)


def test_system_control_page_fails_closed_on_missing_switch_row(monkeypatch):
    fake_st = _prepare(monkeypatch, automation_state={"recent_events": []})
    monkeypatch.setattr(page, "load_worker_control_state", lambda _db: (_ for _ in ()).throw(AssertionError("worker state must not be read")))
    page.render_system_control_page(object(), auth_enabled=True, role="admin")
    assert any(item[0] == "error" and "Hiányos adatbázis-állapot" in item[1] for item in fake_st.messages)


def test_system_control_page_worker_resume_requires_reason_and_uses_guarded_rpc(monkeypatch):
    fake_st = FakeStreamlit(submit_labels={"Worker folytatása"})
    _prepare(monkeypatch, fake_st=fake_st)
    calls = []
    monkeypatch.setattr(page, "set_worker_paused", lambda db, *, paused, note: calls.append((db, paused, note)))
    db = object()
    page.render_system_control_page(db, auth_enabled=True, role="admin")
    assert calls == [(db, False, "Approved operational change")]
    assert fake_st.rerun_called


def test_system_control_page_worker_state_error_disables_worker_controls(monkeypatch):
    fake_st = _prepare(monkeypatch)
    monkeypatch.setattr(page, "load_worker_control_state", lambda _db: (_ for _ in ()).throw(ConnectionError("db down")))
    monkeypatch.setattr(page, "set_worker_paused", lambda *_args, **_kwargs: (_ for _ in ()).throw(AssertionError("must not write")))
    page.render_system_control_page(object(), auth_enabled=True, role="admin")
    assert any(item[0] == "error" and "worker állapota nem olvasható" in item[1] for item in fake_st.messages)
