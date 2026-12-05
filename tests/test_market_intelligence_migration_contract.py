from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]


def test_external_market_intelligence_migration_is_shared_read_only_and_service_written():
    sql = (ROOT / "supabase/migrations/20261206100000_external_market_intelligence.sql").read_text(encoding="utf-8")
    assert "market_intelligence_sources" in sql
    assert "market_intelligence_signals" in sql
    assert "market_intelligence_runs" in sql
    assert "ENABLE ROW LEVEL SECURITY" in sql
    assert "FROM PUBLIC, anon, authenticated, service_role" in sql
    assert "TO authenticated" in sql
    assert "TO service_role" in sql
    assert "market_intelligence_watch" in sql
    assert "VALUES ('market_intelligence_watch', false" in sql
    assert "competitor" not in sql.casefold()

    rpc_sql = (ROOT / "supabase/migrations/20261206110000_extend_market_intelligence_automation_rpc.sql").read_text(encoding="utf-8")
    assert "market_intelligence_watch" in rpc_sql
    assert "v_control_count > 6" in rpc_sql
    assert "auth.uid() IS NULL" in rpc_sql

    feed_sql = (ROOT / "supabase/migrations/20261206120000_expand_external_market_intelligence_sources.sql").read_text(encoding="utf-8")
    assert "market_news_industries" in feed_sql
    assert "technology_ai_products" in feed_sql
    assert "regulation_sectoral" in feed_sql

    hu_sql = (ROOT / "supabase/migrations/20261206130000_localize_hungarian_regulation_feed.sql").read_text(encoding="utf-8")
    assert "ceid=HU:hu" in hu_sql


def test_external_market_worker_is_scheduled_but_fail_closed():
    workflow = (ROOT / ".github/workflows/external-market-intelligence.yml").read_text(encoding="utf-8")
    assert 'cron: "0 */6 * * *"' in workflow
    assert "automation_control.py market_intelligence_watch" in workflow
    assert "market_intelligence_worker.py" in workflow
    assert "SUPABASE_SERVICE_ROLE_KEY" in workflow
    assert "workflow_dispatch" not in workflow


def test_external_market_collector_has_fixed_feed_allowlist_and_no_paid_llm_calls():
    source = (ROOT / "market_external_intelligence.py").read_text(encoding="utf-8")
    assert "DEFAULT_FEEDS" in source
    assert "feed_not_allowlisted" in source
    assert "allow_redirects=False" in source
    assert "MAX_FEED_BYTES" in source
    assert "requests.get" in source
    assert "google-genai" not in source
    assert "get_gemini_client" not in source
