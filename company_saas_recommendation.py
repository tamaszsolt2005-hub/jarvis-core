"""Company-specific SaaS recommendation engine.

Combines the complete internal SaaS opportunity catalogue, current company pain/evidence,
and anonymized outcomes from similar prior companies. It deliberately distinguishes
public-market evidence, internal precedent, and actual willingness-to-pay signals.
No provider or database I/O is performed in this module.
"""
from __future__ import annotations

import hashlib
import ipaddress
import json
import re
from typing import Any
from urllib.parse import urlparse

RECOMMENDATION_VERSION = "1.0"
MAX_CANDIDATES = 10000
PROMPT_CANDIDATES = 6
MAX_EVIDENCE_PER_OPTION = 12
SCORE_WEIGHTS = {
    "problem_fit": 0.25,
    "business_value": 0.20,
    "urgency": 0.10,
    "willingness_to_pay": 0.15,
    "feasibility": 0.15,
    "implementation_fit": 0.05,
    "risk": 0.10,
}


def _text(value: Any, limit: int = 1200) -> str:
    return re.sub(r"\s+", " ", str(value or "")).strip()[:limit]


def _public_url(value: Any) -> str | None:
    raw = _text(value, 2048)
    try:
        parsed = urlparse(raw)
        host = (parsed.hostname or "").casefold()
        if parsed.scheme not in {"http", "https"} or not host:
            return None
        if parsed.username or parsed.password or host == "localhost" or host.endswith((".local", ".internal")):
            return None
        if host in {"google.com", "www.google.com"} and parsed.path.startswith("/search"):
            return None
        try:
            address = ipaddress.ip_address(host)
        except ValueError:
            address = None
        if address is not None and not address.is_global:
            return None
        return raw
    except ValueError:
        return None


def _evidence_items(raw: Any, *, limit: int = MAX_EVIDENCE_PER_OPTION) -> list[dict[str, str]]:
    if not isinstance(raw, list):
        return []
    result, seen = [], set()
    for item in raw:
        if not isinstance(item, dict):
            continue
        url = _public_url(item.get("source_url"))
        excerpt = _text(item.get("excerpt") or item.get("claim"), 1000)
        if not url or len(excerpt) < 12:
            continue
        key = (url, excerpt)
        if key in seen:
            continue
        seen.add(key)
        evidence_type = _text(item.get("evidence_type") or "supporting", 30)
        if evidence_type not in {"supporting", "contradicting", "context"}:
            continue
        result.append({
            "source_url": url,
            "excerpt": excerpt,
            "evidence_type": evidence_type,
            "observed_at": _text(item.get("observed_at") or "undated", 80),
            "source_kind": _text(item.get("source_kind") or "company_research", 60),
        })
        if len(result) >= limit:
            break
    return result


def _tokens(value: Any) -> set[str]:
    return {
        token for token in re.findall(r"[a-z0-9áéíóöőúüű]{3,}", _text(value, 4000).casefold())
        if token not in {"the", "and", "for", "with", "from", "that", "this", "egy", "hogy", "van", "ami"}
    }


def _similarity(left: str, right: str) -> float:
    a, b = _tokens(left), _tokens(right)
    return len(a & b) / len(a | b) if a and b else 0.0


def collect_saas_universe(
    *,
    saas_opportunities: list[dict[str, Any]],
    market_patterns: list[dict[str, Any]] | None = None,
    external_catalog: list[dict[str, Any]] | None = None,
    limit: int = MAX_CANDIDATES,
) -> list[dict[str, Any]]:
    """Collect every stored opportunity plus supplied external/catalog candidates.

    No status filter is applied: draft, under-review, shortlisted and rejected records
    remain visible to the engine as historical candidates, with their status preserved.
    """
    if isinstance(limit, bool) or not isinstance(limit, int) or not 1 <= limit <= 10000:
        raise ValueError("limit must be between 1 and 10000")
    patterns = {str(p.get("id")): p for p in (market_patterns or []) if isinstance(p, dict) and p.get("id")}
    rows: dict[str, dict[str, Any]] = {}
    for index, raw in enumerate(saas_opportunities or []):
        if not isinstance(raw, dict):
            continue
        pattern = patterns.get(str(raw.get("market_pattern_id")), {})
        name = _text(raw.get("name") or raw.get("title"), 240)
        summary = _text(raw.get("summary") or raw.get("description"), 900)
        if not name or not summary:
            continue
        key = str(raw.get("id") or hashlib.sha256((name + summary).encode()).hexdigest()[:20])
        rows[key] = {
            "candidate_id": key, "name": name, "summary": summary,
            "origin": "internal_opportunity", "status": _text(raw.get("status") or "unknown", 40),
            "market_pattern_id": _text(raw.get("market_pattern_id"), 80),
            "pattern_title": _text(pattern.get("title"), 240),
            "pattern_description": _text(pattern.get("description"), 1200),
            "source_evidence": _evidence_items(raw.get("evidence") or raw.get("score_evidence")),
        }
    for index, raw in enumerate(external_catalog or []):
        if not isinstance(raw, dict):
            continue
        name, summary = _text(raw.get("name"), 240), _text(raw.get("summary") or raw.get("description"), 1600)
        if not name or not summary:
            continue
        key = _text(raw.get("candidate_id") or raw.get("id") or f"external-{index}", 100)
        rows.setdefault(key, {
            "candidate_id": key, "name": name, "summary": summary,
            "origin": _text(raw.get("origin") or "external_market_catalog", 60),
            "status": _text(raw.get("status") or "discovered", 40),
            "market_pattern_id": "", "pattern_title": "", "pattern_description": "",
            "source_evidence": _evidence_items(raw.get("source_evidence") or raw.get("evidence")),
        })
    return sorted(rows.values(), key=lambda item: (item["origin"], item["name"].casefold()))[:limit]


def rank_saas_universe_for_company(
    *,
    current_company: dict[str, Any],
    current_pains: list[dict[str, Any]],
    saas_universe: list[dict[str, Any]],
    limit: int = PROMPT_CANDIDATES,
) -> list[dict[str, Any]]:
    """Shortlist from the full catalogue deterministically before grounded web research."""
    if isinstance(limit, bool) or not isinstance(limit, int) or not 1 <= limit <= 100:
        raise ValueError("limit must be between 1 and 100")
    problem_text = " ".join(
        _text(item.get("statement"), 600)
        for item in current_pains if isinstance(item, dict)
    )
    company_text = " ".join(
        _text(current_company.get(key), 300)
        for key in ("industry", "company_size", "business_model")
    )
    query = problem_text + " " + company_text
    ranked = []
    for item in saas_universe or []:
        if not isinstance(item, dict):
            continue
        candidate_text = " ".join(
            _text(item.get(key), 800)
            for key in ("name", "summary", "pattern_title", "pattern_description")
        )
        similarity = _similarity(query, candidate_text)
        ranked.append((similarity, str(item.get("candidate_id") or ""), item))
    ranked.sort(key=lambda row: (-row[0], row[1]))
    return [
        {**item, "catalogue_similarity": round(score, 4)}
        for score, _key, item in ranked[:limit]
    ]


def find_similar_company_precedents(
    *,
    current_company: dict[str, Any],
    current_pains: list[dict[str, Any]],
    prior_cases: list[dict[str, Any]],
    minimum_similarity: float = 0.12,
    limit: int = 12,
    include_rejected: bool = False,
) -> list[dict[str, Any]]:
    """Retrieve relevant prior company decisions as anonymized JARVIS business memory."""
    company_text = " ".join([
        _text(current_company.get("industry"), 200),
        _text(current_company.get("company_size"), 100),
        _text(current_company.get("business_model"), 200),
        " ".join(_text(p.get("statement"), 500) for p in current_pains if isinstance(p, dict)),
    ])
    matches = []
    for case in prior_cases or []:
        if not isinstance(case, dict):
            continue
        if (case.get("is_rejected") and not include_rejected) or case.get("privacy_excluded"):
            continue
        prior_text = " ".join([
            _text(case.get("industry"), 200),
            _text(case.get("company_size"), 100),
            _text(case.get("business_model"), 200),
            _text(case.get("pain_summary"), 1000),
        ])
        similarity = _similarity(company_text, prior_text)
        if similarity < minimum_similarity:
            continue
        matches.append({
            "case_id": _text(case.get("case_id") or case.get("id"), 80),
            "similarity": round(similarity, 4),
            "industry": _text(case.get("industry"), 120),
            "pain_summary": _text(case.get("pain_summary"), 500),
            "recommended_saas": _text(case.get("recommended_saas"), 240),
            "decision": _text(case.get("decision") or "unknown", 40),
            "observed_outcome": _text(case.get("observed_outcome") or "unknown", 40),
            "company_lifecycle_stage": _text(case.get("company_lifecycle_stage") or "unknown", 40),
            "evidence_strength": _text(case.get("evidence_strength") or "unknown", 40),
            "price_signal": _text(case.get("price_signal") or "unverified", 40),
        })
    return sorted(matches, key=lambda item: (-item["similarity"], item["case_id"]))[:limit]


def attach_crm_outcomes_to_saas_precedents(
    prior_cases: list[dict[str, Any]],
    outcome_report: dict[str, Any] | None,
) -> list[dict[str, Any]]:
    """Attach only human-recorded terminal CRM outcomes to anonymized prior cases."""
    outcomes = {
        str(row.get("lead_id")): row
        for row in (outcome_report or {}).get("leads", [])
        if isinstance(row, dict) and row.get("lead_id")
    }
    enriched = []
    for case in prior_cases or []:
        if not isinstance(case, dict):
            continue
        outcome = outcomes.get(str(case.get("lead_id") or ""), {})
        label = _text(outcome.get("learning_label"), 30).casefold()
        if outcome.get("conflicting_signals") or label not in {"positive", "negative", "no_response", "engagement"}:
            label = "unknown"
        enriched.append({
            **case,
            "observed_outcome": label,
            "outcome_evidence": (
                "human_recorded_crm_outcome"
                if label in {"positive", "negative"} else "neutral_or_unavailable"
            ),
        })
    return enriched


def build_saas_learning_context(
    similar_company_memory: list[dict[str, Any]],
    confidence_calibration: list[dict[str, Any]] | None = None,
    *,
    min_decision_samples: int = 3,
) -> dict[str, Any]:
    """Summarize prior human decisions/outcomes without turning them into model scores."""
    if isinstance(min_decision_samples, bool) or not isinstance(min_decision_samples, int) or min_decision_samples < 2:
        raise ValueError("min_decision_samples must be an integer >= 2")

    cohorts: dict[str, dict[str, Any]] = {}
    for case in similar_company_memory or []:
        if not isinstance(case, dict):
            continue
        product = _text(case.get("recommended_saas"), 160) or "unspecified"
        key = product.casefold()
        cohort = cohorts.setdefault(key, {
            "recommended_saas": product, "case_count": 0,
            "positive_outcomes": 0, "negative_outcomes": 0,
            "neutral_or_unknown_outcomes": 0,
            "accepted_reviews": 0, "rejected_reviews": 0,
            "verified_pricing_signals": 0,
        })
        cohort["case_count"] += 1
        outcome = _text(case.get("observed_outcome"), 30).casefold()
        if outcome == "positive":
            cohort["positive_outcomes"] += 1
        elif outcome == "negative":
            cohort["negative_outcomes"] += 1
        else:
            cohort["neutral_or_unknown_outcomes"] += 1
        decision = _text(case.get("decision"), 40).casefold()
        if decision in {"approved", "accepted", "shortlisted"}:
            cohort["accepted_reviews"] += 1
        elif decision == "rejected":
            cohort["rejected_reviews"] += 1
        if _text(case.get("price_signal"), 40).casefold() in {
            "price_accepted", "paid_pilot", "paid_customer", "budget_confirmed"
        }:
            cohort["verified_pricing_signals"] += 1

    product_outcomes = []
    for _key, cohort in sorted(cohorts.items()):
        decisions = cohort["positive_outcomes"] + cohort["negative_outcomes"]
        eligible = decisions >= min_decision_samples
        product_outcomes.append({
            **cohort,
            "terminal_outcome_sample_count": decisions,
            "observed_positive_rate": (
                round(cohort["positive_outcomes"] / decisions, 4) if eligible else None
            ),
            "eligible_for_directional_learning": eligible,
            "interpretation": (
                "observed_human_recorded_outcomes_not_causality"
                if eligible else "insufficient_terminal_outcome_sample"
            ),
        })

    calibrated = []
    for row in confidence_calibration or []:
        if not isinstance(row, dict) or not row.get("eligible_for_calibration"):
            continue
        calibrated.append({
            "confidence_bucket": _text(row.get("confidence_bucket"), 20),
            "decision_sample_count": row.get("decision_sample_count", 0),
            "observed_positive_rate": row.get("observed_positive_rate"),
        })

    return {
        "similar_company_outcomes": product_outcomes[:8],
        "research_confidence_calibration": calibrated[:4],
        "minimum_decision_samples": min_decision_samples,
        "interpretation": (
            "Historical observations are directional context only, not causal proof, "
            "purchase probability, target-company willingness-to-pay, or a score adjustment."
        ),
        "automatic_score_updates": False,
    }



def extract_company_saas_validation_signals(
    *,
    recommendations: list[dict[str, Any]],
    reviews: list[dict[str, Any]],
) -> list[dict[str, Any]]:
    """Attach explicit pricing events only to the exact SaaS winner they reviewed."""
    recommendation_by_id = {
        str(item.get("id")): item for item in recommendations
        if isinstance(item, dict) and item.get("id")
    }
    signals = []
    for review in sorted(reviews or [], key=lambda item: str(item.get("created_at") or "")):
        if not isinstance(review, dict):
            continue
        recommendation = recommendation_by_id.get(str(review.get("recommendation_id") or ""))
        if not recommendation:
            continue
        saved = recommendation.get("recommendation")
        if not isinstance(saved, dict):
            continue
        winner_id = str(saved.get("winner_id") or "")
        winner = next(
            (item for item in saved.get("alternatives", [])
             if isinstance(item, dict) and str(item.get("id") or "") == winner_id),
            None,
        )
        if not winner:
            continue
        signal = _text(review.get("pricing_signal") or "unverified", 40)
        if signal not in {
            "unverified", "verbal_interest", "budget_confirmed", "price_accepted",
            "paid_pilot", "paid_customer", "price_rejected",
        }:
            signal = "unverified"
        if signal == "unverified":
            continue
        signals.append({
            "candidate_id": winner_id,
            "name": _text(winner.get("name"), 240),
            "website": _public_url(winner.get("website")),
            "decision": _text(review.get("decision"), 40),
            "pricing_signal": signal,
            "price_amount": review.get("price_amount"),
            "price_currency": _text(review.get("price_currency"), 3),
            "price_period": _text(review.get("price_period"), 40),
            "evidence_summary": _text(review.get("evidence_summary"), 500),
            "created_at": _text(review.get("created_at"), 80),
        })
    return signals[-30:]


def build_company_saas_recommendation_prompt(
    *,
    company: dict[str, Any],
    dossier: dict[str, Any],
    pains: list[dict[str, Any]],
    saas_universe: list[dict[str, Any]],
    similar_company_memory: list[dict[str, Any]],
    company_pricing_validation: list[dict[str, Any]] | None = None,
    jarvis_business_memory: list[dict[str, Any]] | None = None,
    historical_learning_context: dict[str, Any] | None = None,
) -> str:
    """Build a bounded prompt that exposes all retrieved options and evidence."""
    clean_pains = []
    for pain in pains[:3]:
        if isinstance(pain, dict):
            clean_pains.append({
                "id": _text(pain.get("id"), 80),
                "statement": _text(pain.get("statement"), 300),
                "category": _text(pain.get("category"), 80),
                "confidence": pain.get("confidence"),
                "status": _text(pain.get("status"), 40),
                "evidence": [{**proof, "excerpt": proof["excerpt"][:160]} for proof in _evidence_items(pain.get("evidence"), limit=1)],
            })
    facts = dossier.get("facts") if isinstance(dossier.get("facts"), list) else []
    payload = {
        "company": {
            "name": _text(company.get("company_name") or company.get("name"), 240),
            "website": _public_url(company.get("website")),
            "industry": _text(company.get("industry"), 200),
            "size": _text(company.get("company_size"), 100),
            "business_model": _text(company.get("business_model"), 200),
        },
        "company_facts": [
            {
                "fact": _text(item.get("fact"), 120),
                "category": _text(item.get("category"), 80),
                "source_url": _public_url(item.get("source_url")),
            }
            for item in facts[:3] if isinstance(item, dict)
        ],
        "pain_hypotheses": clean_pains,
        "available_saas_universe": [
            {
                "candidate_id": item.get("candidate_id"),
                "name": _text(item.get("name"), 100),
                "summary": _text(item.get("summary"), 160),
                "origin": _text(item.get("origin"), 40),
                "status": _text(item.get("status"), 30),
                "pattern_title": _text(item.get("pattern_title"), 80),
            }
            for item in saas_universe[:PROMPT_CANDIDATES]
        ],
        "similar_company_memory": similar_company_memory[:3],
        "target_company_pricing_validation": (company_pricing_validation or [])[-10:],
        "historical_learning_context": historical_learning_context or {},
        "jarvis_business_memory": [
            {
                "category": _text(item.get("category"), 80),
                "content": _text(item.get("content"), 350),
                "source": _text(item.get("source"), 80),
            }
            for item in (jarvis_business_memory or [])[:3] if isinstance(item, dict)
        ],
    }
    return (
        "You are JARVIS Company-Specific SaaS Recommendation Engine. Compare ALL supplied SaaS "
        "candidates and discover additional existing commercial SaaS products where relevant. "
        "Do not assume the best answer must be a new product: an existing vendor, a combination "
        "of tools, a custom integration, or no purchase may be best. Never claim access to every "
        "SaaS product in existence; use supplied catalogue plus verifiable public-market evidence. "
        "Use prior company cases only as precedent, not proof this company will buy. "
        "Use historical_learning_context only when its minimum sample gate is met; CRM outcomes, "
        "human review decisions and pricing signals are distinct evidence types. They are directional "
        "observations, not causal proof, calibrated purchase probabilities, or permission to change scores. "
        "Use jarvis_business_memory as JARVIS operating preferences, never as evidence about the target company. "
        "Return ONLY valid JSON with schema: {version, company_problem_summary, alternatives:["
        "{id,name,kind,provider,website,problem_fit,business_value,urgency,willingness_to_pay,"
        "feasibility,implementation_fit,risk,price_signal,expected_roi,why_fit,why_not,features,"
        "evidence:[{source_url,excerpt,evidence_type}],counter_evidence:[{source_url,excerpt}],"
        "similar_company_precedents:[case_id],pain_hypothesis_ids:[pain_id],confidence,unknowns,public_pricing_context}], winner_id, winner_rationale,"
        "purchase_hypothesis, validation_plan, no_recommendation_reason}. "
        "kind must be existing_saas, internal_candidate, custom_build, or no_change. Scores are "
        "0..100. Use target_company_pricing_validation only when it matches the same SaaS option; "
        "otherwise set price_signal to unverified and do not claim willingness-to-pay. Put public "
        "vendor pricing only in public_pricing_context. Similar-company lifecycle stages are not "
        "proof that the recommended SaaS was bought. Public pricing is not proof this company will pay. "
        "No made-up source URLs, prices, customers, "
        "or commercial outcomes. Every factual claim needs evidence; identify missing evidence. "
        "If evidence is insufficient, set winner_id null and explain why. "
        "Return 3-8 materially different alternatives when evidence allows. "
        "The most important requirement is to optimize for this company's evidenced needs, not "
        "for JARVIS cross-company product reusability.\n\nINPUT_JSON:\n"
        + json.dumps(payload, ensure_ascii=False, sort_keys=True)
    )


def validate_company_saas_recommendation(
    raw: dict[str, Any],
    *,
    company_pains: list[dict[str, Any]],
    allowed_precedent_ids: set[str] | None = None,
    grounded_source_urls: set[str] | None = None,
    grounded_source_snippets: dict[str, str] | None = None,
    company_pricing_validation: list[dict[str, Any]] | None = None,
) -> dict[str, Any]:
    """Validate model output and compute a comparable score without inventing WTP."""
    if not isinstance(raw, dict) or not isinstance(raw.get("alternatives"), list):
        raise ValueError("recommendation must contain an alternatives list")
    pains_by_id = {
        _text(p.get("id"), 80): _evidence_items(p.get("evidence"), limit=30)
        for p in company_pains if isinstance(p, dict) and p.get("id")
        and _evidence_items(p.get("evidence"), limit=30)
    }
    alternatives, seen = [], set()
    for item in raw["alternatives"][:20]:
        if not isinstance(item, dict):
            continue
        name = _text(item.get("name"), 240)
        option_id = _text(item.get("id") or name, 100)
        if not name or option_id in seen:
            continue
        seen.add(option_id)
        evidence = _evidence_items(item.get("evidence"))
        counter = _evidence_items(item.get("counter_evidence"))
        if grounded_source_urls is not None:
            verified_market_urls = {_public_url(url) for url in grounded_source_urls}
            evidence = [proof for proof in evidence if proof["source_url"] in verified_market_urls]
            counter = [proof for proof in counter if proof["source_url"] in verified_market_urls]
        if grounded_source_snippets is not None:
            def snippet_supported(proof: dict[str, str]) -> bool:
                source_text = _text(grounded_source_snippets.get(proof["source_url"]), 2000)
                shared_tokens = _tokens(proof["excerpt"]) & _tokens(source_text)
                return len(shared_tokens) >= 2
            evidence = [proof for proof in evidence if snippet_supported(proof)]
            counter = [proof for proof in counter if snippet_supported(proof)]
        scores = {}
        for dimension in SCORE_WEIGHTS:
            value = item.get(dimension)
            if isinstance(value, bool) or not isinstance(value, (int, float)) or not 0 <= value <= 100:
                scores[dimension] = None
            else:
                scores[dimension] = float(value)
        # Only an explicit human-recorded pricing event for this same SaaS
        # winner at this target company can populate willingness-to-pay.
        matching_signals = [
            signal for signal in (company_pricing_validation or [])
            if isinstance(signal, dict) and (
                _text(signal.get("candidate_id"), 100) == option_id
                or (
                    _text(signal.get("name"), 240).casefold() == name.casefold()
                    and _text(signal.get("name"), 240)
                )
                or (
                    _public_url(signal.get("website")) is not None
                    and _public_url(signal.get("website")) == _public_url(item.get("website"))
                )
            )
        ]
        latest_signal = matching_signals[-1] if matching_signals else {}
        price_signal = _text(latest_signal.get("pricing_signal") or "unverified", 40)
        wtp_scores = {
            "unverified": None, "verbal_interest": 35.0, "budget_confirmed": 55.0,
            "price_accepted": 75.0, "paid_pilot": 90.0, "paid_customer": 100.0,
            "price_rejected": 0.0,
        }
        scores["willingness_to_pay"] = wtp_scores.get(price_signal, None)
        usable = [key for key, value in scores.items() if value is not None]
        available_weight = sum(SCORE_WEIGHTS[key] for key in usable)
        score = None
        if available_weight >= 0.70 and usable:
            weighted = sum(
                (100 - value if key == "risk" else value) * SCORE_WEIGHTS[key]
                for key, value in scores.items() if value is not None
            )
            score = round(weighted / available_weight, 2)
        precedent_ids = [
            _text(value, 80) for value in (item.get("similar_company_precedents") or [])
            if _text(value, 80) and (
                allowed_precedent_ids is None or _text(value, 80) in allowed_precedent_ids
            )
        ][:12]
        alternatives.append({
            "id": option_id,
            "name": name,
            "kind": _text(item.get("kind") or "existing_saas", 40)
                if _text(item.get("kind") or "existing_saas", 40) in {
                    "existing_saas", "internal_candidate", "custom_build", "no_change"
                } else "existing_saas",
            "provider": _text(item.get("provider"), 160),
            "website": _public_url(item.get("website")) if grounded_source_urls is None or _public_url(item.get("website")) in grounded_source_urls else None,
            "scores": scores,
            "weighted_score": score,
            "price_signal": price_signal,
            "public_pricing_context": _text(item.get("public_pricing_context"), 500),
            "validated_price_amount": latest_signal.get("price_amount"),
            "validated_price_currency": _text(latest_signal.get("price_currency"), 3),
            "validated_price_period": _text(latest_signal.get("price_period"), 40),
            "pricing_evidence_summary": _text(latest_signal.get("evidence_summary"), 500),
            "expected_roi": _text(item.get("expected_roi"), 500),
            "why_fit": _text(item.get("why_fit"), 1200),
            "why_not": _text(item.get("why_not"), 1200),
            "features": [_text(v, 200) for v in item.get("features", [])[:8] if _text(v, 200)]
                if isinstance(item.get("features"), list) else [],
            "evidence": evidence,
            "counter_evidence": counter,
            "similar_company_precedents": precedent_ids,
            "pain_hypothesis_ids": [
                _text(value, 80) for value in (item.get("pain_hypothesis_ids") or [])
                if _text(value, 80) in pains_by_id
            ][:12],
            "confidence": min(1.0, max(0.0, float(item.get("confidence", 0))))
                if isinstance(item.get("confidence"), (int, float)) and not isinstance(item.get("confidence"), bool) else 0.0,
            "unknowns": [_text(v, 300) for v in item.get("unknowns", [])[:8] if _text(v, 300)]
                if isinstance(item.get("unknowns"), list) else [],
        })
    alternatives.sort(key=lambda item: (
        item["weighted_score"] is None,
        -(item["weighted_score"] or 0),
        item["name"].casefold(),
    ))
    winner_id = _text(raw.get("winner_id"), 100) or None
    winner = next((item for item in alternatives if item["id"] == winner_id), None)
    if (
        winner is None or winner["weighted_score"] is None or not winner["evidence"]
        or not winner["pain_hypothesis_ids"]
    ):
        winner_id = None
    return {
        "version": RECOMMENDATION_VERSION,
        "company_problem_summary": _text(raw.get("company_problem_summary"), 2000),
        "alternatives": alternatives,
        "winner_id": winner_id,
        "winner_rationale": _text(raw.get("winner_rationale"), 2000) if winner_id else "",
        "purchase_hypothesis": _text(raw.get("purchase_hypothesis"), 1200),
        "validation_plan": [_text(v, 500) for v in raw.get("validation_plan", [])[:8] if _text(v, 500)]
            if isinstance(raw.get("validation_plan"), list) else [],
        "no_recommendation_reason": _text(raw.get("no_recommendation_reason"), 1200) if not winner_id else "",
        "status": "provisional" if winner_id else "insufficient_evidence",
        "alternatives_count": len(alternatives),
        "evidence_count": sum(len(item["evidence"]) for item in alternatives),
        "memory_precedent_count": len({
            precedent for item in alternatives for precedent in item["similar_company_precedents"]
        }),
    }
