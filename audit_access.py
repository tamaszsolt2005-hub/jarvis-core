"""Authenticated audit viewer; all signed-in JARVIS users use the same access model."""
from __future__ import annotations

import csv
import io
from typing import Any

from supabase import Client, create_client

from jarvis_common import get_secret, get_audit_events_page


AUDIT_COLUMNS = (
    "id,created_at,module,action,status,result,error,approved,"
    "recipient,subject,delivery_id,level,message,operation_id,"
    "previous_hash,entry_hash,actor_user_id"
)


def _public_supabase_config() -> tuple[str, str]:
    url = get_secret("SUPABASE_URL")
    key = get_secret("SUPABASE_PUBLISHABLE_KEY") or get_secret("SUPABASE_ANON_KEY")
    if not url or not key:
        raise RuntimeError(
            "Audit belépéshez SUPABASE_URL és SUPABASE_PUBLISHABLE_KEY "
            "(vagy SUPABASE_ANON_KEY) szükséges."
        )
    return url, key


def _client() -> Client:
    url, key = _public_supabase_config()
    return create_client(url, key)


def _user_from_verified_response(response: Any) -> Any:
    user = getattr(response, "user", None)
    if user is None or not getattr(user, "id", None):
        raise PermissionError("A Supabase Auth nem adott vissza ellenőrzött felhasználót.")
    if not (
        getattr(user, "email_confirmed_at", None)
        or getattr(user, "confirmed_at", None)
    ):
        raise PermissionError("A felhasználói e-mail-címet előbb meg kell erősíteni.")
    return user


def sign_in_audit_user(email: str, password: str) -> dict[str, str]:
    """Sign in and verify identity without an application role."""
    normalized_email = str(email or "").strip()
    if not normalized_email or not password:
        raise ValueError("E-mail-cím és jelszó megadása kötelező.")
    client = _client()
    response = client.auth.sign_in_with_password(
        {"email": normalized_email, "password": password}
    )
    auth_session = getattr(response, "session", None)
    access_token = getattr(auth_session, "access_token", None)
    refresh_token = getattr(auth_session, "refresh_token", None)
    if not access_token or not refresh_token:
        raise PermissionError("A Supabase Auth nem adott érvényes munkamenetet.")
    try:
        user = _user_from_verified_response(client.auth.get_user(access_token))
    except Exception:
        try:
            client.auth.sign_out()
        except Exception:
            pass
        raise
    return {
        "access_token": access_token,
        "refresh_token": refresh_token,
        "user_id": str(user.id),
        "email": str(getattr(user, "email", "") or normalized_email),
    }


def verified_audit_user_client(session: dict[str, str]) -> tuple[Client, dict[str, str]]:
    """Refresh and validate the signed-in user before audit reads."""
    if not isinstance(session, dict):
        raise PermissionError("Hiányzó audit munkamenet.")
    access_token = session.get("access_token")
    refresh_token = session.get("refresh_token")
    expected_user_id = session.get("user_id")
    if not access_token or not refresh_token or not expected_user_id:
        raise PermissionError("Hiányos audit munkamenet.")
    client = _client()
    client.auth.set_session(access_token, refresh_token)
    user = _user_from_verified_response(client.auth.get_user())
    if str(user.id) != str(expected_user_id):
        raise PermissionError("Az audit munkamenet felhasználója nem egyezik a hitelesített fiókkal.")
    current = client.auth.get_session()
    refreshed = getattr(current, "access_token", None)
    refreshed_refresh = getattr(current, "refresh_token", None)
    if not refreshed or not refreshed_refresh:
        raise PermissionError("Az audit munkamenet lejárt.")
    return client, {
        "access_token": refreshed,
        "refresh_token": refreshed_refresh,
        "user_id": str(user.id),
        "email": str(getattr(user, "email", "") or ""),
    }


def sign_out_audit_user(session: dict[str, str]) -> None:
    if not isinstance(session, dict):
        return
    access_token = session.get("access_token")
    refresh_token = session.get("refresh_token")
    if not access_token or not refresh_token:
        return
    client = _client()
    client.auth.set_session(access_token, refresh_token)
    client.auth.sign_out()


def fetch_audit_rows(client: Client, *, module: str | None = None,
                     status: str | None = None, limit: int = 250) -> list[dict[str, Any]]:
    bounded_limit = max(1, min(int(limit), 500))
    query = (client.table("logs").select(AUDIT_COLUMNS)
             .order("created_at", desc=True).order("id", desc=True)
             .limit(bounded_limit))
    if module and module != "Összes modul":
        query = query.eq("module", module)
    if status and status != "Összes státusz":
        query = query.eq("status", status)
    rows = query.execute().data or []
    if not isinstance(rows, list):
        raise TypeError("Az auditlekérdezés nem lista eredményt adott.")
    return [row for row in rows if isinstance(row, dict)]


def fetch_audit_page(client: Client, *, module: str | None = None,
                     status: str | None = None, operation_id: str | None = None,
                     cursor: dict[str, str] | None = None,
                     page_size: int = 100) -> dict[str, Any]:
    return get_audit_events_page(
        client, page_size=max(1, min(int(page_size), 100)),
        module=module, status=status, operation_id=operation_id, cursor=cursor,
    )


def verify_audit_integrity(client: Client) -> dict[str, Any]:
    response = client.rpc("verify_logs_audit_chain").execute()
    rows = response.data or []
    if not isinstance(rows, list) or not rows or not isinstance(rows[0], dict):
        raise RuntimeError("Az adatbázis nem adott vissza audit-integritási eredményt.")
    return rows[0]


def audit_rows_to_csv(rows: list[dict[str, Any]]) -> bytes:
    output = io.StringIO(newline="")
    fields = list(AUDIT_COLUMNS.split(","))
    writer = csv.DictWriter(output, fieldnames=fields, extrasaction="ignore")
    writer.writeheader()
    def safe_cell(value: Any) -> Any:
        if isinstance(value, str):
            probe = value.lstrip(" \\t\\r\\n")
            if probe.startswith(("=", "+", "-", "@")):
                return "'" + value
        return value
    for row in rows:
        writer.writerow({key: safe_cell(value) for key, value in row.items()})
    return output.getvalue().encode("utf-8-sig")
