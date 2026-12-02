"""One-request Gemini/Google Search smoke test without database writes.

This command verifies the live provider, grounding metadata, dossier validation,
and measured usage. It deliberately does not enqueue jobs, persist research,
touch Supabase, or send communications.
"""
from __future__ import annotations

import argparse
import json
from typing import Any

from company_research_admission import estimate_research_cost_ceiling_microusd
from company_research_config import (
    CompanyResearchRuntimeConfig,
    ProviderCallDiagnosticError,
    TokenBoundedGeminiProvider,
)
from company_research_execution import (
    CompanyResearchProvider,
    execute_company_research,
    make_gemini_actual_cost_extractor,
)


def run_company_research_provider_smoke(
    company_name: str,
    company_domain: str,
    *,
    config: CompanyResearchRuntimeConfig,
    model: str,
    provider: CompanyResearchProvider | None = None,
    client: Any = None,
    market: str = "Hungary",
    acknowledge_variable_search_cost: bool = False,
) -> dict[str, Any]:
    """Make exactly one live provider attempt and return a content-free summary."""
    if not isinstance(config, CompanyResearchRuntimeConfig):
        raise ValueError("A validated company research runtime config is required.")
    config.validate_model(model)

    if (
        config.search_price_microusd_per_thousand_queries > 0
        and not acknowledge_variable_search_cost
    ):
        raise ValueError(
            "Google Search grounding has no provider-side query-count hard limit; "
            "explicit acknowledgement is required before a billable smoke call."
        )

    reserved_ceiling = estimate_research_cost_ceiling_microusd(
        input_price_microusd_per_million_tokens=config.input_price_microusd_per_million_tokens,
        output_price_microusd_per_million_tokens=config.output_price_microusd_per_million_tokens,
        max_input_tokens_per_attempt=config.max_input_tokens_per_attempt,
        max_output_tokens_per_attempt=config.max_output_tokens_per_attempt,
        max_attempts=1,
        search_price_microusd_per_thousand_queries=config.search_price_microusd_per_thousand_queries,
        max_search_queries_per_attempt=config.max_search_queries_per_attempt,
    )
    if reserved_ceiling > config.max_daily_cost_microusd:
        raise ValueError("One-request reservation ceiling exceeds the configured daily budget.")

    if provider is None:
        if client is None:
            from jarvis_common import get_gemini_client
            client = get_gemini_client()
        provider = TokenBoundedGeminiProvider(client=client, model=model, config=config)

    result = execute_company_research(
        {
            "company_name": company_name,
            "company_domain": company_domain,
            "market": market,
        },
        provider=provider,
    )
    usage = result.get("provider_usage")
    if not isinstance(usage, dict):
        raise ValueError("Provider usage metadata is unavailable; cost cannot be settled.")
    actual_cost = make_gemini_actual_cost_extractor(
        input_price_microusd_per_million_tokens=config.input_price_microusd_per_million_tokens,
        output_price_microusd_per_million_tokens=config.output_price_microusd_per_million_tokens,
        search_price_microusd_per_thousand_queries=config.search_price_microusd_per_thousand_queries,
    )(result)
    if actual_cost is None:
        raise ValueError("Provider usage is incomplete; cost cannot be settled.")

    dossier = result["company_dossier"]
    return {
        "status": "provider_smoke_succeeded",
        "company_domain": result["company_domain"],
        "model": model,
        "grounded_source_count": result["grounded_source_count"],
        "accepted_fact_count": result["accepted_fact_count"],
        "pain_hypothesis_count": len(dossier.get("pain_hypotheses") or []),
        "prompt_tokens": usage.get("prompt_tokens"),
        "output_tokens": usage.get("output_tokens"),
        "search_queries": usage.get("search_queries"),
        "actual_cost_microusd": actual_cost,
        "database_writes": 0,
        "provider_attempts": 1,
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("company_name")
    parser.add_argument("company_domain")
    parser.add_argument("--market", default="Hungary")
    parser.add_argument(
        "--acknowledge-variable-search-cost",
        action="store_true",
        help="Acknowledge that Google Search grounding query count is not hard-capped per request.",
    )
    args = parser.parse_args()

    try:
        from jarvis_common import get_model_name

        config = CompanyResearchRuntimeConfig.from_env()
        model = get_model_name()
        result = run_company_research_provider_smoke(
            args.company_name,
            args.company_domain,
            config=config,
            model=model,
            market=args.market,
            acknowledge_variable_search_cost=args.acknowledge_variable_search_cost,
        )
    except ProviderCallDiagnosticError as exc:
        # Safe diagnostics only: never print provider responses, prompts, secrets,
        # exception messages, request IDs, or SDK payloads.
        print(json.dumps({
            "status": "provider_smoke_failed",
            "phase": exc.phase,
            "provider_error_type": exc.original_error_type,
            "http_status": exc.status_code,
        }, ensure_ascii=False, sort_keys=True))
        return 1
    except Exception as exc:
        # Never print provider responses, prompts, secrets, or exception messages.
        print(json.dumps({
            "status": "provider_smoke_failed",
            "phase": "preflight_or_research_pipeline",
            "error_type": type(exc).__name__,
        }, ensure_ascii=False, sort_keys=True))
        return 1

    print(json.dumps(result, ensure_ascii=False, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
