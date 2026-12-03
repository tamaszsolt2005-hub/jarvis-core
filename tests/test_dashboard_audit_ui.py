"""Authenticated audit-page UI branches for the unified JARVIS user model."""
from __future__ import annotations

import time
from pathlib import Path

from streamlit.testing.v1 import AppTest

import audit_access
import jarvis_common


ROOT = Path(__file__).resolve().parents[1]
USER_SESSION = {
    "access_token": "user-access",
    "refresh_token": "user-refresh",
    "user_id": "10000000-0000-0000-0000-000000000001",
    "email": "user@example.test",
}
REFRESHED_SESSION = {**USER_SESSION, "access_token": "refreshed-access"}


class _RowsDB:
    def table(self, _name):
        raise AssertionError("The audit UI must use its verified user client.")


def _prepare_audit_app(monkeypatch, *, auth_session=True):
    monkeypatch.setattr(jarvis_common, "get_secret", lambda _name, default=None: default)
    monkeypatch.setattr(jarvis_common, "get_legacy_dashboard_supabase", _RowsDB)
    monkeypatch.setattr(jarvis_common, "env_bool", lambda _name, default=False: default)
    monkeypatch.setattr(jarvis_common, "get_model_name", lambda: "test-model")
    monkeypatch.setattr(jarvis_common, "estimate_response_tokens", lambda _prompt: 128)
    monkeypatch.setattr(jarvis_common, "generate_text", lambda *_args, **_kwargs: "unused")
    monkeypatch.setattr(jarvis_common, "log_event", lambda *_args, **_kwargs: True)
    app = AppTest.from_file(str(ROOT / "dashboard.py"), default_timeout=20)
    app.run()
    app.session_state["authenticated"] = True
    app.session_state["_jarvis_authenticated_at"] = time.time()
    app.session_state["jarvis_page"] = "audit"
    if auth_session:
        app.session_state["_jarvis_auth_session"] = dict(USER_SESSION)
    app.run()
    return app


def _patch_verified_user(monkeypatch, *, page=None):
    client = object()
    monkeypatch.setattr(
        audit_access, "verified_audit_user_client",
        lambda _session: (client, dict(REFRESHED_SESSION)),
    )
    monkeypatch.setattr(
        audit_access, "fetch_audit_page",
        lambda _client, **_kwargs: page or {"events": [], "next_cursor": None},
    )
    return client


def _events():
    return [{
        "id": "event-1",
        "created_at": "2026-11-24T18:00:00Z",
        "module": "dashboard",
        "message": "chat_response",
        "status": "success",
        "operation_id": "operation-1",
    }]


def test_audit_page_requires_authenticated_supabase_user(monkeypatch):
    app = _prepare_audit_app(monkeypatch, auth_session=False)
    assert not app.exception
    assert any("Supabase Auth-belépés szükséges" in item.value for item in app.info)
    assert "_jarvis_auth_session" not in app.session_state


def test_audit_page_renders_for_any_verified_user_and_checks_integrity(monkeypatch):
    _patch_verified_user(monkeypatch, page={"events": _events(), "next_cursor": None})
    monkeypatch.setattr(
        audit_access, "verify_audit_integrity",
        lambda _client: {"ok": True, "total_entries": 1},
    )
    app = _prepare_audit_app(monkeypatch)
    assert not app.exception
    assert len(app.get("dataframe")) == 1
    assert any("Hitelesített felhasználó" in item.value for item in app.caption)

    app.button(key="jarvis_audit_integrity_check").click().run()
    assert not app.exception
    assert any("ellenőrzése sikeres" in item.value for item in app.success)


def test_audit_page_expired_user_session_is_cleared(monkeypatch):
    import jarvis_errors

    reports = []
    app = _prepare_audit_app(monkeypatch)
    monkeypatch.setattr(
        audit_access, "verified_audit_user_client",
        lambda *_args: (_ for _ in ()).throw(PermissionError("expired")),
    )
    monkeypatch.setattr(
        jarvis_errors, "report_error",
        lambda error, **kwargs: reports.append((error, kwargs)),
    )
    app.session_state["_jarvis_audit_export_pending"] = {"operation_id": "old"}
    app.session_state["_jarvis_audit_cursor_stack"] = [None, {"id": "cursor"}]
    app.run()

    assert not app.exception
    assert "_jarvis_audit_export_pending" not in app.session_state
    assert "_jarvis_audit_cursor_stack" not in app.session_state
    assert reports and reports[0][1]["operation"] == "audit_user_session_validation"
    assert any("érvénytelen vagy lejárt" in item.value for item in app.error)


def test_audit_page_database_failure_is_reported(monkeypatch):
    import jarvis_errors

    reports = []
    app = _prepare_audit_app(monkeypatch)
    _patch_verified_user(monkeypatch)
    monkeypatch.setattr(
        audit_access, "fetch_audit_page",
        lambda *_args, **_kwargs: (_ for _ in ()).throw(RuntimeError("schema missing")),
    )
    monkeypatch.setattr(
        jarvis_errors, "report_error",
        lambda error, **kwargs: reports.append((error, kwargs)),
    )
    app.run()
    assert not app.exception
    assert any("auditnapló nem olvasható" in item.value for item in app.error)
    assert reports and reports[-1][1]["operation"] == "audit_user_read"


def test_audit_csv_export_is_bound_to_current_user_and_audited(monkeypatch):
    import streamlit

    statuses = []
    app = _prepare_audit_app(monkeypatch)
    _patch_verified_user(monkeypatch, page={"events": _events(), "next_cursor": None})
    monkeypatch.setattr(
        jarvis_common, "audit_event",
        lambda _client, **kwargs: (statuses.append(kwargs["status"]) or True),
    )
    app.run()
    app.button(key="jarvis_audit_export_prepare").click().run()
    pending = app.session_state["_jarvis_audit_export_pending"]
    assert pending["actor_user_id"] == USER_SESSION["user_id"]
    assert pending["rows"] == _events()
    assert statuses == ["pending"]

    monkeypatch.setattr(streamlit, "download_button", lambda *_args, **_kwargs: True)
    app.run()
    assert "_jarvis_audit_export_pending" not in app.session_state
    assert statuses == ["pending", "success"]
