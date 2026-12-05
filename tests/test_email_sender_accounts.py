"""Atomic sender rotation tests; no provider network calls are made."""
import pytest

import email_sender_accounts


class _Rpc:
    def __init__(self, db, name, args):
        self.db, self.name, self.args = db, name, args

    def execute(self):
        self.db.calls.append((self.name, self.args))
        if self.name == "reserve_email_sender":
            if self.db.exhausted:
                raise RuntimeError("email_sender_daily_limits_exhausted")
            return type("Result", (), {"data": [{
                "reservation_id": "reservation-1",
                "sender_account_id": "account-1",
                "sender_email": "sender@example.test",
                "provider": "smtp",
                "from_name": "JARVIS",
                "secret_prefix": "EMAIL_ACCOUNT_ONE",
                "smtp_host": "smtp.example.test",
                "smtp_port": 587,
                "local_day": "2026-12-05",
            }]})()
        return type("Result", (), {"data": None})()


class _DB:
    def __init__(self):
        self.calls = []
        self.exhausted = False

    def rpc(self, name, args):
        return _Rpc(self, name, args)


def _setup(monkeypatch, db):
    monkeypatch.setattr(email_sender_accounts, "EMAIL_DELIVERY_ENABLED", True)
    monkeypatch.setattr(email_sender_accounts, "get_service_supabase", lambda: db)
    monkeypatch.setattr(email_sender_accounts, "_local_day", lambda: "2026-12-05")


def test_rotating_sender_reserves_least_used_account_and_records_success(monkeypatch):
    db = _DB()
    _setup(monkeypatch, db)
    calls = []

    def send(*args, **kwargs):
        calls.append((args, kwargs))
        return "provider-message-1"

    monkeypatch.setattr(email_sender_accounts, "send_email", send)
    sender, message_id = email_sender_accounts.send_with_rotating_sender(
        "recipient@example.test", "Subject", "Body", "operation-1", approved=True
    )

    assert sender == "sender@example.test"
    assert message_id == "provider-message-1"
    assert calls[0][1]["sender_account"]["secret_prefix"] == "EMAIL_ACCOUNT_ONE"
    assert calls[0][1]["approved"] is True
    assert db.calls[0][0] == "reserve_email_sender"
    assert db.calls[1][0] == "complete_email_sender_reservation"
    assert db.calls[1][1]["p_status"] == "sent"


def test_rotating_sender_counts_ambiguous_delivery_as_used_quota(monkeypatch):
    db = _DB()
    _setup(monkeypatch, db)
    monkeypatch.setattr(
        email_sender_accounts, "send_email",
        lambda *_args, **_kwargs: (_ for _ in ()).throw(
            email_sender_accounts.EmailDeliveryOutcomeUnknown("unknown")
        ),
    )

    with pytest.raises(email_sender_accounts.EmailDeliveryOutcomeUnknown):
        email_sender_accounts.send_with_rotating_sender(
            "recipient@example.test", "Subject", "Body", "operation-2", approved=True
        )

    assert db.calls[-1][0] == "complete_email_sender_reservation"
    assert db.calls[-1][1]["p_status"] == "unknown"


def test_rotating_sender_releases_quota_on_known_preflight_failure(monkeypatch):
    db = _DB()
    _setup(monkeypatch, db)
    monkeypatch.setattr(
        email_sender_accounts, "send_email",
        lambda *_args, **_kwargs: (_ for _ in ()).throw(ValueError("invalid configuration")),
    )

    with pytest.raises(ValueError, match="invalid configuration"):
        email_sender_accounts.send_with_rotating_sender(
            "recipient@example.test", "Subject", "Body", "operation-3", approved=True
        )

    assert db.calls[-1][1]["p_status"] == "failed"


def test_rotating_sender_does_not_reserve_when_delivery_is_hard_disabled(monkeypatch):
    db = _DB()
    monkeypatch.setattr(email_sender_accounts, "EMAIL_DELIVERY_ENABLED", False)
    monkeypatch.setattr(
        email_sender_accounts, "get_service_supabase",
        lambda: pytest.fail("No reservation while the hard kill switch is active"),
    )

    with pytest.raises(RuntimeError, match="kódszinten letiltva"):
        email_sender_accounts.send_with_rotating_sender(
            "recipient@example.test", "Subject", "Body", "operation-4", approved=True
        )
