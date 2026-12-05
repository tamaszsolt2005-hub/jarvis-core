from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]


def test_business_validation_migrations_create_shared_workspace_append_only_storage():
    base = (ROOT / "supabase/migrations/20261206100000_opportunity_business_validation.sql").read_text()
    access = (ROOT / "supabase/migrations/20261206110000_align_business_validation_workspace_access.sql").read_text()
    link = (ROOT / "supabase/migrations/20261206120000_validation_cycle_market_pattern_link.sql").read_text()

    for table in (
        "opportunity_validation_cycles",
        "opportunity_customer_interviews",
        "opportunity_commercial_signals",
        "opportunity_validation_pilots",
    ):
        assert table in base
        assert f"ALTER TABLE public.%I ENABLE ROW LEVEL SECURITY" in base
    assert "TO authenticated USING (true)" in base
    assert "TO authenticated WITH CHECK (true)" in access
    assert "GRANT INSERT ON TABLE public.%I TO authenticated" in access
    assert "REVOKE ALL ON TABLE public.%I FROM PUBLIC, anon, authenticated" in base
    assert "reject_opportunity_validation_evidence_mutation" in base
    assert "RENAME TO opportunity_pilot_proposals" in access
    assert "market_pattern_id uuid" in link
    assert "ALTER COLUMN market_pattern_id SET NOT NULL" in link


def test_business_validation_ui_uses_validators_and_persists_to_supabase():
    ui = (ROOT / "business_validation_dashboard.py").read_text()
    dashboard = (ROOT / "dashboard.py").read_text()

    assert "validate_customer_interview(payload)" in ui
    assert "validate_commercial_signal(payload)" in ui
    assert "evaluate_pilot_gate(payload)" in ui
    assert 'db.table(table).insert(payload).execute()' in ui
    assert "build_business_validation_plan(" in ui
    assert "render_business_validation_tab(" in dashboard
    assert "automatic_score_updates" in (ROOT / "business_validation_engine.py").read_text()
    assert "automatic_approval" in (ROOT / "business_validation_engine.py").read_text()
