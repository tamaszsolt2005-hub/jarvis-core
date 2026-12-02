"""Conservative, read-only verification metadata for company-dossier claims.

This module never fetches URLs or treats search grounding as proof. It reports
what the current source metadata can and cannot establish.
"""
from __future__ import annotations

from datetime import datetime, timezone
from urllib.parse import urlparse
from typing import Any


CLAIM_TYPES = frozenset({"fact", "inference", "assumption"})
_MULTI_LABEL_SUFFIXES = {
    "co.uk", "org.uk", "gov.uk", "ac.uk", "com.au", "net.au", "org.au",
    "co.nz", "com.br", "com.mx", "co.jp", "co.kr", "com.sg", "com.hk",
    "com.tr", "com.cn", "com.tw", "co.in", "com.my", "com.ph", "com.pl",
    "com.hu", "co.hu", "com.ua",
}


def _domain(url: str) -> str:
    try:
        return (urlparse(url).hostname or "").casefold().removeprefix("www.")
    except ValueError:
        return ""


def _registrable_domain(domain: str) -> str:
    labels = domain.casefold().strip(".").split(".")
    if len(labels) <= 2:
        return domain.casefold().strip(".")
    suffix = ".".join(labels[-2:])
    if suffix in _MULTI_LABEL_SUFFIXES and len(labels) >= 3:
        return ".".join(labels[-3:])
    return ".".join(labels[-2:])


def _publisher_type(domain: str, company_domain: str = "") -> str:
    if not domain:
        return "unknown"
    normalized_company_domain = company_domain.casefold().removeprefix("www.")
    if normalized_company_domain and (
        domain == normalized_company_domain or domain.endswith("." + normalized_company_domain)
    ):
        return "company_first_party"
    if domain.endswith(".gov") or domain.endswith(".gov.uk") or domain.endswith(".gov.hu"):
        return "public_authority"
    if domain.endswith(".europa.eu") or domain == "europa.eu":
        return "public_authority"
    if domain.endswith(".edu"):
        return "academic_domain"
    return "unrated_third_party"


def verify_claim(
    claim: str,
    *,
    claim_type: str,
    source_records: list[dict[str, Any]],
    company_domain: str = "",
    now: datetime | None = None,
) -> dict[str, Any]:
    """Describe provenance, independence and known gaps without guessing truth."""
    if claim_type not in CLAIM_TYPES:
        raise ValueError("claim_type must be fact, inference or assumption")
    if not isinstance(claim, str) or not claim.strip():
        raise ValueError("claim must be non-empty text")
    if not isinstance(source_records, list):
        raise ValueError("source_records must be a list")
    reference_time = now or datetime.now(timezone.utc)
    if reference_time.tzinfo is None:
        raise ValueError("now must be timezone-aware")

    sources: list[dict[str, str]] = []
    seen_urls: set[str] = set()
    for raw in source_records[:20]:
        if not isinstance(raw, dict):
            continue
        url = str(raw.get("source_url") or "").strip()
        try:
            parsed = urlparse(url)
        except ValueError:
            continue
        if parsed.scheme not in {"http", "https"} or not parsed.hostname:
            continue
        normalized_url = url.split("#", 1)[0]
        if normalized_url in seen_urls:
            continue
        seen_urls.add(normalized_url)
        domain = _domain(url)
        published_at = str(raw.get("published_at") or "").strip()
        if published_at:
            try:
                datetime.fromisoformat(published_at.replace("Z", "+00:00"))
            except ValueError:
                published_at = ""
        publication_date_status = "provided" if published_at else "unknown"
        sources.append({
            "source_url": url,
            "domain": domain,
            "title": str(raw.get("title") or "")[:300],
            "snippet": str(raw.get("snippet") or "")[:1200],
            "publisher_type": _publisher_type(domain, company_domain),
            "publication_date": published_at or "unknown",
            "publication_date_status": publication_date_status,
        })

    domains = {_registrable_domain(source["domain"]) for source in sources if source["domain"]}
    reported_contradiction = any(
        str(raw.get("evidence_type") or "").casefold() == "contradicting"
        for raw in source_records if isinstance(raw, dict)
    )
    has_snippet = any(source["snippet"] for source in sources)
    has_contradiction = reported_contradiction and any(
        str(raw.get("snippet") or "").strip()
        for raw in source_records
        if isinstance(raw, dict) and str(raw.get("evidence_type") or "").casefold() == "contradicting"
    )
    if has_contradiction:
        status = "conflicted"
    elif reported_contradiction:
        status = "potential_conflict_content_unavailable"
    elif not sources:
        status = "insufficient_evidence"
    elif len(domains) >= 2 and has_snippet:
        status = "corroborated_sources_claim_not_semantically_verified"
    elif has_snippet:
        status = "single_source_claim_not_independently_verified"
    else:
        status = "source_linked_but_content_unavailable"

    return {
        "claim_type": claim_type,
        "status": status,
        "confidence": "not_calibrated",
        "source_count": len(sources),
        "independent_source_domains": len(domains),
        "sources": sources,
        "publication_date_status": (
            "known_for_all" if sources and all(s["publication_date_status"] == "provided" for s in sources)
            else "partially_known" if any(s["publication_date_status"] == "provided" for s in sources)
            else "unknown"
        ),
        "contradiction_status": (
            "detected" if has_contradiction
            else "reported_content_unavailable" if reported_contradiction
            else "not_assessed"
        ),
        "limitations": [
            "A Google-grounded URL proves source discovery, not that the claim is true.",
            "Publisher type is descriptive metadata, not a credibility score.",
            "Search grounding does not provide a publication date here; capture time is not publication time.",
            "Semantic agreement and contradiction checks require source-content review; they are not inferred from URL or title.",
        ],
    }


def classify_dossier_claims(
    dossier: dict[str, Any],
    grounded_sources: list[dict[str, Any]] | set[str],
    *,
    company_domain: str = "",
    now: datetime | None = None,
) -> dict[str, Any]:
    """Attach transparent claim labels to facts, pain hypotheses and fit assessment."""
    records = [
        item for item in grounded_sources if isinstance(item, dict)
    ] if isinstance(grounded_sources, list) else [
        {"source_url": item} for item in grounded_sources if isinstance(item, str)
    ]
    by_url = {str(item.get("source_url") or "").split("#", 1)[0]: item for item in records}
    result = dict(dossier)
    facts = []
    for raw in dossier.get("facts", []):
        fact = dict(raw)
        url = str(fact.get("source_url") or "")
        source = by_url.get(url.split("#", 1)[0])
        evidence = [
            *[item for item in fact.get("supporting_sources", []) if isinstance(item, dict)],
            *[item for item in fact.get("contradicting_sources", []) if isinstance(item, dict)],
        ]
        if not evidence and source:
            evidence = [source]
        fact["claim_type"] = "fact"
        fact["verification"] = verify_claim(
            str(fact.get("fact") or ""), claim_type="fact",
            source_records=evidence, company_domain=company_domain, now=now,
        )
        if source:
            fact["source_title"] = str(source.get("title") or "")[:300]
            fact["source_snippet"] = str(source.get("snippet") or "")[:1200]
        facts.append(fact)
    result["facts"] = facts

    pains = []
    for raw in dossier.get("pain_hypotheses", []):
        pain = dict(raw)
        # A model-written excerpt is not a source quotation. Replace it with
        # the provider's grounding snippet and fail closed when none exists.
        verified_evidence = []
        matched_sources = []
        for item in pain.get("evidence", []):
            if not isinstance(item, dict):
                continue
            url = str(item.get("source_url") or "").split("#", 1)[0]
            source = by_url.get(url)
            snippet = str((source or {}).get("snippet") or "").strip()
            if source and snippet:
                verified_evidence.append({
                    "source_url": source["source_url"],
                    "excerpt": snippet[:1200],
                    "evidence_type": "supporting",
                })
                matched_sources.append(source)
        if not verified_evidence:
            continue
        pain["evidence"] = verified_evidence
        pain["claim_type"] = "assumption"
        pain["verification"] = verify_claim(
            str(pain.get("statement") or ""), claim_type="assumption",
            source_records=matched_sources,
            company_domain=company_domain, now=now,
        )
        pains.append(pain)
    if "pain_hypotheses" in dossier:
        result["pain_hypotheses"] = pains

    assessment = result.get("lead_fit_assessment")
    if isinstance(assessment, dict):
        assessment = dict(assessment)
        assessment["claim_type"] = "inference"
        assessment["verification"] = verify_claim(
            str(assessment.get("rationale") or "Lead fit assessment"),
            claim_type="inference",
            source_records=[
                by_url[url] for url in [
                    str(item.get("source_url") or "").split("#", 1)[0]
                    for item in assessment.get("evidence", []) if isinstance(item, dict)
                ] if url in by_url
            ],
            company_domain=company_domain, now=now,
        )
        result["lead_fit_assessment"] = assessment
    return result
