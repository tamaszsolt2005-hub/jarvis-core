"""Unit tests for first-party Opportunity customer-validation rules."""
from __future__ import annotations

import pytest

from opportunity_customer_validation import (
    CustomerValidationError,
    evaluate_pilot_gate,
    validate_commercial_signal,
    validate_customer_interview,
)


def _interview(**overrides):
    payload = {
        "validation_cycle_id": "cycle-1",
        "company_id": "lead-1",
        "occurred_on": "2026-11-30",
        "participant_role": "Finance operations lead",
        "problem_summary": "Invoice reconciliation is manual and repetitive.",
        "recent_example": "Last week the team spent two days reconciling duplicate invoices.",
        "frequency": "Weekly",
        "impact_summary": "Approximately 16 staff hours per week.",
        "workaround": "Spreadsheet and manual email checks.",
        "contradicting_evidence": "",
        "consent_status": "notes_only",
    }
    payload.update(overrides)
    return payload


def _commercial(**overrides):
    payload = {
        "validation_cycle_id": "cycle-1",
        "company_id": "lead-1",
        "offer_description": "Invoice reconciliation workflow pilot",
        "wtp_tier": "W2",
        "budget_status": "unknown",
        "evidence_summary": "Buyer reacted positively to the quoted monthly price.",
        "amount": "250.00",
        "currency": "EUR",
        "billing_period": "monthly",
        "price_reaction": "positive",
    }
    payload.update(overrides)
    return payload


def _pilot(**overrides):
    payload = {
        "validation_cycle_id": "cycle-1",
        "company_id": "lead-1",
        "scope": "One invoice reconciliation workflow for one finance team.",
        "exclusions": "No ERP write access and no automated payments.",
        "customer_owner_role": "Finance operations lead",
        "stop_conditions": "Stop if reconciliation error rate increases.",
        "starts_on": "2026-12-01",
        "ends_on": "2027-01-15",
        "commercial_type": "paid",
        "amount": "1200.00",
        "currency": "EUR",
        "internal_approved": True,
        "customer_approved": True,
        "kpis": [{
            "name": "Reconciliation time",
            "baseline": "16 staff hours/week",
            "target": "8 staff hours/week",
            "measurement_method": "Time log comparison",
        }],
    }
    payload.update(overrides)
    return payload


def test_interview_normalizes_anonymized_first_party_notes():
    result = validate_customer_interview(_interview())
    assert result["company_id"] == "lead-1"
    assert result["consent_status"] == "notes_only"
    assert result["recording_stored"] is False


@pytest.mark.parametrize("field", ["problem_summary", "recent_example", "workaround"])
def test_interview_requires_concrete_problem_evidence(field):
    with pytest.raises(CustomerValidationError, match=f"{field}_required"):
        validate_customer_interview(_interview(**{field: "  "}))


def test_interview_rejects_recording_without_explicit_consent():
    with pytest.raises(CustomerValidationError, match="recording_requires_explicit_consent"):
        validate_customer_interview(_interview(recording_stored=True))


def test_interview_rejects_invalid_date():
    for value in ("yesterday", "2026-11-30-extra", "2026-11-30T12:00:00"):
        with pytest.raises(CustomerValidationError, match="occurred_on_must_be_iso_date"):
            validate_customer_interview(_interview(occurred_on=value))


def test_interview_requires_boolean_recording_flag():
    with pytest.raises(CustomerValidationError, match="recording_stored_must_be_boolean"):
        validate_customer_interview(_interview(
            consent_status="explicit_recording", recording_stored="false"
        ))


def test_w2_requires_concrete_price_and_reaction():
    result = validate_commercial_signal(_commercial())
    assert result["wtp_tier"] == "W2"
    assert result["amount"] == "250.00"
    with pytest.raises(CustomerValidationError, match="price_reaction_required"):
        validate_commercial_signal(_commercial(price_reaction=None))


def test_w3_requires_budget_and_procurement_path():
    payload = _commercial(wtp_tier="W3", budget_status="unknown", procurement_step="")
    with pytest.raises(CustomerValidationError, match="w3_requires_budget_signal"):
        validate_commercial_signal(payload)
    payload.update(budget_status="planned", procurement_step="Budget review in December")
    assert validate_commercial_signal(payload)["wtp_tier"] == "W3"


def test_w4_and_w5_require_written_commercial_proof():
    w4 = _commercial(wtp_tier="W4", written_evidence_ref="")
    with pytest.raises(CustomerValidationError, match="w4_requires_written_intent_evidence"):
        validate_commercial_signal(w4)
    w5 = _commercial(
        wtp_tier="W5", written_evidence_ref="order:123", payment_reference=""
    )
    with pytest.raises(CustomerValidationError, match="w5_requires_payment_evidence"):
        validate_commercial_signal(w5)
    w5["payment_reference"] = "payment:verified-123"
    assert validate_commercial_signal(w5)["wtp_tier"] == "W5"


def test_commercial_signal_rejects_invalid_currency_and_negative_amount():
    with pytest.raises(CustomerValidationError, match="currency_must_be_iso_4217_code"):
        validate_commercial_signal(_commercial(currency="EURO"))
    for amount in ("-1", "0.001", "0.004"):
        with pytest.raises(CustomerValidationError, match="amount_must_be_positive_number"):
            validate_commercial_signal(_commercial(amount=amount))


def test_pilot_gate_requires_kpis_dates_and_both_approvals():
    result = evaluate_pilot_gate(_pilot())
    assert result == {"ready": True, "blockers": []}
    blocked = evaluate_pilot_gate(_pilot(customer_approved=False, kpis=[]))
    assert blocked["ready"] is False
    assert "customer_written_approval_required" in blocked["blockers"]
    assert "pilot_requires_one_to_three_kpis" in blocked["blockers"]


def test_pilot_gate_rejects_freeform_invalid_date_range_and_unpriced_paid_pilot():
    result = evaluate_pilot_gate(_pilot(
        starts_on="2027-01-15",
        ends_on="2027-01-01",
        amount="0",
    ))
    assert result["ready"] is False
    assert "pilot_end_must_follow_start" in result["blockers"]
    assert "paid_pilot_requires_amount_and_currency" in result["blockers"]


def test_pilot_gate_rejects_more_than_three_kpis():
    kpis = _pilot()["kpis"] * 4
    result = evaluate_pilot_gate(_pilot(kpis=kpis))
    assert "pilot_requires_one_to_three_kpis" in result["blockers"]
