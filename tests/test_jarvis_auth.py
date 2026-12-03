from types import SimpleNamespace

import pytest

import jarvis_auth


class FakeAuth:
    def __init__(self, user=None, session=None):
        self.user = user
        self.session = session
        self.signed_out = False
        self.set_session_args = None
        self.sign_in_args = None

    def sign_in_with_password(self, payload):
        self.sign_in_args = payload
        return SimpleNamespace(session=self.session)

    def get_user(self, *_args):
        return SimpleNamespace(user=self.user)

    def get_session(self):
        return self.session

    def set_session(self, access_token, refresh_token):
        self.set_session_args = (access_token, refresh_token)

    def sign_out(self):
        self.signed_out = True


class FakeClient:
    def __init__(self, auth):
        self.auth = auth


def user(*, confirmed=True, user_id="user-1"):
    return SimpleNamespace(
        id=user_id,
        email="user@example.com",
        email_confirmed_at="2026-01-01T00:00:00Z" if confirmed else None,
        confirmed_at=None,
    )


def session():
    return SimpleNamespace(access_token="access-token", refresh_token="refresh-token")


def test_public_config_never_falls_back_to_service_role(monkeypatch):
    values = {
        "SUPABASE_URL": "https://project.supabase.co",
        "SUPABASE_SERVICE_ROLE_KEY": "must-not-be-used",
        "SUPABASE_KEY": "ambiguous-secret",
        "SUPABASE_PUBLISHABLE_KEY": None,
        "SUPABASE_ANON_KEY": None,
    }
    monkeypatch.setattr(jarvis_auth, "get_secret", lambda name: values.get(name))
    with pytest.raises(RuntimeError):
        jarvis_auth.public_supabase_config()


def test_public_config_accepts_publishable_or_legacy_anon(monkeypatch):
    values = {
        "SUPABASE_URL": "https://project.supabase.co",
        "SUPABASE_PUBLISHABLE_KEY": "publishable",
        "SUPABASE_ANON_KEY": "anon",
    }
    monkeypatch.setattr(jarvis_auth, "get_secret", lambda name: values.get(name))
    assert jarvis_auth.public_supabase_config() == ("https://project.supabase.co", "publishable")
    values["SUPABASE_PUBLISHABLE_KEY"] = None
    assert jarvis_auth.public_supabase_config()[1] == "anon"


def test_sign_in_requires_only_verified_user_identity():
    auth = FakeAuth(user=user(), session=session())
    client = FakeClient(auth)
    result = jarvis_auth.sign_in_user(
        " user@example.com ", "password", client_factory=lambda: client
    )
    assert result == {
        "access_token": "access-token",
        "refresh_token": "refresh-token",
        "user_id": "user-1",
        "email": "user@example.com",
    }
    assert auth.sign_in_args == {"email": "user@example.com", "password": "password"}


def test_sign_in_does_not_read_or_require_application_metadata():
    auth = FakeAuth(
        user=SimpleNamespace(
            id="user-1", email="user@example.com",
            email_confirmed_at="confirmed", confirmed_at=None,
            app_metadata={"arbitrary": "ignored"},
            user_metadata={"arbitrary": "ignored"},
        ),
        session=session(),
    )
    result = jarvis_auth.sign_in_user(
        "user@example.com", "password", client_factory=lambda: FakeClient(auth)
    )
    assert "role" not in result


def test_sign_in_rejects_unconfirmed_email():
    auth = FakeAuth(user=user(confirmed=False), session=session())
    client = FakeClient(auth)
    with pytest.raises(PermissionError, match="confirmed"):
        jarvis_auth.sign_in_user(
            "user@example.com", "password", client_factory=lambda: client
        )
    assert auth.signed_out is True


def test_verified_session_refreshes_and_rechecks_user_identity():
    auth = FakeAuth(user=user(), session=session())
    client = FakeClient(auth)
    verified, refreshed = jarvis_auth.verified_user_client(
        {
            "access_token": "old-access",
            "refresh_token": "old-refresh",
            "user_id": "user-1",
            "legacy_claim": "ignored",
        },
        client_factory=lambda: client,
    )
    assert verified is client
    assert auth.set_session_args == ("old-access", "old-refresh")
    assert refreshed == {
        "access_token": "access-token",
        "refresh_token": "refresh-token",
        "user_id": "user-1",
        "email": "user@example.com",
    }


def test_verified_session_rejects_user_id_mismatch():
    auth = FakeAuth(user=user(user_id="different-user"), session=session())
    with pytest.raises(PermissionError, match="does not match"):
        jarvis_auth.verified_user_client(
            {"access_token": "a", "refresh_token": "r", "user_id": "expected"},
            client_factory=lambda: FakeClient(auth),
        )


def test_sign_in_rejects_missing_credentials():
    with pytest.raises(ValueError):
        jarvis_auth.sign_in_user("", "password")
    with pytest.raises(ValueError):
        jarvis_auth.sign_in_user("user@example.com", "")


def test_create_user_client_uses_only_public_supabase_key(monkeypatch):
    calls = []
    monkeypatch.setattr(
        jarvis_auth, "public_supabase_config",
        lambda: ("https://project.supabase.co", "publishable-key"),
    )
    monkeypatch.setattr(
        jarvis_auth, "create_client",
        lambda url, key: (calls.append((url, key)) or "public-client"),
    )
    assert jarvis_auth.create_user_client() == "public-client"
    assert calls == [("https://project.supabase.co", "publishable-key")]


def test_verified_user_rejects_missing_user():
    with pytest.raises(PermissionError):
        jarvis_auth._verified_user(SimpleNamespace(user=None))


def test_sign_in_rejects_missing_auth_session():
    client = FakeClient(FakeAuth(user=user(), session=None))
    with pytest.raises(PermissionError):
        jarvis_auth.sign_in_user(
            "user@example.com", "password", client_factory=lambda: client
        )


def test_sign_in_revokes_session_when_verified_user_lookup_fails():
    auth = FakeAuth(user=None, session=session())
    with pytest.raises(PermissionError):
        jarvis_auth.sign_in_user(
            "user@example.com", "password", client_factory=lambda: FakeClient(auth)
        )
    assert auth.signed_out is True


@pytest.mark.parametrize(
    "value",
    [
        None,
        {},
        {"access_token": "access", "refresh_token": "refresh"},
        {"user_id": "user-1", "refresh_token": "refresh"},
    ],
)
def test_verified_user_client_rejects_missing_or_incomplete_session(value):
    with pytest.raises(PermissionError):
        jarvis_auth.verified_user_client(value)


def test_sign_out_user_is_noop_for_missing_session():
    jarvis_auth.sign_out_user(None)
    jarvis_auth.sign_out_user({})
    jarvis_auth.sign_out_user({"access_token": "only-access"})


def test_sign_out_user_revokes_verified_session():
    auth = FakeAuth(user=user(), session=session())
    client = FakeClient(auth)
    jarvis_auth.sign_out_user(
        {"access_token": "access", "refresh_token": "refresh"},
        client_factory=lambda: client,
    )
    assert auth.set_session_args == ("access", "refresh")
    assert auth.signed_out is True


def test_verified_session_rejects_unconfirmed_user_even_with_valid_session_tokens():
    auth = FakeAuth(user=user(confirmed=False), session=session())
    with pytest.raises(PermissionError, match="confirmed"):
        jarvis_auth.verified_user_client(
            {"access_token": "access", "refresh_token": "refresh", "user_id": "user-1"},
            client_factory=lambda: FakeClient(auth),
        )
