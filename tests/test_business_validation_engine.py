from business_validation_engine import build_business_validation_plan


def _interview(company_id):
    return {
        "validation_cycle_id": "cycle-1",
        "company_id": company_id,
        "occurred_on": "2026-12-01",
        "participant_role": "Operations lead",
        "problem_summary": "Manual reconciliation creates repeated delays.",
        "recent_example": "Last week the team spent six hours resolving mismatches.",
        "frequency": "Weekly",
        "impact_summary": "Six staff hours each week.",
        "workaround": "Spreadsheet and manual checks.",
        "consent_status": "notes_only",
    }


def _commercial(tier="W2"):
    payload = {
        "validation_cycle_id": "cycle-1",
        "company_id": "company-1",
        "offer_description": "Workflow automation subscription",
        "wtp_tier": tier,
        "budget_status": "unknown",
        "evidence_summary": "Buyer reacted positively to the quoted price.",
        "amount": "99.00",
        "currency": "EUR",
        "billing_period": "monthly",
        "price_reaction": "positive",
    }
    if tier == "W3":
        payload.update(budget_status="planned", procurement_step="Budget review")
    if tier == "W4":
        payload.update(written_evidence_ref="document:loi-1")
    if tier == "W5":
        payload.update(written_evidence_ref="order:1", payment_reference="payment:1")
    return payload


def test_validation_plan_identifies_missing_customer_and_commercial_proof():
    result = build_business_validation_plan(
        opportunity={"id": "opp-1", "market_pattern_id": "pattern-1"},
        market_pattern={"id": "pattern-1"},
        company_pains=[{"company_id": "company-1", "evidence": [{"source_url": "https://example.com"}]}],
    )
    assert result["status"] == "not_started"
    assert "insufficient_customer_interviews" in result["blockers"]
    assert "no_concrete_price_reaction" in result["blockers"]
    assert result["automatic_score_updates"] is False


def test_validation_plan_uses_interview_sample_and_wtp_strength():
    interviews = [_interview(f"company-{i}") for i in range(1, 6)]
    signals = [_commercial("W3")]
    result = build_business_validation_plan(
        opportunity={"id": "opp-1", "market_pattern_id": "pattern-1"},
        market_pattern={"id": "pattern-1"},
        company_pains=[
            {"company_id": f"company-{i}", "evidence": [{"source_url": f"https://example.com/{i}"}]}
            for i in range(1, 4)
        ],
        interviews=interviews,
        commercial_signals=signals,
    )
    assert result["counts"]["valid_interviews"] == 5
    assert result["counts"]["interviewed_companies"] == 5
    assert result["counts"]["strongest_wtp_tier"] == "W3"
    assert "written_purchase_intent_missing" in result["blockers"]


def test_validation_plan_rejects_mismatched_opportunity_pattern():
    import pytest
    with pytest.raises(ValueError, match="opportunity_pattern_mismatch"):
        build_business_validation_plan(
            opportunity={"id": "opp-1", "market_pattern_id": "other"},
            market_pattern={"id": "pattern-1"},
            company_pains=[],
        )


def test_validation_plan_counts_invalid_interviews_without_treating_them_as_proof():
    result = build_business_validation_plan(
        opportunity={"id": "opp-1", "market_pattern_id": "pattern-1"},
        market_pattern={"id": "pattern-1"},
        company_pains=[],
        interviews=[{"company_id": "x"}],
        commercial_signals=[{"wtp_tier": "W5"}],
    )
    assert result["counts"]["invalid_interviews"] == 1
    assert result["counts"]["invalid_commercial_signals"] == 1
    assert result["counts"]["valid_interviews"] == 0

def test_validation_plan_surfaces_contradictions_and_requires_a_fully_approved_pilot():
    interviews = [_interview(f"company-{i}") for i in range(1, 6)]
    interviews[0]["contradicting_evidence"] = "The issue occurs only once per year."
    pilot = {
        "validation_cycle_id": "cycle-1",
        "company_id": "company-1",
        "scope": "Automate invoice reconciliation for one team.",
        "exclusions": "No ERP migration.",
        "customer_owner_role": "Finance lead",
        "stop_conditions": "Stop if reconciliation errors increase.",
        "starts_on": "2026-12-10",
        "ends_on": "2027-01-10",
        "commercial_type": "paid",
        "amount": "500",
        "currency": "EUR",
        "kpis": [{"name": "Processing time", "baseline": "6 hours", "target": "2 hours", "measurement_method": "Time logs"}],
        "internal_approved": True,
        "customer_approved": True,
    }
    result = build_business_validation_plan(
        opportunity={"id": "opp-1", "market_pattern_id": "pattern-1"},
        market_pattern={"id": "pattern-1"},
        company_pains=[
            {"company_id": f"company-{i}", "evidence": [{"source_url": f"https://example.com/{i}"}]}
            for i in range(1, 4)
        ],
        interviews=interviews,
        commercial_signals=[_commercial("W5")],
        pilot_records=[pilot],
    )
    assert "contradictory_customer_evidence" in result["blockers"]
    assert "pilot_not_ready" not in result["blockers"]
    assert result["automatic_approval"] is False
    assert result["automatic_score_updates"] is False
