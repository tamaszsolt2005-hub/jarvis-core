"""Atomic multi-sender selection and conservative daily quota accounting."""
from __future__ import annotations

from datetime import datetime
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

from email_utils import EMAIL_DELIVERY_ENABLED, EmailDeliveryOutcomeUnknown, send_email
from jarvis_common import get_secret, get_service_supabase


def _local_day(now: datetime | None = None) -> str:
    timezone_name = (get_secret("EMAIL_STATS_TIMEZONE", "Europe/Budapest") or "Europe/Budapest").strip()
    try:
        zone = ZoneInfo(timezone_name)
    except ZoneInfoNotFoundError:
        zone = ZoneInfo("UTC")
    current = now or datetime.now().astimezone()
    if current.tzinfo is None:
        raise ValueError("A napi e-mail statisztikához időzónás időpont szükséges.")
    return current.astimezone(zone).date().isoformat()


def send_with_rotating_sender(
    recipient: str,
    subject: str,
    body: str,
    operation_id: str,
    *,
    auth_session: dict[str, str] | None = None,
    approved: bool = False,
) -> tuple[str, str]:
    """Reserve the least-used eligible sender, deliver once, and settle its quota.

    Unknown delivery outcomes consume quota conservatively. Known failures release
    the reservation. The hard delivery kill switch remains authoritative.
    """
    if not EMAIL_DELIVERY_ENABLED:
        raise RuntimeError(
            "Kimenő e-mailküldés kódszinten letiltva; külön biztonsági felülvizsgálat szükséges."
        )
    db = get_service_supabase()
    local_day = _local_day()
    result = db.rpc("reserve_email_sender", {
        "p_local_day": local_day,
        "p_recipient_email": recipient,
        "p_operation_id": operation_id,
    }).execute()
    rows = result.data or []
    if not rows:
        raise RuntimeError("Nincs napi limit alatt álló, aktív feladói e-mail-fiók.")
    account = rows[0]
    reservation_id = account["reservation_id"]
    try:
        message_id = send_email(
            recipient, subject, body, operation_id,
            auth_session=auth_session, approved=approved,
            sender_account=account,
        )
    except EmailDeliveryOutcomeUnknown as exc:
        db.rpc("complete_email_sender_reservation", {
            "p_reservation_id": reservation_id,
            "p_status": "unknown",
            "p_provider_message_id": None,
            "p_error_code": type(exc).__name__,
        }).execute()
        raise
    except Exception as exc:
        db.rpc("complete_email_sender_reservation", {
            "p_reservation_id": reservation_id,
            "p_status": "failed",
            "p_provider_message_id": None,
            "p_error_code": type(exc).__name__,
        }).execute()
        raise
    db.rpc("complete_email_sender_reservation", {
        "p_reservation_id": reservation_id,
        "p_status": "sent",
        "p_provider_message_id": message_id,
        "p_error_code": None,
    }).execute()
    return str(account["sender_email"]), str(message_id or "")
