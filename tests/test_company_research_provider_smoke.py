from company_research_config import CompanyResearchRuntimeConfig
from company_research_provider_smoke import run_company_research_provider_smoke


class FakeProvider:
    def __init__(self):
        self.calls = 0

    def research_company(self, *, prompt, heartbeat):
        self.calls += 1
        return {
            "research": {
                "company_facts": [{
                    "category": "business_model",
                    "fact": "Public B2B service provider",
                    "source_url": "https://example.com/about",
                }],
                "decision_maker": {},
                "lead_fit_assessment": {
                    "assessment_version": "1.0",
                    "fit_score": 70,
                    "confidence": 0.6,
                    "rationale": "Public business model evidence.",
                    "recommended_next_step": "Review the public company profile.",
                    "fit_signals": ["B2B service"],
                    "risk_signals": [],
                    "evidence": [{
                        "source_url": "https://example.com/about",
                        "claim": "The company is a public B2B service provider.",
                        "evidence_type": "fact",
                    }],
                },
            },
            "grounded_sources": [{
                "source_url": "https://example.com/about",
                "title": "About",
                "snippet": "Public B2B service provider.",
            }],
            "provider_usage": {
                "prompt_tokens": 100,
                "output_tokens": 50,
                "search_queries": 2,
            },
        }


def make_config(**overrides):
    values = {
        "input_price_microusd_per_million_tokens": 2_000_000,
        "output_price_microusd_per_million_tokens": 4_000_000,
        "pricing_model": "gemini-smoke-test",
        "search_price_microusd_per_thousand_queries": 0,
        "max_daily_cost_microusd": 100_000,
        "max_jobs_per_hour": 1,
        "max_jobs_per_domain_per_day": 1,
        "max_concurrent_jobs": 1,
        "max_search_queries_per_attempt": 0,
        "max_input_tokens_per_attempt": 12000,
        "max_output_tokens_per_attempt": 2048,
        "max_attempts": 1,
    }
    values.update(overrides)
    return CompanyResearchRuntimeConfig(**values)


def test_provider_smoke_returns_sanitized_usage_and_never_persists():
    provider = FakeProvider()
    result = run_company_research_provider_smoke(
        "Example Ltd", "example.com",
        config=make_config(), model="gemini-smoke-test", provider=provider,
    )

    assert result["status"] == "provider_smoke_succeeded"
    assert result["grounded_source_count"] == 1
    assert result["accepted_fact_count"] == 1
    assert result["actual_cost_microusd"] == 400
    assert result["database_writes"] == 0
    assert result["provider_attempts"] == 1
    assert provider.calls == 1
    assert "Public B2B service provider" not in str(result)


def test_provider_smoke_requires_acknowledgement_for_billable_search_variability():
    provider = FakeProvider()
    config = make_config(
        search_price_microusd_per_thousand_queries=1500,
        max_search_queries_per_attempt=2,
    )

    import pytest
    with pytest.raises(ValueError, match="explicit acknowledgement"):
        run_company_research_provider_smoke(
            "Example Ltd", "example.com",
            config=config, model="gemini-smoke-test", provider=provider,
        )

    assert provider.calls == 0


def test_provider_smoke_rejects_reservation_above_daily_budget_before_call():
    provider = FakeProvider()
    config = make_config(max_daily_cost_microusd=1)

    import pytest
    with pytest.raises(ValueError, match="exceeds the configured daily budget"):
        run_company_research_provider_smoke(
            "Example Ltd", "example.com",
            config=config, model="gemini-smoke-test", provider=provider,
        )

    assert provider.calls == 0



def test_token_count_provider_error_exposes_only_safe_phase_and_status():
    import pytest
    from company_research_config import ProviderCallDiagnosticError, TokenBoundedGeminiProvider

    class FailingModels:
        def count_tokens(self, **kwargs):
            error = RuntimeError("sensitive provider message must not escape")
            error.status_code = 429
            raise error

    class FailingModelsWithGenerate(FailingModels):
        def generate_content(self, **kwargs):
            raise AssertionError("generate_content must not run when token counting fails")

    class FakeClient:
        models = FailingModelsWithGenerate()

    provider = TokenBoundedGeminiProvider(
        client=FakeClient(),
        model="gemini-smoke-test",
        config=make_config(),
    )

    with pytest.raises(ProviderCallDiagnosticError) as caught:
        provider.research_company(prompt="safe test prompt", heartbeat=None)

    assert caught.value.phase == "token_count"
    assert caught.value.status_code == 429
    assert caught.value.original_error_type == "RuntimeError"
    assert "sensitive provider message" not in str(caught.value)
