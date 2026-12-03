from company_dossier import build_company_dossier, render_company_dossier, stamp_company_dossier


def test_company_dossier_keeps_only_grounded_public_business_facts():
    grounded = {
        "https://www.example.com/products",
        "https://industry.test/news",
        "https://example.com/leadership",
    }
    item = {
        "company_facts": [
            {
                "category": "products_services",
                "fact": "The company manufactures industrial sensors.",
                "source_url": "https://www.example.com/products",
            },
            {
                "category": "growth_signal",
                "fact": "Opened a new regional facility.",
                "source_url": "https://industry.test/news",
            },
            {
                "category": "public_news",
                "fact": "Unsupported claim must be dropped.",
                "source_url": "https://unverified.test/article",
            },
            {
                "category": "private_personal_data",
                "fact": "Not an allowed business fact.",
                "source_url": "https://example.com/about",
            },
            {
                "category": "public_news",
                "fact": "Same-domain but not grounded at this exact URL.",
                "source_url": "https://www.example.com/unverified-page",
            },
        ],
        "decision_maker": {
            "name": "Alex Example",
            "role": "Chief Operating Officer",
            "professional_background": "Leads operations and manufacturing strategy.",
            "source_url": "https://example.com/leadership",
            "email": "private@example.com",
            "phone": "+1-555-0100",
        },
    }

    dossier = build_company_dossier(item, grounded)

    assert len(dossier["facts"]) == 2
    assert dossier["facts"][0]["category"] == "products_services"
    assert dossier["facts"][1]["category"] == "growth_signal"
    assert dossier["decision_maker"] == {
        "name": "Alex Example",
        "role": "Chief Operating Officer",
        "professional_background": "Leads operations and manufacturing strategy.",
        "source_url": "https://example.com/leadership",
    }
    rendered = render_company_dossier(dossier)
    assert "Alex Example" in rendered
    assert "manufactures industrial sensors" in rendered
    assert "unverified.test" not in rendered
    assert "private@example.com" not in rendered
    assert "+1-555-0100" not in rendered


def test_company_dossier_rejects_untrusted_urls_and_unknown_categories():
    dossier = build_company_dossier(
        {
            "company_facts": [
                {"category": "business_model", "fact": "Fact", "source_url": "file:///etc/passwd"},
                {"category": "unknown", "fact": "Fact", "source_url": "https://example.com"},
                {"category": "markets", "fact": "Fact", "source_url": "https://localhost/private"},
                {"category": "markets", "fact": "Fact", "source_url": "http://127.0.0.1/private"},
            ],
            "decision_maker": {
                "name": "Unverified Person",
                "role": "CEO",
                "professional_background": "Unknown",
                "source_url": "https://not-grounded.test/profile",
            },
        },
        {"https://example.com/about"},
    )
    assert dossier == {"facts": [], "decision_maker": {}}
    assert render_company_dossier(dossier) == ""


def test_company_dossier_rendering_is_bounded():
    dossier = {
        "facts": [{
            "category": "operational_process",
            "fact": "A" * 260,
            "source_url": "https://example.com/" + "x" * 100,
        }],
        "decision_maker": {
            "name": "A" * 100,
            "role": "B" * 100,
            "professional_background": "C" * 260,
            "source_url": "https://example.com/leadership",
        },
    }
    assert len(render_company_dossier(dossier, max_chars=180)) <= 180



def test_company_dossier_snapshot_metadata_is_versioned_and_content_addressed():
    dossier = build_company_dossier(
        {"company_facts": [{
            "category": "business_model",
            "fact": "Builds industrial software.",
            "source_url": "https://example.com/about",
        }]},
        {"https://example.com/about"},
    )
    first = stamp_company_dossier(dossier)
    second = stamp_company_dossier(dossier)

    assert first["schema_version"] == 1
    assert first["snapshot_id"] != second["snapshot_id"]
    assert first["researched_at"]
    assert len(first["content_sha256"]) == 64
    assert first["content_sha256"] == second["content_sha256"]
    assert first["facts"] == dossier["facts"]

from datetime import datetime, timedelta, timezone
import pytest
from company_dossier import is_company_dossier_stale


def test_company_dossier_freshness_policy_uses_configurable_age():
    now = datetime(2026, 11, 26, 12, 0, tzinfo=timezone.utc)
    fresh = {"researched_at": (now - timedelta(days=29)).isoformat()}
    expired = {"researched_at": (now - timedelta(days=30)).isoformat()}
    assert is_company_dossier_stale(fresh, now=now) is False
    assert is_company_dossier_stale(expired, now=now) is True
    assert is_company_dossier_stale(fresh, max_age_days=7, now=now) is True


@pytest.mark.parametrize("dossier", [
    {},
    {"researched_at": ""},
    {"researched_at": "not-a-date"},
    {"researched_at": "2026-11-25T12:00:00"},
])
def test_company_dossier_freshness_fails_closed_for_invalid_timestamps(dossier):
    now = datetime(2026, 11, 26, 12, 0, tzinfo=timezone.utc)
    assert is_company_dossier_stale(dossier, now=now) is True


def test_company_dossier_future_timestamp_is_stale():
    now = datetime(2026, 11, 26, 12, 0, tzinfo=timezone.utc)
    future = {"researched_at": (now + timedelta(minutes=1)).isoformat()}
    assert is_company_dossier_stale(future, now=now) is True


@pytest.mark.parametrize("age", [-1, True, 1.5, "30"])
def test_company_dossier_freshness_rejects_invalid_age_configuration(age):
    with pytest.raises(ValueError):
        is_company_dossier_stale({"researched_at": "2026-11-01T00:00:00+00:00"}, max_age_days=age)



def test_company_dossier_keeps_only_exact_grounded_pain_hypotheses():
    source = "https://example.com/operations"
    dossier = build_company_dossier({
        "pain_hypotheses": [
            {
                "statement": "Manual invoice reconciliation may create delays.",
                "category": "finance",
                "confidence": 0.62,
                "source_url": source,
                "excerpt": "Invoices are reconciled manually and can take several days.",
            },
            {
                "statement": "Unsupported problem",
                "category": "finance",
                "confidence": 0.7,
                "source_url": "https://other.example.com/unverified",
                "excerpt": "Unsupported excerpt",
            },
            {
                "statement": "Overconfident problem",
                "category": "finance",
                "confidence": 0.95,
                "source_url": source,
                "excerpt": "Grounded excerpt",
            },
        ]
    }, [{"source_url": source, "snippet": "Invoices are reconciled manually and can take several days."}])

    assert len(dossier["pain_hypotheses"]) == 1
    pain = dossier["pain_hypotheses"][0]
    assert pain["category"] == "finance"
    assert pain["confidence"] == 0.62
    assert pain["evidence"][0]["source_url"] == source
    assert pain["evidence"][0]["excerpt"] == "Invoices are reconciled manually and can take several days."
    first = stamp_company_dossier(dossier)
    assert first["pain_hypotheses"] == dossier["pain_hypotheses"]


def test_company_dossier_exposes_claim_types_and_verification_gaps():
    from company_dossier import build_company_dossier

    source = "https://example.com/products"
    dossier = build_company_dossier(
        {
            "company_facts": [{
                "category": "products_services",
                "fact": "Provides logistics software.",
                "source_url": source,
            }],
            "pain_hypotheses": [{
                "statement": "Manual dispatch may cause delays.",
                "category": "operational_process",
                "confidence": 0.6,
                "source_url": source,
                "excerpt": "Dispatches are coordinated manually.",
            }],
        },
        [{"source_url": source, "title": "Products", "snippet": "Logistics software"}],
        company_domain="example.com",
    )

    assert dossier["facts"][0]["claim_type"] == "fact"
    assert dossier["facts"][0]["verification"]["status"] == "single_source_claim_not_independently_verified"
    assert dossier["facts"][0]["source_title"] == "Products"
    assert dossier["pain_hypotheses"][0]["claim_type"] == "assumption"
    rendered = render_company_dossier(dossier)
    assert "TÉNYJELÖLT" in rendered
    assert "FELTÉTELEZÉS" in rendered
    assert "független megerősítés nélkül" in rendered



def test_company_dossier_drops_pain_hypothesis_when_grounding_has_no_real_snippet():
    source = "https://example.com/operations"
    dossier = build_company_dossier({
        "pain_hypotheses": [{
            "statement": "Manual dispatch may cause delays.",
            "category": "operational_process",
            "confidence": 0.6,
            "source_url": source,
            "excerpt": "This is model-written and must not be treated as a source quote.",
        }]
    }, [{"source_url": source, "title": "Operations", "snippet": ""}])
    assert dossier.get("pain_hypotheses", []) == []


def test_company_dossier_detects_grounded_contradictions_and_independent_sources():
    from company_dossier import build_company_dossier, stamp_company_dossier

    primary = "https://example.com/company"
    independent = "https://industry.example.org/profile"
    contrary = "https://registry.example.net/status"
    dossier = build_company_dossier(
        {"company_facts": [{
            "category": "public_news",
            "fact": "The company is currently operating.",
            "source_url": primary,
            "supporting_source_urls": [independent],
            "contradicting_source_urls": [contrary],
        }]},
        [
            {"source_url": primary, "title": "Company", "snippet": "Current company profile"},
            {"source_url": independent, "title": "Industry profile", "snippet": "Company operations"},
            {"source_url": contrary, "title": "Registry", "snippet": "Company status: dissolved"},
        ],
        company_domain="example.com",
    )

    fact = dossier["facts"][0]
    assert fact["verification"]["status"] == "conflicted"
    assert fact["verification"]["independent_source_domains"] == 3
    assert len(fact["supporting_sources"]) == 2
    assert len(fact["contradicting_sources"]) == 1
    stamped = stamp_company_dossier(dossier)
    assert len(stamped["evidence_records"]) == 3
    assert {item["evidence_type"] for item in stamped["evidence_records"]} == {
        "supporting", "contradicting"
    }



def test_company_dossier_url_guards_cover_edge_cases():
    from company_dossier import _grounding_key, _url

    assert _url("  https://example.com/path  ") == "https://example.com/path"
    assert _url("https://user:pass@example.com/private") is None
    assert _url("https://service.localhost/private") is None
    assert _url("https://printer.local/private") is None
    assert _url("https://192.168.1.10/private") is None
    assert _url("https://[::1]/private") is None
    assert _url("mailto:security@example.com") is None
    assert _url("https://[invalid") is None

    assert _grounding_key("ftp://example.com/page") is None
    assert _grounding_key("https://example.com:443/page") == "https://example.com/page"
    assert _grounding_key("http://example.com:8080/page") == "http://example.com:8080/page"
    assert _grounding_key("https://example.com:invalid/page") is None
