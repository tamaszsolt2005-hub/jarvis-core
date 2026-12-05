"""Per-account provider credentials are resolved from server-side secret prefixes."""
import email_utils


def test_resend_uses_selected_sender_and_account_specific_api_key(monkeypatch):
    captured = {}

    class Response:
        status_code = 200
        def raise_for_status(self):
            return None
        def json(self):
            return {"id": "resend-message"}

    monkeypatch.setattr(email_utils, "EMAIL_DELIVERY_ENABLED", True)
    monkeypatch.setattr(email_utils, "get_enforced_user_supabase", lambda *_a, **_k: None)
    monkeypatch.setattr(
        email_utils, "required_secret",
        lambda name: {
            "EMAIL_ACCOUNT_TWO_API_KEY": "account-two-api-key",
        }[name],
    )
    monkeypatch.setattr(email_utils, "get_secret", lambda *_a, **_k: None)

    def post(_url, **kwargs):
        captured.update(kwargs)
        return Response()

    monkeypatch.setattr(email_utils.requests, "post", post)
    result = email_utils.send_email(
        "recipient@example.test", "Subject", "Body", "operation-1",
        approved=True,
        sender_account={
            "sender_email": "second@example.test",
            "provider": "resend",
            "from_name": "JARVIS Two",
            "secret_prefix": "EMAIL_ACCOUNT_TWO",
        },
    )

    assert result == "resend-message"
    assert captured["headers"]["Authorization"] == "Bearer account-two-api-key"
    assert captured["json"]["from"] == "JARVIS Two <second@example.test>"
    assert captured["json"]["reply_to"] == "second@example.test"


def test_smtp_uses_selected_sender_and_account_specific_password(monkeypatch):
    captured = {}

    class FakeSMTP:
        def __init__(self, host, port, timeout):
            captured["host"] = host
            captured["port"] = port

        def __enter__(self):
            return self

        def __exit__(self, *_args):
            return False

        def ehlo(self):
            pass

        def starttls(self):
            pass

        def login(self, sender, password):
            captured["login"] = (sender, password)

        def send_message(self, message):
            captured["from"] = message["From"]
            return {}

    monkeypatch.setattr(email_utils, "EMAIL_DELIVERY_ENABLED", True)
    monkeypatch.setattr(email_utils, "get_enforced_user_supabase", lambda *_a, **_k: None)
    monkeypatch.setattr(
        email_utils, "required_secret",
        lambda name: {"EMAIL_ACCOUNT_THREE_PASSWORD": "third-account-password"}[name],
    )
    monkeypatch.setattr(email_utils, "get_secret", lambda *_a, **_k: None)
    monkeypatch.setattr(email_utils.smtplib, "SMTP", FakeSMTP)

    email_utils.send_email(
        "recipient@example.test", "Subject", "Body", "operation-2",
        approved=True,
        sender_account={
            "sender_email": "third@example.test",
            "provider": "smtp",
            "from_name": "JARVIS Three",
            "secret_prefix": "EMAIL_ACCOUNT_THREE",
            "smtp_host": "smtp.third.example",
            "smtp_port": 465,
        },
    )

    assert captured["host"] == "smtp.third.example"
    assert captured["port"] == 465
    assert captured["login"] == ("third@example.test", "third-account-password")
    assert captured["from"] == "JARVIS Three <third@example.test>"
