"""Tests for safe lead-linked email draft helpers; no delivery is invoked."""

import pytest
from lead_email_dashboard import (
    _accepted_saas_recommendation_for_lead,
    _email,
    _saas_offer_context,
    _validate_saas_email_draft,
    _safe_public_source,
    _source_facts,
    _split_draft,
)


def test_split_draft_extracts_subject_and_body():
    subject, body = _split_draft("Tárgy: Rövid egyeztetés\n\nTisztelt Partner!\nEgy kérdésem lenne.")
    assert subject == "Rövid egyeztetés"
    assert body.startswith("Tisztelt Partner!")


def test_split_draft_has_safe_fallback_subject():
    subject, body = _split_draft("Tisztelt Partner!\nSzeretnék egyeztetni.")
    assert subject
    assert "Tisztelt Partner" in body


def test_email_validator_rejects_multiple_or_malformed_recipients():
    assert _email("ceo@example.com")
    assert not _email("ceo@example.com,other@example.com")
    assert not _email("not-an-email")


def test_public_source_rejects_local_and_private_urls():
    assert _safe_public_source("https://example.com/leadership")
    assert _safe_public_source("http://127.0.0.1/admin") is None
    assert _safe_public_source("http://localhost/about") is None
    assert _safe_public_source("file:///etc/passwd") is None



def test_source_facts_only_returns_facts_with_safe_public_sources():
    snapshot = {
        "dossier": {
            "facts": [
                {"category": "Vezetőség", "fact": "Nyilvános ügyvezetői adat", "source_url": "https://example.com/team"},
                {"category": "Belső", "fact": "Nem biztonságos forrás", "source_url": "http://127.0.0.1/private"},
                {"category": "Hiányos", "fact": "Forrás nélküli állítás"},
            ]
        }
    }
    facts = _source_facts(snapshot)
    assert len(facts) == 1
    assert facts[0]["category"] == "Vezetőség"
    assert facts[0]["source_url"] == "https://example.com/team"


def test_email_delivery_is_hard_disabled():
    from email_utils import EMAIL_DELIVERY_ENABLED, send_email

    assert EMAIL_DELIVERY_ENABLED is False
    try:
        send_email("person@example.com", "Subject", "Body")
    except RuntimeError as exc:
        assert "letiltva" in str(exc).casefold()
    else:
        raise AssertionError("Outbound email must remain hard-disabled.")



def test_email_to_saas_requires_latest_human_accepted_recommendation():
    recommendations = [{
        "id": "rec-1",
        "lead_id": "lead-1",
        "status": "provisional",
        "created_at": "2026-12-01T10:00:00Z",
        "recommendation": {
            "winner_id": "vendor-1",
            "alternatives": [{
                "id": "vendor-1", "name": "Inventory SaaS",
                "website": "https://vendor.example",
                "why_fit": "Supports the evidenced inventory workflow.",
                "evidence": [{"source_url": "https://vendor.example/features"}],
            }],
        },
    }]
    accepted = _accepted_saas_recommendation_for_lead(
        "lead-1",
        recommendations,
        [{"recommendation_id": "rec-1", "decision": "accepted", "created_at": "2026-12-01T11:00:00Z"}],
    )
    assert accepted is not None
    assert accepted["winner"]["name"] == "Inventory SaaS"


def test_rejected_latest_saas_review_blocks_email_draft_generation():
    recommendations = [{
        "id": "rec-1", "lead_id": "lead-1", "status": "provisional",
        "created_at": "2026-12-01T10:00:00Z",
        "recommendation": {
            "winner_id": "vendor-1",
            "alternatives": [{"id": "vendor-1", "name": "Inventory SaaS"}],
        },
    }]
    reviews = [
        {"recommendation_id": "rec-1", "decision": "accepted", "created_at": "2026-12-01T11:00:00Z"},
        {"recommendation_id": "rec-1", "decision": "rejected", "created_at": "2026-12-01T12:00:00Z"},
    ]
    assert _accepted_saas_recommendation_for_lead("lead-1", recommendations, reviews) is None


def test_email_offer_context_uses_exact_accepted_saas_and_only_validated_price():
    accepted = {
        "winner": {
            "name": "Inventory SaaS",
            "provider": "Vendor",
            "website": "https://vendor.example",
            "why_fit": "Supports the documented inventory reconciliation workflow.",
            "why_not": "Integration details need confirmation.",
            "expected_roi": "Potential time saving, not proven.",
            "public_pricing_context": "Starts at EUR 50/month.",
            "evidence": [{"source_url": "https://vendor.example/features"}],
        },
        "review": {"pricing_signal": "unverified"},
    }
    context = _saas_offer_context(accepted)
    assert "Inventory SaaS" in context
    assert "https://vendor.example/features" in context
    assert "Ügyféloldali fizetési jel: unverified" in context
    assert "elfogadott/teljesített ár" not in context

    accepted["review"] = {
        "pricing_signal": "price_accepted",
        "price_amount": 100,
        "price_currency": "EUR",
        "price_period": "monthly",
        "evidence_summary": "The buyer accepted the monthly price.",
    }
    context = _saas_offer_context(accepted)
    assert "100 EUR / monthly" in context
    assert "buyer accepted" in context



def test_newer_unreviewed_recommendation_blocks_older_accepted_email_offer():
    recommendations = [
        {
            "id": "rec-new", "lead_id": "lead-1", "status": "provisional",
            "created_at": "2026-12-02T10:00:00Z",
            "recommendation": {
                "winner_id": "vendor-new",
                "alternatives": [{"id": "vendor-new", "name": "New SaaS"}],
            },
        },
        {
            "id": "rec-old", "lead_id": "lead-1", "status": "provisional",
            "created_at": "2026-12-01T10:00:00Z",
            "recommendation": {
                "winner_id": "vendor-old",
                "alternatives": [{"id": "vendor-old", "name": "Old SaaS"}],
            },
        },
    ]
    reviews = [{
        "recommendation_id": "rec-old",
        "decision": "accepted",
        "created_at": "2026-12-01T11:00:00Z",
    }]
    assert _accepted_saas_recommendation_for_lead("lead-1", recommendations, reviews) is None



def test_saas_email_must_name_the_accepted_product_and_use_grounded_evidence():
    accepted = {
        "winner": {
            "name": "Inventory SaaS",
            "evidence": [{"source_url": "https://vendor.example/features"}],
        },
        "review": {"pricing_signal": "unverified"},
    }
    _validate_saas_email_draft(
        "Tárgy: Inventory SaaS",
        "Az Inventory SaaS segíthet a dokumentált készlet-egyeztetési folyamatban.",
        accepted,
    )
    with pytest.raises(ValueError):
        _validate_saas_email_draft(
            "Tárgy: Ajánlat",
            "Egy másik termék segíthet a folyamatban.",
            accepted,
        )


def test_saas_email_cannot_invent_price_without_company_validation():
    accepted = {
        "winner": {
            "name": "Inventory SaaS",
            "evidence": [{"source_url": "https://vendor.example/features"}],
        },
        "review": {"pricing_signal": "unverified"},
    }
    with pytest.raises(ValueError):
        _validate_saas_email_draft(
            "Tárgy: Inventory SaaS",
            "Az Inventory SaaS havi 99 EUR összegért elérhető.",
            accepted,
        )


def test_saas_email_requires_grounded_product_evidence():
    accepted = {"winner": {"name": "Inventory SaaS", "evidence": []}, "review": {}}
    with pytest.raises(ValueError):
        _validate_saas_email_draft(
            "Tárgy: Inventory SaaS",
            "Az Inventory SaaS segíthet a készletkezelésben.",
            accepted,
        )



def test_saas_email_price_must_match_exact_company_accepted_amount():
    accepted = {
        "winner": {
            "name": "Inventory SaaS",
            "evidence": [{"source_url": "https://vendor.example/features"}],
        },
        "review": {
            "pricing_signal": "price_accepted",
            "price_amount": 100,
            "price_currency": "EUR",
            "price_period": "monthly",
        },
    }
    _validate_saas_email_draft(
        "Tárgy: Inventory SaaS",
        "Az Inventory SaaS havi 100 EUR összegért érhető el.",
        accepted,
    )
    with pytest.raises(ValueError):
        _validate_saas_email_draft(
            "Tárgy: Inventory SaaS",
            "Az Inventory SaaS havi 99 EUR összegért érhető el.",
            accepted,
        )
