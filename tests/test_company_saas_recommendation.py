import json

import pytest

from company_saas_recommendation import (
    build_company_saas_recommendation_prompt,
    collect_saas_universe,
    find_similar_company_precedents,
    extract_company_saas_validation_signals,
    validate_company_saas_recommendation,
)


def test_saas_universe_includes_all_internal_statuses_and_external_catalogue():
    rows = collect_saas_universe(
        saas_opportunities=[
            {"id": f"idea-{i}", "name": f"Idea {i}", "summary": "Automates workflow", "status": status}
            for i, status in enumerate(("draft", "under_review", "shortlisted", "rejected"))
        ],
        external_catalog=[
            {"id": "vendor-1", "name": "Vendor One", "summary": "Existing workflow SaaS", "website": "https://vendor.example"}
        ],
    )
    assert len(rows) == 5
    assert {row["status"] for row in rows if row["origin"] == "internal_opportunity"} == {
        "draft", "under_review", "shortlisted", "rejected"
    }
    assert any(row["candidate_id"] == "vendor-1" for row in rows)


def test_universe_limit_is_validated():
    with pytest.raises(ValueError):
        collect_saas_universe(saas_opportunities=[], limit=0)


def test_similar_company_memory_is_ranked_and_anonymized():
    matches = find_similar_company_precedents(
        current_company={"industry": "manufacturing", "company_size": "midmarket"},
        current_pains=[{"statement": "manual inventory reconciliation"}],
        prior_cases=[
            {"case_id": "similar", "industry": "manufacturing", "company_size": "midmarket",
             "pain_summary": "manual inventory reconciliation", "recommended_saas": "Inventory workflow",
             "decision": "approved", "observed_outcome": "positive", "price_signal": "paid"},
            {"case_id": "different", "industry": "healthcare", "pain_summary": "clinical scheduling"},
        ],
    )
    assert matches
    assert matches[0]["case_id"] == "similar"
    assert "company_name" not in matches[0]
    assert matches[0]["observed_outcome"] == "positive"


def test_rejected_and_privacy_excluded_precedents_are_never_used():
    matches = find_similar_company_precedents(
        current_company={"industry": "manufacturing"},
        current_pains=[{"statement": "manual inventory reconciliation"}],
        prior_cases=[
            {"case_id": "rejected", "industry": "manufacturing",
             "pain_summary": "manual inventory reconciliation", "is_rejected": True},
            {"case_id": "private", "industry": "manufacturing",
             "pain_summary": "manual inventory reconciliation", "privacy_excluded": True},
        ],
    )
    assert matches == []


def test_prompt_exposes_complete_retrieved_universe_and_memory():
    prompt = build_company_saas_recommendation_prompt(
        company={"company_name": "Example Ltd", "industry": "manufacturing"},
        dossier={"facts": [{"fact": "Uses ERP", "source_url": "https://example.com/erp"}]},
        pains=[{"id": "pain-1", "statement": "Manual inventory", "evidence": [
            {"source_url": "https://example.com/process", "excerpt": "Inventory is reconciled manually every week."}
        ]}],
        saas_universe=[
            {"candidate_id": "idea-1", "name": "Internal idea", "summary": "Automates stock control"},
            {"candidate_id": "vendor-1", "name": "External vendor", "summary": "Existing inventory platform"},
        ],
        similar_company_memory=[{"case_id": "case-1", "recommended_saas": "Inventory platform"}],
        jarvis_business_memory=[{"category": "business_preference", "content": "Prefer existing SaaS integrations before custom development.", "source": "explicit_user_instruction"}],
    )
    assert "Internal idea" in prompt
    assert "External vendor" in prompt
    assert "case-1" in prompt
    assert "Prefer existing SaaS integrations" in prompt
    assert "willingness_to_pay" in prompt


def _recommendation(**overrides):
    alternative = {
        "id": "vendor-1",
        "name": "Inventory SaaS",
        "kind": "existing_saas",
        "provider": "Vendor",
        "website": "https://vendor.example",
        "problem_fit": 90,
        "business_value": 80,
        "urgency": 75,
        "willingness_to_pay": 80,
        "feasibility": 85,
        "implementation_fit": 80,
        "risk": 20,
        "price_signal": "strong",
        "expected_roi": "Potential time saving; needs validation.",
        "why_fit": "Fits the evidenced manual reconciliation process.",
        "why_not": "Integration details are not yet confirmed.",
        "features": ["Inventory sync"],
        "evidence": [{
            "source_url": "https://vendor.example/features",
            "excerpt": "The platform supports inventory reconciliation workflows.",
            "evidence_type": "supporting",
        }],
        "counter_evidence": [],
        "similar_company_precedents": ["case-1"],
        "pain_hypothesis_ids": ["pain-1"],
        "confidence": 0.7,
        "unknowns": ["Actual buyer budget"],
    }
    alternative.update(overrides)
    return {
        "version": "1.0",
        "company_problem_summary": "Manual inventory reconciliation",
        "alternatives": [alternative],
        "winner_id": "vendor-1",
        "winner_rationale": "Best fit to source-backed pain.",
        "purchase_hypothesis": "Budget and buyer need validation.",
        "validation_plan": ["Interview the budget owner."],
        "no_recommendation_reason": "",
    }


def test_recommendation_validates_and_computes_provisional_winner():
    result = validate_company_saas_recommendation(
        _recommendation(),
        company_pains=[{"id": "pain-1", "evidence": [{"source_url": "https://example.com/pain", "excerpt": "Manual inventory reconciliation is documented by the company."}]}],
        allowed_precedent_ids={"case-1"},
    )
    assert result["status"] == "provisional"
    assert result["winner_id"] == "vendor-1"
    assert result["alternatives"][0]["weighted_score"] is not None
    assert result["alternatives"][0]["price_signal"] == "unverified"
    assert result["alternatives"][0]["scores"]["willingness_to_pay"] is None
    assert result["memory_precedent_count"] == 1


def test_wtp_is_never_claimed_from_public_research_or_similar_companies():
    result = validate_company_saas_recommendation(
        _recommendation(willingness_to_pay=95, price_signal="paid"),
        company_pains=[{"id": "pain-1", "evidence": [{"source_url": "https://example.com/pain", "excerpt": "Manual inventory reconciliation is documented by the company."}]}],
    )
    assert result["alternatives"][0]["scores"]["willingness_to_pay"] is None
    assert result["winner_id"] == "vendor-1"
    assert result["status"] == "provisional"


def test_unsupported_winner_without_source_evidence_is_rejected():
    result = validate_company_saas_recommendation(
        _recommendation(evidence=[]),
        company_pains=[],
    )
    assert result["winner_id"] is None
    assert result["status"] == "insufficient_evidence"


def test_unrecognized_prior_case_ids_are_removed():
    result = validate_company_saas_recommendation(
        _recommendation(similar_company_precedents=["invented-case"]),
        company_pains=[],
        allowed_precedent_ids={"real-case"},
    )
    assert result["alternatives"][0]["similar_company_precedents"] == []


def test_invalid_urls_are_dropped_from_model_evidence():
    result = validate_company_saas_recommendation(
        _recommendation(evidence=[{
            "source_url": "javascript:alert(1)", "excerpt": "This must never be treated as evidence."
        }]),
        company_pains=[],
    )
    assert result["winner_id"] is None



def test_model_cannot_use_unverified_vendor_url_as_evidence():
    result = validate_company_saas_recommendation(
        _recommendation(),
        company_pains=[{"id": "pain-1", "evidence": []}],
        allowed_precedent_ids={"case-1"},
        grounded_source_urls={"https://trusted-vendor.example/features"},
    )
    assert result["alternatives"][0]["evidence"] == []
    assert result["winner_id"] is None


def test_winner_requires_link_to_existing_company_pain_hypothesis():
    result = validate_company_saas_recommendation(
        _recommendation(pain_hypothesis_ids=["invented-pain"]),
        company_pains=[{"id": "pain-1", "evidence": []}],
    )
    assert result["alternatives"][0]["pain_hypothesis_ids"] == []
    assert result["winner_id"] is None


def test_full_catalogue_shortlisting_is_stable_and_uses_company_problem_similarity():
    from company_saas_recommendation import rank_saas_universe_for_company

    catalogue = [
        {"candidate_id": "unrelated", "name": "Payroll SaaS", "summary": "Payroll and salary management"},
        {"candidate_id": "matching", "name": "Inventory reconciliation", "summary": "Automates manual inventory reconciliation"},
    ]
    ranked = rank_saas_universe_for_company(
        current_company={"industry": "manufacturing"},
        current_pains=[{"statement": "manual inventory reconciliation"}],
        saas_universe=catalogue,
        limit=2,
    )
    assert ranked[0]["candidate_id"] == "matching"
    assert {item["candidate_id"] for item in ranked} == {"matching", "unrelated"}



def test_private_ip_urls_are_not_accepted_as_grounded_sources():
    result = validate_company_saas_recommendation(
        _recommendation(evidence=[{
            "source_url": "http://192.168.1.1/private",
            "excerpt": "This private address must not be trusted as evidence.",
        }]),
        company_pains=[{"id": "pain-1", "evidence": [
            {"source_url": "https://example.com/pain", "excerpt": "Manual inventory reconciliation is documented by the company."}
        ]}],
    )
    assert result["winner_id"] is None



def test_company_pricing_signal_is_linked_to_the_exact_previous_recommendation_winner():
    signals = extract_company_saas_validation_signals(
        recommendations=[{
            "id": "rec-1",
            "recommendation": {
                "winner_id": "vendor-1",
                "alternatives": [{
                    "id": "vendor-1", "name": "Inventory SaaS",
                    "website": "https://vendor.example",
                }],
            },
        }],
        reviews=[{
            "recommendation_id": "rec-1",
            "pricing_signal": "paid_pilot",
            "price_amount": 100,
            "price_currency": "EUR",
            "price_period": "monthly",
            "evidence_summary": "The company signed and paid for a monthly pilot.",
            "created_at": "2026-12-01T10:00:00Z",
        }],
    )
    assert len(signals) == 1
    assert signals[0]["candidate_id"] == "vendor-1"
    assert signals[0]["pricing_signal"] == "paid_pilot"


def test_exact_company_paid_pilot_signal_populates_wtp_score_without_probability_claim():
    result = validate_company_saas_recommendation(
        _recommendation(),
        company_pains=[{"id": "pain-1", "evidence": [
            {"source_url": "https://example.com/pain", "excerpt": "Manual inventory reconciliation is documented by the company."}
        ]}],
        company_pricing_validation=[{
            "candidate_id": "vendor-1",
            "name": "Inventory SaaS",
            "pricing_signal": "paid_pilot",
            "price_amount": 100,
            "price_currency": "EUR",
            "price_period": "monthly",
            "evidence_summary": "The target company paid for a monthly pilot.",
        }],
    )
    assert result["alternatives"][0]["price_signal"] == "paid_pilot"
    assert result["alternatives"][0]["scores"]["willingness_to_pay"] == 90
    assert result["alternatives"][0]["validated_price_currency"] == "EUR"


def test_similar_company_paid_pilot_does_not_transfer_wtp_to_target_company():
    result = validate_company_saas_recommendation(
        _recommendation(),
        company_pains=[{"id": "pain-1", "evidence": [
            {"source_url": "https://example.com/pain", "excerpt": "Manual inventory reconciliation is documented by the company."}
        ]}],
        company_pricing_validation=[],
    )
    assert result["alternatives"][0]["price_signal"] == "unverified"
    assert result["alternatives"][0]["scores"]["willingness_to_pay"] is None



def test_vendor_evidence_excerpt_must_be_supported_by_grounding_snippet():
    pain = {"id": "pain-1", "evidence": [
        {"source_url": "https://example.com/pain", "excerpt": "Manual inventory reconciliation is documented by the company."}
    ]}
    mismatch = validate_company_saas_recommendation(
        _recommendation(),
        company_pains=[pain],
        grounded_source_urls={"https://vendor.example/features"},
        grounded_source_snippets={"https://vendor.example/features": "A cloud CRM for customer support tickets."},
    )
    assert mismatch["winner_id"] is None
    match = validate_company_saas_recommendation(
        _recommendation(),
        company_pains=[pain],
        grounded_source_urls={"https://vendor.example/features"},
        grounded_source_snippets={"https://vendor.example/features": "The platform supports inventory reconciliation workflows."},
    )
    assert match["winner_id"] == "vendor-1"



def test_later_unverified_review_does_not_erase_a_real_paid_signal():
    signals = extract_company_saas_validation_signals(
        recommendations=[{
            "id": "rec-1",
            "recommendation": {
                "winner_id": "vendor-1",
                "alternatives": [{"id": "vendor-1", "name": "Inventory SaaS"}],
            },
        }],
        reviews=[
            {"recommendation_id": "rec-1", "pricing_signal": "paid_pilot",
             "evidence_summary": "Paid pilot confirmed.", "created_at": "2026-12-01T10:00:00Z"},
            {"recommendation_id": "rec-1", "pricing_signal": "unverified",
             "created_at": "2026-12-01T11:00:00Z"},
        ],
    )
    assert len(signals) == 1
    assert signals[0]["pricing_signal"] == "paid_pilot"



def test_google_search_results_page_is_not_accepted_as_primary_evidence():
    result = validate_company_saas_recommendation(
        _recommendation(evidence=[{
            "source_url": "https://www.google.com/search?q=inventory+saas",
            "excerpt": "The platform supports inventory reconciliation workflows.",
        }]),
        company_pains=[{"id": "pain-1", "evidence": [
            {"source_url": "https://example.com/pain", "excerpt": "Manual inventory reconciliation is documented by the company."}
        ]}],
    )
    assert result["winner_id"] is None
