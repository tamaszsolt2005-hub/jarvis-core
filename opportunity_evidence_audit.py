"""Read-only, source-traceable audit of every SaaS opportunity.

Builds the explicit Opportunity -> Market Pattern -> Company Pain -> Evidence
-> Assessment chain. It reports recorded contradictions and missing links; it
does not infer semantic contradictions or mutate business records.
"""
from __future__ import annotations

from typing import Any


DIMENSIONS = (
    "problem_evidence", "business_value", "willingness_to_pay",
    "feasibility", "reusability", "risk",
)
DIMENSION_LABELS = {
    "problem_evidence": "Probléma bizonyítottsága",
    "business_value": "Üzleti érték",
    "willingness_to_pay": "Fizetési hajlandóság",
    "feasibility": "Megvalósíthatóság",
    "reusability": "Újrahasznosíthatóság",
    "risk": "Kockázat",
}


def _s(value: Any) -> str:
    return str(value or "").strip()


def _evidence_key(item: dict[str, Any]) -> tuple[str, str, str]:
    return (
        _s(item.get("source_url")).casefold(),
        _s(item.get("excerpt")).casefold(),
        _s(item.get("observed_at")).casefold(),
    )


def build_opportunity_evidence_audits(
    opportunities: list[dict[str, Any]],
    patterns: list[dict[str, Any]],
    pattern_links: list[dict[str, Any]],
    pains: list[dict[str, Any]],
    assessments: list[dict[str, Any]] | None = None,
    evidence_index: list[dict[str, Any]] | None = None,
    companies: list[dict[str, Any]] | None = None,
    snapshots: list[dict[str, Any]] | None = None,
) -> list[dict[str, Any]]:
    """Return one full provenance/contradiction/gap audit per opportunity."""
    pattern_by_id = {_s(row.get("id")): row for row in patterns if _s(row.get("id"))}
    pain_by_id = {_s(row.get("id")): row for row in pains if _s(row.get("id"))}
    pain_ids_by_pattern: dict[str, set[str]] = {}
    for link in pattern_links:
        pattern_id, pain_id = _s(link.get("market_pattern_id")), _s(link.get("company_pain_id"))
        if pattern_id and pain_id:
            pain_ids_by_pattern.setdefault(pattern_id, set()).add(pain_id)

    company_by_id = {_s(row.get("id")): row for row in companies or [] if _s(row.get("id"))}
    snapshot_by_id = {_s(row.get("snapshot_id")): row for row in snapshots or [] if _s(row.get("snapshot_id"))}
    assessments_by_opportunity: dict[str, list[dict[str, Any]]] = {}
    for row in assessments or []:
        assessments_by_opportunity.setdefault(_s(row.get("opportunity_id")), []).append(row)
    index_by_pain: dict[str, list[dict[str, Any]]] = {}
    for row in evidence_index or []:
        index_by_pain.setdefault(_s(row.get("entity_id")), []).append(row)

    reports = []
    for opportunity in opportunities:
        opportunity_id = _s(opportunity.get("id"))
        pattern_id = _s(opportunity.get("market_pattern_id"))
        pattern = pattern_by_id.get(pattern_id)
        linked_ids = sorted(pain_ids_by_pattern.get(pattern_id, set()))
        linked_pains = [pain_by_id[item] for item in linked_ids if item in pain_by_id]
        missing: list[str] = []
        contradictions: list[dict[str, Any]] = []
        chain: list[dict[str, Any]] = [{
            "stage": "opportunity",
            "id": opportunity_id,
            "label": _s(opportunity.get("name")) or "Névtelen lehetőség",
            "status": _s(opportunity.get("status")) or "unknown",
        }]

        if not pattern:
            missing.append("A lehetőséghez tartozó piaci mintázat rekordja hiányzik.")
        else:
            chain.append({
                "stage": "market_pattern", "id": pattern_id,
                "label": _s(pattern.get("title")), "status": _s(pattern.get("status")),
            })
        if not linked_ids:
            missing.append("Nincs a piaci mintázathoz kapcsolt vállalati probléma.")
        if len(linked_pains) < len(linked_ids):
            missing.append("Egy vagy több hivatkozott vállalati probléma rekordja nem olvasható.")

        all_evidence: list[dict[str, Any]] = []
        companies: set[str] = set()
        for pain_id in linked_ids:
            pain = pain_by_id.get(pain_id)
            if not pain:
                continue
            lead_id = _s(pain.get("lead_id"))
            if lead_id:
                companies.add(lead_id)
            company = company_by_id.get(lead_id)
            if company:
                chain.append({
                    "stage": "company", "id": lead_id,
                    "label": _s(company.get("company_name")) or lead_id,
                    "status": _s(company.get("status")) or "unknown",
                })
            snapshot_id = _s(pain.get("snapshot_id"))
            if snapshot_id:
                snapshot = snapshot_by_id.get(snapshot_id)
                chain.append({
                    "stage": "dossier_snapshot", "id": snapshot_id,
                    "label": "Cégdosszié-kutatási pillanatkép",
                    "status": "available" if snapshot else "missing",
                })
                if not snapshot:
                    missing.append(f"A hivatkozott cégdosszié-pillanatkép nem olvasható: {snapshot_id}")
            chain.append({
                "stage": "company_pain", "id": pain_id,
                "label": _s(pain.get("statement")),
                "status": _s(pain.get("status")),
                "company_id": lead_id,
            })
            raw_evidence = pain.get("evidence")
            if isinstance(raw_evidence, list):
                for item in raw_evidence:
                    if isinstance(item, dict):
                        all_evidence.append({
                            **item, "pain_hypothesis_id": pain_id,
                            "company_id": lead_id, "origin": "pain_record",
                        })
            for item in index_by_pain.get(pain_id, []):
                all_evidence.append({
                    **item, "pain_hypothesis_id": pain_id,
                    "company_id": lead_id, "origin": "evidence_index",
                })
            if not isinstance(raw_evidence, list) or not raw_evidence:
                missing.append(f"Hiányzik a forráshivatkozás ehhez a problémához: {_s(pain.get('statement'))[:100]}")
            if _s(pain.get("status")) == "rejected":
                contradictions.append({
                    "type": "rejected_linked_pain", "pain_hypothesis_id": pain_id,
                    "detail": "Elutasított vállalati probléma továbbra is kapcsolódik a piaci mintázathoz.",
                })

        deduped: dict[tuple[str, str, str, str], dict[str, Any]] = {}
        for item in all_evidence:
            key = (*_evidence_key(item), _s(item.get("evidence_type")))
            deduped.setdefault(key, item)
        evidence = list(deduped.values())
        for item in evidence:
            if _s(item.get("evidence_type")) == "contradicting":
                contradictions.append({
                    "type": "explicit_contradicting_evidence",
                    "pain_hypothesis_id": _s(item.get("pain_hypothesis_id")),
                    "source_url": _s(item.get("source_url")),
                    "excerpt": _s(item.get("excerpt"))[:400],
                })
        supporting_domains = {
            _s(item.get("source_url")).split("/")[2].casefold()
            for item in evidence
            if _s(item.get("evidence_type")) == "supporting" and "://" in _s(item.get("source_url"))
        }
        if len(companies) < 2:
            missing.append("A mintázat mögött nincs legalább két különböző vállalatból származó probléma.")
        if not supporting_domains:
            missing.append("Nincs támogató forrásbizonyíték.")
        if not any(_s(item.get("evidence_type")) == "contradicting" for item in evidence):
            # This is an evidence-coverage gap, not proof that no contradiction exists.
            missing.append("Nincs rögzített ellenbizonyíték-keresés vagy dokumentált ellentmondásvizsgálat.")

        latest_assessment = sorted(
            assessments_by_opportunity.get(opportunity_id, []),
            key=lambda row: _s(row.get("approved_at") or row.get("created_at")),
            reverse=True,
        )
        assessment = latest_assessment[0] if latest_assessment else None
        if not assessment:
            missing.append("Nincs jóváhagyott, append-only opportunity assessment.")
        else:
            chain.append({
                "stage": "approved_assessment",
                "id": _s(assessment.get("id")),
                "label": "Jóváhagyott értékelés",
                "status": _s(assessment.get("approval_status")) or "approved",
            })
        score_evidence = (assessment or {}).get("score_evidence") or opportunity.get("score_evidence") or {}
        if not isinstance(score_evidence, dict):
            score_evidence = {}
        dimension_coverage = {}
        for dimension in DIMENSIONS:
            refs = score_evidence.get(dimension)
            refs = refs if isinstance(refs, list) else []
            valid_refs = [ref for ref in refs if isinstance(ref, dict)]
            dimension_coverage[dimension] = len(valid_refs)
            if not valid_refs:
                missing.append(f"Hiányzik a pontozási bizonyíték: {DIMENSION_LABELS[dimension]}.")
            for ref in valid_refs:
                if _s(ref.get("evidence_type")) == "contradicting":
                    contradictions.append({
                        "type": "assessment_dimension_counter_evidence",
                        "dimension": dimension,
                        "source_url": _s(ref.get("source_url")),
                        "excerpt": _s(ref.get("excerpt"))[:400],
                    })
                if _s(ref.get("pain_hypothesis_id")) not in set(linked_ids):
                    contradictions.append({
                        "type": "assessment_reference_outside_pattern_chain",
                        "dimension": dimension,
                        "pain_hypothesis_id": _s(ref.get("pain_hypothesis_id")),
                    })

        if pattern and _s(pattern.get("status")) != "validated":
            missing.append("A kapcsolt piaci mintázat nincs validált állapotban.")
        if _s(opportunity.get("status")) == "shortlisted" and not assessment:
            missing.append("A shortlistelt lehetőséghez még nem tartozik ember által jóváhagyott értékelés.")

        reports.append({
            "opportunity_id": opportunity_id,
            "opportunity_name": _s(opportunity.get("name")) or "Névtelen lehetőség",
            "opportunity_status": _s(opportunity.get("status")) or "unknown",
            "chain": chain,
            "company_count": len(companies),
            "evidence_count": len(evidence),
            "supporting_count": sum(_s(item.get("evidence_type")) == "supporting" for item in evidence),
            "contradicting_count": sum(_s(item.get("evidence_type")) == "contradicting" for item in evidence),
            "context_count": sum(_s(item.get("evidence_type")) == "context" for item in evidence),
            "source_domains": sorted(supporting_domains),
            "evidence": [
                {
                    "source_url": _s(item.get("source_url")),
                    "excerpt": _s(item.get("excerpt"))[:500],
                    "observed_at": _s(item.get("observed_at")) or "undated",
                    "evidence_type": _s(item.get("evidence_type")) or "unknown",
                    "pain_hypothesis_id": _s(item.get("pain_hypothesis_id")),
                    "company_id": _s(item.get("company_id")),
                } for item in evidence
            ],
            "contradictions": contradictions,
            "missing_information": list(dict.fromkeys(missing)),
            "score_dimension_coverage": dimension_coverage,
            "assessment_id": _s(assessment.get("id")) if assessment else None,
            "read_only": True,
        })
    return reports
