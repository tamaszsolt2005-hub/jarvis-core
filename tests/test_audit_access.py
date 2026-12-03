"""Security and failure-path tests for the authenticated audit viewer."""
from types import SimpleNamespace

import pytest

import audit_access


def _user(*, confirmed=True, user_id="user-1", email="user@example.com"):
    return SimpleNamespace(
        id=user_id,
        email=email,
        email_confirmed_at="confirmed" if confirmed else None,
        confirmed_at=None,
        app_metadata={"arbitrary": "ignored"},
    )


def _session(access="access", refresh="refresh"):
    return SimpleNamespace(access_token=access, refresh_token=refresh)


class FakeAuth:
    def __init__(self, user=None, session=None):
        self.user = user
        self.session = session
        self.signed_out = False
        self.set_session_args = None
        self.login_payload = None

    def sign_in_with_password(self, payload):
        self.login_payload = payload
        return SimpleNamespace(session=self.session)

    def get_user(self, *_args):
        return SimpleNamespace(user=self.user)

    def get_session(self):
        return self.session

    def set_session(self, access, refresh):
        self.set_session_args = (access, refresh)

    def sign_out(self):
        self.signed_out = True


class FakeQuery:
    def __init__(self, data):
        self.data = data
        self.calls = []

    def select(self, value):
        self.calls.append(("select", value))
        return self

    def order(self, *args, **kwargs):
        self.calls.append(("order", args, kwargs))
        return self

    def limit(self, value):
        self.calls.append(("limit", value))
        return self

    def eq(self, *args):
        self.calls.append(("eq", args))
        return self

    def execute(self):
        return SimpleNamespace(data=self.data)


class FakeClient:
    def __init__(self, auth=None, data=None):
        self.auth = auth or FakeAuth()
        self.data = data
        self.query = FakeQuery(data)
        self.rpc_name = None

    def table(self, name):
        assert name == "logs"
        return self.query

    def rpc(self, name):
        self.rpc_name = name
        return SimpleNamespace(execute=lambda: SimpleNamespace(data=self.data))


def _patch_client(monkeypatch, client):
    monkeypatch.setattr(audit_access, "_client", lambda: client)


def test_public_config_uses_publishable_or_anon_and_never_service_role(monkeypatch):
    values = {
        "SUPABASE_URL": "https://example.supabase.co",
        "SUPABASE_PUBLISHABLE_KEY": None,
        "SUPABASE_ANON_KEY": "anon-key",
        "SUPABASE_SERVICE_ROLE_KEY": "service-secret",
        "SUPABASE_KEY": "ambiguous-secret",
    }
    monkeypatch.setattr(audit_access, "get_secret", lambda key: values.get(key))
    assert audit_access._public_supabase_config() == ("https://example.supabase.co", "anon-key")
    values["SUPABASE_PUBLISHABLE_KEY"] = "publishable"
    assert audit_access._public_supabase_config()[1] == "publishable"
    values["SUPABASE_URL"] = None
    with pytest.raises(RuntimeError):
        audit_access._public_supabase_config()


def test_user_verification_requires_confirmed_identity_but_no_role():
    with pytest.raises(PermissionError):
        audit_access._user_from_verified_response(SimpleNamespace(user=None))
    with pytest.raises(PermissionError):
        audit_access._user_from_verified_response(SimpleNamespace(user=_user(confirmed=False)))
    verified = audit_access._user_from_verified_response(SimpleNamespace(user=_user()))
    assert verified.id == "user-1"


def test_sign_in_and_refresh_require_identity_not_application_metadata(monkeypatch):
    auth = FakeAuth(user=_user(), session=_session())
    client = FakeClient(auth)
    _patch_client(monkeypatch, client)

    result = audit_access.sign_in_audit_user(" user@example.com ", "pw")
    assert auth.login_payload == {"email": "user@example.com", "password": "pw"}
    assert result == {
        "access_token": "access",
        "refresh_token": "refresh",
        "user_id": "user-1",
        "email": "user@example.com",
    }

    verified, refreshed = audit_access.verified_audit_user_client(result)
    assert verified is client
    assert auth.set_session_args == ("access", "refresh")
    assert refreshed["user_id"] == "user-1"


def test_sign_in_rejects_missing_credentials_and_unconfirmed_user(monkeypatch):
    auth = FakeAuth(user=_user(confirmed=False), session=_session())
    _patch_client(monkeypatch, FakeClient(auth))
    with pytest.raises(ValueError):
        audit_access.sign_in_audit_user("", "pw")
    with pytest.raises(PermissionError):
        audit_access.sign_in_audit_user("user@example.com", "pw")
    assert auth.signed_out is True


@pytest.mark.parametrize("session", [
    None, [], {}, {"access_token": "a"}, {"refresh_token": "r"},
    {"access_token": "a", "refresh_token": "r"},
])
def test_verified_client_rejects_invalid_session(monkeypatch, session):
    _patch_client(monkeypatch, FakeClient())
    with pytest.raises(PermissionError):
        audit_access.verified_audit_user_client(session)


def test_verified_client_rejects_user_substitution(monkeypatch):
    auth = FakeAuth(user=_user(user_id="different-user"), session=_session())
    _patch_client(monkeypatch, FakeClient(auth))
    with pytest.raises(PermissionError, match="nem egyezik"):
        audit_access.verified_audit_user_client({
            "access_token": "a", "refresh_token": "r", "user_id": "expected-user"
        })


def test_sign_out_is_noop_without_tokens_and_revokes_valid_session(monkeypatch):
    audit_access.sign_out_audit_user(None)
    audit_access.sign_out_audit_user({})
    auth = FakeAuth()
    _patch_client(monkeypatch, FakeClient(auth))
    audit_access.sign_out_audit_user({"access_token": "a", "refresh_token": "r"})
    assert auth.set_session_args == ("a", "r")
    assert auth.signed_out is True


def test_fetch_audit_rows_bounds_limit_and_applies_optional_filters():
    client = FakeClient(data=[{"id": 1}, "malformed", {"id": 2}])
    rows = audit_access.fetch_audit_rows(client, module="email", status="failed", limit=900)
    assert rows == [{"id": 1}, {"id": 2}]
    assert ("limit", 500) in client.query.calls
    assert ("eq", ("module", "email")) in client.query.calls
    assert ("eq", ("status", "failed")) in client.query.calls
    assert client.query.calls[0] == ("select", audit_access.AUDIT_COLUMNS)


def test_fetch_audit_rows_rejects_non_list():
    with pytest.raises(TypeError):
        audit_access.fetch_audit_rows(FakeClient(data={"not": "a list"}))


def test_fetch_audit_page_clamps_size_and_forwards_filters(monkeypatch):
    captured = {}
    monkeypatch.setattr(
        audit_access, "get_audit_events_page",
        lambda client, **kwargs: captured.update({"client": client, **kwargs}) or {"rows": []},
    )
    client = FakeClient()
    result = audit_access.fetch_audit_page(
        client, module="chat", status="failed", operation_id="op-1",
        cursor={"created_at": "2026-01-01", "id": "4"}, page_size=500,
    )
    assert result == {"rows": []}
    assert captured["page_size"] == 100
    assert captured["module"] == "chat"
    assert captured["operation_id"] == "op-1"


def test_verify_integrity_requires_well_formed_result():
    client = FakeClient(data=[{"valid": True}])
    assert audit_access.verify_audit_integrity(client) == {"valid": True}
    assert client.rpc_name == "verify_logs_audit_chain"
    for data in (None, [], ["bad"], {"valid": True}):
        with pytest.raises(RuntimeError):
            audit_access.verify_audit_integrity(FakeClient(data=data))


def test_csv_export_uses_utf8_bom_and_neutralizes_formula_cells():
    payload = audit_access.audit_rows_to_csv([
        {"id": 1, "message": " =HYPERLINK(\"https://evil.test\")", "extra": "ignored"},
        {"id": 2, "message": "+cmd"},
        {"id": 3, "message": "-1"},
        {"id": 4, "message": "@SUM(A1:A2)"},
    ])
    assert payload[:3] == bytes((239, 187, 191))
    decoded = payload.decode("utf-8-sig")
    assert "' =HYPERLINK" in decoded
    assert "'+cmd" in decoded
    assert "'-1" in decoded
    assert "'@SUM" in decoded
    assert "ignored" not in decoded
