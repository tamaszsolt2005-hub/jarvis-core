"""Evidence-led business validation orchestration for JARVIS opportunities.

This module turns existing Opportunity Engine evidence and first-party customer
signals into a deterministic next-step plan. It does not claim market validation,
invent demand, call providers, persist data, or mutate opportunity scores.
"""
from __future__ import annotations

from typing import Any

from opportunity_customer_validation import (
    CustomerValidationError,
    validate_commercial_signal,
    validate_customer_interview,
    evaluate_pilot_gate,
)

VALIDATION_STAGES = (
    "problem_discovery",
    "problem_frequency",
    "business_impact",
    "solution_fit",
    "willingness_to_pay",
    "pilot",
    "outcome_review",
)
WTP_RANK = {"W0": 0, "W1": 1, "W2": 2, "W3": 3, "W4": 4, "W5": 5}


def _text(value: Any, limit: int = 1200) -> str:
    return str(value or "").strip()[:limit]


def build_business_validation_plan(
    *,
    opportunity: dict[str, Any],
    market_pattern: dict[str, Any],
    company_pains: list[dict[str, Any]],
    interviews: list[dict[str, Any]] | None = None,
    commercial_signals: list[dict[str, Any]] | None = None,
    pilot_records: list[dict[str, Any]] | None = None,
    minimum_interviews: int = 5,
    minimum_distinct_companies: int = 3,
) -> dict[str, Any]:
    """Build an evidence-aware validation plan from existing and first-party data."""
    if not isinstance(opportunity, dict) or not _text(opportunity.get("id"), 80):
        raise ValueError("opportunity_id_required")
    if not isinstance(market_pattern, dict) or not _text(market_pattern.get("id"), 80):
        raise ValueError("market_pattern_id_required")
    if opportunity.get("market_pattern_id") != market_pattern.get("id"):
        raise ValueError("opportunity_pattern_mismatch")
    if isinstance(minimum_interviews, bool) or not 1 <= minimum_interviews <= 100:
        raise ValueError("minimum_interviews_out_of_range")
    if isinstance(minimum_distinct_companies, bool) or not 1 <= minimum_distinct_companies <= 100:
        raise ValueError("minimum_distinct_companies_out_of_range")

    valid_interviews: list[dict[str, Any]] = []
    invalid_interviews = 0
    for item in interviews or []:
        try:
            valid_interviews.append(validate_customer_interview(item))
        except (CustomerValidationError, TypeError):
            invalid_interviews += 1

    valid_commercial: list[dict[str, Any]] = []
    invalid_commercial = 0
    for item in commercial_signals or []:
        try:
            valid_commercial.append(validate_commercial_signal(item))
        except (CustomerValidationError, TypeError):
            invalid_commercial += 1

    company_ids = {
        str(item.get("company_id") or item.get("lead_id") or "")
        for item in company_pains or []
        if isinstance(item, dict) and (item.get("company_id") or item.get("lead_id"))
        and item.get("status") != "rejected"\n        and isinstance(item.get("evidence"), list) and len(item.get("evidence")) > 0
    }
    company_ids.update(item["company_id"] for item in valid_interviews)
    interview_companies = {item["company_id"] for item in valid_interviews}
    contradictions = sum(bool(item.get("contradicting_evidence")) for item in valid_interviews)
    interview_count = len(valid_interviews)

    tier_rank = max((WTP_RANK[item["wtp_tier"]] for item in valid_commercial), default=0)
    strongest_tier = next((tier for tier, rank in WTP_RANK.items() if rank == tier_rank), "W0")
    paid_signals = sum(item["wtp_tier"] == "W5" for item in valid_commercial)
    written_intent = sum(item["wtp_tier"] == "W4" for item in valid_commercial)
    budget_signals = sum(item["wtp_tier"] == "W3" for item in valid_commercial)

    blockers: list[str] = []
    steps: list[dict[str, Any]] = []
    def add(stage: str, title: str, action: str, reason: str, status: str = "needed") -> None:
        steps.append({"stage": stage, "title": title, "action": action, "reason": reason, "status": status})

    if interview_count < minimum_interviews or len(interview_companies) < minimum_distinct_companies:
        add(
            "problem_discovery", "Probléma-interjúk",
            f"Gyűjts legalább {minimum_interviews} érvényes interjút legalább {minimum_distinct_companies} különböző cégtől.",
            f"Jelenleg {interview_count} érvényes interjú és {len(interview_companies)} különböző interjúzott cég áll rendelkezésre.",
        )
        blockers.append("insufficient_customer_interviews")
    else:
        add("problem_discovery", "Probléma-interjúk", "A probléma gyakoriságát és friss példáit értékeld.", "Az interjúminta elérte a minimumot.", "evidence_available")

    if contradictions:
        add("problem_frequency", "Ellentmondó bizonyítékok", "Vizsgáld meg és dokumentáld az ellentmondó ügyféljelzéseket.", f"{contradictions} interjú tartalmaz ellentmondó bizonyítékot.")
        blockers.append("contradictory_customer_evidence")
    if len(company_ids) < minimum_distinct_companies:
        add("business_impact", "Iparági kiterjedés", "Gyűjts további, forrással alátámasztott vállalati problémákat.", f"Csak {len(company_ids)} különböző vállalat kapcsolódik a problémához.")
        blockers.append("insufficient_company_coverage")

    if tier_rank < 2:
        add("willingness_to_pay", "Ár- és fizetési hajlandóság", "Mutass be konkrét árat és ajánlatot, majd rögzítsd a vevő reakcióját.", "Nincs dokumentált W2 vagy erősebb fizetési jelzés.")
        blockers.append("no_concrete_price_reaction")
    elif tier_rank < 3:
        add("willingness_to_pay", "Költségkeret és beszerzés", "Ellenőrizd a tervezett/jóváhagyott költségkeretet és a beszerzési következő lépést.", f"A legerősebb fizetési jelzés {strongest_tier}.")
        blockers.append("budget_or_procurement_not_confirmed")
    elif tier_rank < 4:
        add("willingness_to_pay", "Írásos vásárlási szándék", "Kérj írásos szándéknyilatkozatot vagy megrendelési dokumentumot.", "A költségkeret önmagában még nem vásárlási szándék.")
        blockers.append("written_purchase_intent_missing")
    elif tier_rank < 5:
        add("willingness_to_pay", "Fizető ügyfél bizonyítéka", "Zárj le valós, dokumentált fizetett pilotot vagy vásárlást.", "Az írásos szándék még nem tényleges fizetés.")
        blockers.append("payment_not_verified")
    else:
        add("willingness_to_pay", "Fizetési bizonyíték", "Ellenőrizd a fizetéshez kapcsolt ügyfél- és termékeredményt.", "Van W5 szintű rögzített fizetési bizonyíték.", "evidence_available")

    pilot_ready = []
    for record in pilot_records or []:
        result = evaluate_pilot_gate(record)
        pilot_ready.append(result)
    if not pilot_ready or not any(item["ready"] for item in pilot_ready):
        add("pilot", "Pilot előkészítése", "Határozz meg 1–3 mérhető KPI-t, időtartamot, leállítási feltételeket és kérj mindkét féltől írásos jóváhagyást.", "Nincs minden kötelező feltételt teljesítő pilot.")
        blockers.append("pilot_not_ready")
    else:
        add("pilot", "Pilot eredményének mérése", "Rögzítsd a baseline és célértékek tényleges eredményeit.", "Legalább egy pilot átment az indulási kapun.", "ready")

    status = "validated" if not blockers else "in_progress" if valid_interviews or valid_commercial else "not_started"
    if status == "validated" and paid_signals == 0:
        status = "commercially_unproven"
        blockers.append("paid_customer_outcome_missing")

    return {
        "opportunity_id": str(opportunity["id"]),
        "market_pattern_id": str(market_pattern["id"]),
        "status": status,
        "read_only": True,
        "automatic_score_updates": False,
        "automatic_approval": False,
        "counts": {
            "valid_interviews": interview_count,
            "invalid_interviews": invalid_interviews,
            "interviewed_companies": len(interview_companies),
            "linked_companies": len(company_ids),
            "valid_commercial_signals": len(valid_commercial),
            "invalid_commercial_signals": invalid_commercial,
            "strongest_wtp_tier": strongest_tier,
            "paid_signals": paid_signals,
            "written_intent_signals": written_intent,
            "budget_signals": budget_signals,
        },
        "blockers": sorted(set(blockers)),
        "next_steps": steps,
        "interpretation": (
            "A validáció csak a rögzített mintára és bizonyítékokra vonatkozik; "
            "nem bizonyítja a teljes piac méretét vagy a jövőbeli bevételt."
        ),
    }
