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


def send_approved_lead_email(
    draft_id: str,
    *,
    auth_session: dict[str, str] | None = None,
) -> tuple[str, str]:
    """Revalidate a lead draft server-side, then send through the rotating pool.

    The final gate is service-role-only and rechecks approval, approved lead,
    exact recipient authorization/expiry, public source and global suppression.
    The hard provider kill switch in send_with_rotating_sender remains decisive.
    """
    if not isinstance(draft_id, str) or not draft_id.strip():
        raise ValueError("Érvényes e-mail-piszkozat azonosító szükséges.")
    db = get_service_supabase()
    result = db.rpc("get_approved_lead_email_for_delivery", {
        "p_draft_id": draft_id.strip(),
    }).execute()
    rows = result.data or []
    if len(rows) != 1:
        raise RuntimeError("A jóváhagyott e-mail nem ment át a végső jogosultsági ellenőrzésen.")
    draft = rows[0]
    operation_id = f"lead-email:{draft['draft_id']}"
    return send_with_rotating_sender(
        str(draft["recipient_email"]),
        str(draft["subject"]),
        str(draft["body"]),
        operation_id,
        auth_session=auth_session,
        approved=True,
    )
