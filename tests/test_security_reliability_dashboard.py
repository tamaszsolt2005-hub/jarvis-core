from security_reliability_dashboard import build_security_configuration


def test_security_configuration_reports_presence_only_and_never_secret_values(monkeypatch):
    import security_reliability_dashboard as page

    values = {
        "SUPABASE_URL": "https://private-project.supabase.co",
        "SUPABASE_PUBLISHABLE_KEY": "public-placeholder",
        "SUPABASE_ANON_KEY": None,
        "SUPABASE_SERVICE_ROLE_KEY": "never-display-this-secret",
        "SUPABASE_KEY": None,
        "GEMINI_API_KEY": "never-display-this-gemini-secret",
    }
    monkeypatch.setattr(page, "get_secret", lambda name: values.get(name))
    rows = build_security_configuration(True, "admin")
    assert all(row["ok"] for row in rows)
    rendered = repr(rows)
    assert "never-display-this-secret" not in rendered
    assert "never-display-this-gemini-secret" not in rendered
    assert "private-project" not in rendered


def test_security_configuration_flags_legacy_mode_and_unlocked_email(monkeypatch):
    import security_reliability_dashboard as page

    monkeypatch.setattr(page, "get_secret", lambda _name: None)
    monkeypatch.setattr(page, "EMAIL_DELIVERY_ENABLED", True)
    rows = build_security_configuration(False, "operator")
    by_name = {row["control"]: row for row in rows}
    assert by_name["Egyéni Supabase Auth"]["ok"] is False
    assert by_name["Kimenő e-mail biztonsági zár"]["ok"] is False
    assert by_name["Aktuális szerepkör"]["ok"] is False
