from datetime import datetime, timezone

import pytest

from claim_verification import classify_dossier_claims, verify_claim


NOW = datetime(2026, 12, 2, 12, 0, tzinfo=timezone.utc)


def test_claim_without_source_is_explicitly_insufficient():
    report = verify_claim("The company expanded.", claim_type="fact", source_records=[], now=NOW)
    assert report["status"] == "insufficient_evidence"
    assert report["confidence"] == "not_calibrated"
    assert report["publication_date_status"] == "unknown"


def test_single_grounded_source_is_not_promoted_to_verified_truth():
    report = verify_claim(
        "The company sells industrial sensors.",
        claim_type="fact",
        source_records=[{
            "source_url": "https://example.com/products",
            "title": "Products",
            "snippet": "Industrial sensor product range",
        }],
        company_domain="example.com",
        now=NOW,
    )
    assert report["status"] == "single_source_claim_not_independently_verified"
    assert report["sources"][0]["publisher_type"] == "company_first_party"
    assert report["publication_date_status"] == "unknown"
    assert report["confidence"] == "not_calibrated"


def test_independent_domains_are_counted_but_semantic_truth_is_not_claimed():
    report = verify_claim(
        "The company opened a new plant.",
        claim_type="fact",
        source_records=[
            {"source_url": "https://example.com/news", "snippet": "New plant"},
            {"source_url": "https://industry.test/article", "snippet": "Plant opening"},
        ],
        company_domain="example.com",
        now=NOW,
    )
    assert report["independent_source_domains"] == 2
    assert report["status"] == "corroborated_sources_claim_not_semantically_verified"


def test_explicit_contradiction_fails_closed():
    report = verify_claim(
        "The company is active.",
        claim_type="fact",
        source_records=[{
            "source_url": "https://example.com/status",
            "snippet": "Company ceased trading",
            "evidence_type": "contradicting",
        }],
        now=NOW,
    )
    assert report["status"] == "conflicted"
    assert report["contradiction_status"] == "detected"


def test_pain_hypothesis_and_fit_assessment_are_not_labeled_as_facts():
    result = classify_dossier_claims(
        {
            "facts": [{"fact": "Offers logistics software.", "source_url": "https://example.com/product"}],
            "pain_hypotheses": [{
                "statement": "Manual dispatch may cause delays.",
                "evidence": [{"source_url": "https://example.com/operations"}],
            }],
            "lead_fit_assessment": {
                "rationale": "Potential automation fit.",
                "evidence": [{"source_url": "https://example.com/product"}],
            },
        },
        [
            {"source_url": "https://example.com/product", "snippet": "Logistics software"},
            {"source_url": "https://example.com/operations", "snippet": "Dispatch process"},
        ],
        company_domain="example.com",
        now=NOW,
    )
    assert result["facts"][0]["claim_type"] == "fact"
    assert result["pain_hypotheses"][0]["claim_type"] == "assumption"
    assert result["lead_fit_assessment"]["claim_type"] == "inference"
    assert result["facts"][0]["verification"]["status"] == "single_source_claim_not_independently_verified"


@pytest.mark.parametrize("claim_type", ["opinion", "", None])
def test_unknown_claim_types_are_rejected(claim_type):
    with pytest.raises(ValueError):
        verify_claim("Claim", claim_type=claim_type, source_records=[], now=NOW)


def test_url_only_contradiction_is_reported_but_not_confirmed():
    report = verify_claim(
        "The company is active.",
        claim_type="fact",
        source_records=[{
            "source_url": "https://registry.example/status",
            "evidence_type": "contradicting",
            "snippet": "",
        }],
        now=NOW,
    )
    assert report["status"] == "potential_conflict_content_unavailable"
    assert report["contradiction_status"] == "reported_content_unavailable"


def test_subdomains_of_same_publisher_are_not_independent_sources():
    report = verify_claim(
        "The company expanded.",
        claim_type="fact",
        source_records=[
            {"source_url": "https://www.example.co.uk/news", "snippet": "Expansion"},
            {"source_url": "https://news.example.co.uk/story", "snippet": "New site"},
            {"source_url": "https://industry.example.org/story", "snippet": "Expansion"},
        ],
        now=NOW,
    )
    assert report["independent_source_domains"] == 2


def test_invalid_publication_date_is_not_treated_as_known():
    report = verify_claim(
        "The company expanded.",
        claim_type="fact",
        source_records=[{
            "source_url": "https://example.com/news",
            "snippet": "Expansion",
            "published_at": "yesterday-ish",
        }],
        now=NOW,
    )
    assert report["publication_date_status"] == "unknown"
