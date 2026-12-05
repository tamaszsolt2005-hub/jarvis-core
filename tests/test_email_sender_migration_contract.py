from pathlib import Path


def test_multi_sender_migration_keeps_credentials_out_of_database_and_enforces_server_rpc():
    migration = Path(
        "supabase/migrations/20261205100000_multi_sender_email_accounts_and_daily_limits.sql"
    ).read_text(encoding="utf-8")

    assert "public.email_sender_accounts" in migration
    assert "public.email_sender_daily_stats" in migration
    assert "public.email_sender_delivery_events" in migration
    assert "daily_limit integer NOT NULL DEFAULT 30" in migration
    assert "secret_prefix text NOT NULL" in migration
    assert "smtp_password" not in migration.casefold()
    assert "api_key text" not in migration.casefold()
    assert "reserve_email_sender" in migration
    assert "complete_email_sender_reservation" in migration
    assert "auth.role() IS DISTINCT FROM 'service_role'" in migration
    assert "FOR UPDATE OF a SKIP LOCKED" in migration
    assert "sent_count + CASE WHEN p_status IN ('sent','unknown') THEN 1 ELSE 0 END" in migration
    assert "FROM PUBLIC, anon, authenticated" in migration
