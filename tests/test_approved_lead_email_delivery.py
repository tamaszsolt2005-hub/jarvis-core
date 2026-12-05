"""Final delivery gate tests for lead-approved email drafts."""
import pytest

import email_sender_accounts


class _Result:
    def __init__(self, data):
        self.data = data


class _Rpc:
    def __init__(self, db, name, args):
        self.db, self.name, self.args = db, name, args

    def execute(self):
        self.db.calls.append((self.name, self.args))
        return _Result(self.db.result)


class _DB:
    def __init__(self, result):
        self.result = result
        self.calls = []

    def rpc(self, name, args):
        return _Rpc(self, name, args)


def test_approved_lead_email_runs_final_gate_before_sender_rotation(monkeypatch):
    db = _DB([{
        "draft_id": "draft-123",
        "lead_id": "lead-123",
        "recipient_email": "recipient@example.test",
        "subject": "Subject",
        "body": "A sufficiently long approved email body.",
        "recipient_source_url": "https://example.test/contact",
        "approved_at": "2026-12-05T10:00:00+00:00",
    }])
    monkeypatch.setattr(email_sender_accounts, "get_service_supabase", lambda: db)
    monkeypatch.setattr(
        email_sender_accounts, "send_with_rotating_sender",
        lambda recipient, subject, body, operation_id, **kwargs: (
            recipient, operation_id
        ),
    )

    result = email_sender_accounts.send_approved_lead_email("draft-123")

    assert result == ("recipient@example.test", "lead-email:draft-123")
    assert db.calls == [(
        "get_approved_lead_email_for_delivery",
        {"p_draft_id": "draft-123"},
    )]


def test_approved_lead_email_fails_closed_when_final_gate_returns_no_row(monkeypatch):
    db = _DB([])
    monkeypatch.setattr(email_sender_accounts, "get_service_supabase", lambda: db)
    monkeypatch.setattr(
        email_sender_accounts, "send_with_rotating_sender",
        lambda *_a, **_k: pytest.fail("No delivery without final eligibility result"),
    )

    with pytest.raises(RuntimeError, match="végső jogosultsági ellenőrzés"):
        email_sender_accounts.send_approved_lead_email("draft-123")
