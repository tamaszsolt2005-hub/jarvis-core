"""Scheduled RSS-based external market intelligence collection.

Only a fixed allowlist of public HTTPS RSS endpoints is fetched. Article URLs
are stored as references but never fetched. No paid provider, LLM call,
competitor crawler, outreach, or automatic opportunity score update is used.
"""
from __future__ import annotations

import hashlib
import html
import ipaddress
import json
import re
import xml.etree.ElementTree as ET
from datetime import datetime, timezone
from email.utils import parsedate_to_datetime
from html.parser import HTMLParser
from typing import Any, Callable
from urllib.parse import parse_qsl, urlencode, urlsplit, urlunsplit

import requests


MAX_FEED_BYTES = 2_000_000
MAX_ITEMS_PER_FEED = 100
MAX_SUMMARY_CHARS = 4000
REQUEST_TIMEOUT = (5, 20)
USER_AGENT = "JARVIS-MarketIntelligence/1.0 (+public RSS feed reader)"


DEFAULT_FEEDS: dict[str, dict[str, str]] = {
    "market_news_global": {
        "display_name": "Global business and software demand",
        "feed_url": "https://news.google.com/rss/search?q=%28small+business+OR+SME+OR+enterprise%29+%28automation+OR+software+OR+AI+OR+workflow%29&hl=en-US&gl=US&ceid=US:en",
        "source_kind": "market_news",
    },
    "market_news_europe": {
        "display_name": "European business and digital market",
        "feed_url": "https://news.google.com/rss/search?q=%28Europe+OR+European+Union%29+%28business+OR+digital+market+OR+automation%29&hl=en&gl=US&ceid=US:en",
        "source_kind": "market_news",
    },
    "market_news_industries": {
        "display_name": "Cross-industry software and SaaS demand",
        "feed_url": "https://news.google.com/rss/search?q=%28healthcare+OR+finance+OR+manufacturing+OR+logistics+OR+construction+OR+education+OR+retail+OR+hospitality+OR+real+estate+OR+legal+OR+agriculture+OR+energy%29+%28software+OR+automation+OR+digital+transformation+OR+AI%29&hl=en-US&gl=US&ceid=US:en",
        "source_kind": "market_news",
    },
    "technology_ai": {
        "display_name": "AI and applied research",
        "feed_url": "https://export.arxiv.org/rss/cs.AI",
        "source_kind": "technology",
    },
    "technology_ai_products": {
        "display_name": "Emerging AI tools and automation products",
        "feed_url": "https://news.google.com/rss/search?q=%28AI+agent+OR+agentic+AI+OR+open+source+AI+OR+AI+automation+OR+new+AI+tool%29&hl=en-US&gl=US&ceid=US:en",
        "source_kind": "technology",
    },
    "technology_software": {
        "display_name": "Software engineering research",
        "feed_url": "https://export.arxiv.org/rss/cs.SE",
        "source_kind": "technology",
    },
    "technology_hacker_news": {
        "display_name": "Hacker News technology feed",
        "feed_url": "https://hnrss.org/frontpage",
        "source_kind": "technology",
    },
    "regulation_eu_digital": {
        "display_name": "EU digital, AI and data regulation",
        "feed_url": "https://news.google.com/rss/search?q=site%3Aec.europa.eu+OR+site%3Aeur-lex.europa.eu+OR+site%3Aedpb.europa.eu+%28AI+Act+OR+GDPR+OR+digital+regulation+OR+cybersecurity%29&hl=en&gl=US&ceid=US:en",
        "source_kind": "regulation",
    },
    "regulation_hungary": {
        "display_name": "Hungarian regulation and NAIH",
        "feed_url": "https://news.google.com/rss/search?q=%28Hungary+OR+Hungarian+OR+adatv%C3%A9delem+OR+NAIH%29+%28NAIH+OR+data+protection+OR+AI+regulation+OR+cybersecurity+law+OR+adatv%C3%A9delmi+hat%C3%B3s%C3%A1g%29&hl=hu&gl=HU&ceid=HU:hu",
        "source_kind": "regulation",
    },
    "regulation_eu_ai": {
        "display_name": "EU AI Act implementation and guidance",
        "feed_url": "https://news.google.com/rss/search?q=%28EU+AI+Act+OR+European+AI+Office+OR+AI+Act+compliance%29&hl=en&gl=US&ceid=US:en",
        "source_kind": "regulation",
    },
    "regulation_sectoral": {
        "display_name": "Cross-industry EU and Hungarian regulation",
        "feed_url": "https://news.google.com/rss/search?q=%28EU+OR+Hungary+OR+European+Union%29+%28financial+regulation+OR+healthcare+regulation+OR+cybersecurity+OR+environmental+law+OR+digital+markets%29&hl=en&gl=US&ceid=US:en",
        "source_kind": "regulation",
    },
}

_TOPIC_RULES: dict[str, tuple[str, ...]] = {
    "ai_technology": ("artificial intelligence", "generative ai", "machine learning", "llm", "agentic", "ai model", "neural network"),
    "software_technology": ("software", "saas", "api", "developer", "open source", "cloud", "database", "automation platform"),
    "market_demand": ("demand", "small business", "sme", "enterprise", "customer need", "market growth", "business process"),
    "operations": ("workflow", "operations", "back office", "process automation", "supply chain", "productivity"),
    "regulation": ("regulation", "regulatory", "legislation", "law", "compliance", "directive", "ai act", "eu act"),
    "privacy": ("gdpr", "privacy", "data protection", "personal data", "edpb", "naih"),
    "cybersecurity": ("cybersecurity", "cyber security", "ransomware", "security breach", "nis2", "vulnerability"),
    "finance": ("fintech", "accounting", "invoice", "payments", "financial services", "banking"),
    "healthcare": ("healthcare", "health tech", "medical", "hospital", "clinical"),
    "education": ("education", "edtech", "school", "university", "learning platform"),
    "ecommerce": ("e-commerce", "ecommerce", "retail", "online store", "checkout"),
    "manufacturing": ("manufacturing", "factory", "industrial", "production line"),
    "climate_energy": ("energy", "climate", "carbon", "sustainability", "renewable"),
    "sales_marketing": ("sales", "marketing", "crm", "lead generation", "advertising"),
    "customer_support": ("customer support", "customer service", "contact center", "helpdesk"),
}

_PAIN_KEYWORDS: dict[str, tuple[str, ...]] = {
    "operational_process": ("workflow", "automation", "operations", "process", "manual", "productivity", "supply chain"),
    "sales_marketing": ("sales", "marketing", "crm", "lead", "customer acquisition", "advertising"),
    "finance": ("finance", "accounting", "invoice", "payment", "billing", "cash flow"),
    "customer_support": ("support", "customer service", "helpdesk", "contact center", "ticket"),
    "technology": ("software", "api", "ai", "cloud", "database", "developer", "integration", "cybersecurity"),
    "compliance": ("regulation", "compliance", "gdpr", "privacy", "legal", "ai act", "nis2"),
    "other": (),
}


class _TextExtractor(HTMLParser):
    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.parts: list[str] = []

    def handle_data(self, data: str) -> None:
        self.parts.append(data)


def _clean_text(value: Any, limit: int = MAX_SUMMARY_CHARS) -> str:
    if not isinstance(value, str):
        return ""
    parser = _TextExtractor()
    try:
        parser.feed(value)
        plain = " ".join(parser.parts)
    except Exception:
        plain = re.sub(r"<[^>]*>", " ", value)
    plain = re.sub(r"\s+", " ", html.unescape(plain)).strip()
    return plain[:limit]


def _local_name(tag: str) -> str:
    return tag.rsplit("}", 1)[-1].casefold()


def _child_text(element: ET.Element, names: set[str]) -> str:
    for child in list(element):
        if _local_name(child.tag) in names:
            return "".join(child.itertext()).strip()
    return ""


def _entry_link(element: ET.Element) -> str:
    for child in list(element):
        if _local_name(child.tag) == "link":
            href = child.attrib.get("href")
            if href:
                if child.attrib.get("rel", "alternate") in {"alternate", ""}:
                    return href.strip()
            if child.text:
                return child.text.strip()
    return ""


def _parse_published(value: str) -> str | None:
    raw = str(value or "").strip()
    if not raw:
        return None
    try:
        parsed = datetime.fromisoformat(raw.replace("Z", "+00:00"))
    except ValueError:
        try:
            parsed = parsedate_to_datetime(raw)
        except (TypeError, ValueError, OverflowError):
            return None
    if parsed.tzinfo is None:
        parsed = parsed.replace(tzinfo=timezone.utc)
    return parsed.astimezone(timezone.utc).isoformat()


def _canonical_url(raw: str) -> str | None:
    try:
        parts = urlsplit(str(raw).strip())
        if parts.scheme.casefold() != "https" or not parts.hostname:
            return None
        if parts.username or parts.password:
            return None
        host = parts.hostname.casefold().rstrip(".")
        try:
            address = ipaddress.ip_address(host)
        except ValueError:
            address = None
        if address is not None and not address.is_global:
            return None
        if host in {"localhost", "localhost.localdomain"} or host.endswith((".localhost", ".local")):
            return None
        query = [
            (key, value) for key, value in parse_qsl(parts.query, keep_blank_values=True)
            if not key.casefold().startswith("utm_")
            and key.casefold() not in {"gclid", "fbclid", "mc_cid", "mc_eid", "ref", "ref_src"}
        ]
        normalized = urlunsplit(("https", host, parts.path or "/", urlencode(query, doseq=True), ""))
        return normalized if len(normalized) <= 2048 else None
    except (TypeError, ValueError):
        return None


def _domain(url: str) -> str:
    return (urlsplit(url).hostname or "").casefold()[:253]


def _classify(text: str, defaults: list[str]) -> list[str]:
    folded = text.casefold()
    tags = set(defaults)
    for tag, phrases in _TOPIC_RULES.items():
        if any(phrase in folded for phrase in phrases):
            tags.add(tag)
    return sorted(tags)[:20]


def _parse_feed(payload: bytes, source: dict[str, Any]) -> list[dict[str, Any]]:
    if b"<!DOCTYPE" in payload.upper() or b"<!ENTITY" in payload.upper():
        raise ValueError("feed_xml_entities_not_allowed")
    root = ET.fromstring(payload)
    entries = [node for node in root.iter() if _local_name(node.tag) in {"item", "entry"}]
    parsed: list[dict[str, Any]] = []
    defaults = source.get("topic_tags") if isinstance(source.get("topic_tags"), list) else []
    for entry in entries[:MAX_ITEMS_PER_FEED]:
        title = _clean_text(_child_text(entry, {"title"}), 500)
        url = _canonical_url(_entry_link(entry))
        if not title or not url:
            continue
        summary_raw = (
            _child_text(entry, {"description", "summary", "encoded", "content"})
        )
        summary = _clean_text(summary_raw)
        published = _parse_published(
            _child_text(entry, {"pubdate", "published", "updated", "date"})
        )
        source_name = _child_text(entry, {"source"}) or str(source.get("display_name") or "External source")
        tags = _classify(f"{title} {summary}", [str(item) for item in defaults if isinstance(item, str)])
        digest = hashlib.sha256(f"{url}|{title.casefold()}".encode("utf-8")).hexdigest()
        parsed.append({
            "source_key": source["source_key"],
            "source_name": _clean_text(source_name, 240) or "External source",
            "source_kind": source["source_kind"],
            "title": title,
            "summary": summary,
            "source_url": url,
            "source_domain": _domain(url),
            "topic_tags": tags,
            "published_at": published,
            "content_hash": digest,
        })
    return parsed


def _response_rows(response: Any, *, operation: str) -> list[dict[str, Any]]:
    rows = getattr(response, "data", None)
    if not isinstance(rows, list) or any(not isinstance(row, dict) for row in rows):
        raise RuntimeError(f"Unexpected database response while {operation}.")
    return rows


def _fetch_feed(
    source: dict[str, Any],
    *,
    http_get: Callable[..., Any],
) -> tuple[int, list[dict[str, Any]], dict[str, Any]]:
    source_key = str(source.get("source_key") or "")
    allowlisted = DEFAULT_FEEDS.get(source_key)
    if not allowlisted or source.get("feed_url") != allowlisted["feed_url"]:
        raise ValueError("feed_not_allowlisted")
    if source.get("source_kind") != allowlisted["source_kind"]:
        raise ValueError("feed_kind_mismatch")
    headers = {"User-Agent": USER_AGENT, "Accept": "application/rss+xml, application/atom+xml, application/xml, text/xml"}
    if source.get("etag"):
        headers["If-None-Match"] = str(source["etag"])[:500]
    if source.get("last_modified"):
        headers["If-Modified-Since"] = str(source["last_modified"])[:200]
    response = http_get(
        allowlisted["feed_url"],
        headers=headers,
        timeout=REQUEST_TIMEOUT,
        allow_redirects=False,
        stream=True,
    )
    status = int(getattr(response, "status_code", 0))
    if status == 304:
        return 304, [], {
            "etag": source.get("etag"),
            "last_modified": source.get("last_modified"),
        }
    if status != 200:
        raise RuntimeError(f"feed_http_{status}")
    chunks: list[bytes] = []
    total_bytes = 0
    iterator = getattr(response, "iter_content", None)
    if callable(iterator):
        for chunk in iterator(chunk_size=65536):
            if not chunk:
                continue
            total_bytes += len(chunk)
            if total_bytes > MAX_FEED_BYTES:
                raise ValueError("feed_payload_invalid_or_too_large")
            chunks.append(chunk)
        payload = b"".join(chunks)
    else:
        payload = getattr(response, "content", b"")
        if not isinstance(payload, bytes) or len(payload) > MAX_FEED_BYTES:
            raise ValueError("feed_payload_invalid_or_too_large")
    if not payload:
        raise ValueError("feed_payload_invalid_or_too_large")
    signals = _parse_feed(payload, source)
    return 200, signals, {
        "etag": getattr(response, "headers", {}).get("ETag"),
        "last_modified": getattr(response, "headers", {}).get("Last-Modified"),
    }


def run_market_intelligence_cycle(
    db: Any,
    *,
    http_get: Callable[..., Any] | None = None,
    now: datetime | None = None,
) -> dict[str, Any]:
    """Fetch enabled curated feeds, deduplicate items, and record a bounded run."""
    if db is None or not callable(getattr(db, "table", None)):
        raise ValueError("A trusted service database client is required.")
    fetch = http_get or requests.get
    reference = now or datetime.now(timezone.utc)
    if reference.tzinfo is None:
        reference = reference.replace(tzinfo=timezone.utc)
    started_at = reference.astimezone(timezone.utc).isoformat()

    run_response = db.table("market_intelligence_runs").insert({
        "started_at": started_at, "status": "running", "trigger": "scheduled",
    }).select("id").execute()
    run_rows = getattr(run_response, "data", None)
    run_id = run_rows[0].get("id") if isinstance(run_rows, list) and run_rows else None
    if not run_id:
        raise RuntimeError("market_intelligence_run_record_failed")

    try:
        source_rows = _response_rows(
            db.table("market_intelligence_sources")
            .select("source_key,display_name,feed_url,source_kind,topic_tags,enabled,etag,last_modified")
            .eq("enabled", True)
            .order("source_key")
            .execute(),
            operation="loading market intelligence sources",
        )
        all_signals: list[dict[str, Any]] = []
        errors: list[dict[str, str]] = []
        checked = 0
        succeeded_sources = 0
        for source in source_rows:
            checked += 1
            source_key = str(source.get("source_key") or "")
            try:
                status, signals, validators = _fetch_feed(source, http_get=fetch)
                all_signals.extend(signals)
                db.table("market_intelligence_sources").update({
                    "etag": validators.get("etag"),
                    "last_modified": validators.get("last_modified"),
                    "last_fetched_at": started_at,
                    "last_status": "not_modified" if status == 304 else "ok",
                    "last_error_code": "",
                    "updated_at": started_at,
                }).eq("source_key", source_key).execute()
                succeeded_sources += 1
            except Exception as exc:
                code = getattr(exc, "code", None)
                if not isinstance(code, str) or not re.fullmatch(r"[a-zA-Z0-9_.-]{1,80}", code):
                    code = re.sub(r"[^a-z0-9_.-]", "_", type(exc).__name__.casefold())[:80] or "feed_error"
                errors.append({"source_key": source_key, "error_code": code})
                db.table("market_intelligence_sources").update({
                    "last_fetched_at": started_at,
                    "last_status": "error",
                    "last_error_code": code,
                    "updated_at": started_at,
                }).eq("source_key", source_key).execute()
    
        unique: dict[str, dict[str, Any]] = {}
        for item in all_signals:
            unique.setdefault(item["source_url"], item)
        urls = list(unique)
        existing_urls: set[str] = set()
        for start in range(0, len(urls), 100):
            chunk = urls[start:start + 100]
            if not chunk:
                continue
            existing = _response_rows(
                db.table("market_intelligence_signals")
                .select("source_url")
                .in_("source_url", chunk)
                .execute(),
                operation="checking existing market intelligence signals",
            )
            existing_urls.update(str(row.get("source_url")) for row in existing)
        new_rows = [item for url, item in unique.items() if url not in existing_urls]
        inserted = 0
        for start in range(0, len(new_rows), 50):
            batch = new_rows[start:start + 50]
            if not batch:
                continue
            response = db.table("market_intelligence_signals").insert(batch).select("id").execute()
            rows = getattr(response, "data", None)
            inserted += len(rows) if isinstance(rows, list) else len(batch)
    
        finished_at = datetime.now(timezone.utc).isoformat()
        result_status = "failed" if checked and errors and succeeded_sources == 0 else "partial" if errors else "succeeded"
        db.table("market_intelligence_runs").update({
            "completed_at": finished_at,
            "status": result_status,
            "sources_checked": checked,
            "items_seen": len(all_signals),
            "items_inserted": inserted,
            "errors": errors[:50],
        }).eq("id", str(run_id)).execute()
        return {
            "status": result_status,
            "run_id": str(run_id),
            "sources_checked": checked,
            "items_seen": len(all_signals),
            "items_inserted": inserted,
            "error_count": len(errors),
            "errors": errors[:20],
            "outreach": "disabled",
            "automatic_opportunity_rescoring": False,
        }
    except Exception as exc:
        code = getattr(exc, "code", None)
        if not isinstance(code, str) or not re.fullmatch(r"[a-zA-Z0-9_.-]{1,80}", code):
            code = re.sub(r"[^a-z0-9_.-]", "_", type(exc).__name__.casefold())[:80] or "collector_error"
        db.table("market_intelligence_runs").update({
            "completed_at": datetime.now(timezone.utc).isoformat(),
            "status": "failed",
            "errors": [{"source_key": "collector", "error_code": code}],
        }).eq("id", str(run_id)).execute()
        raise



def _tokens(value: str) -> set[str]:
    return {
        token for token in re.findall(r"[^\W_]{3,}", str(value or "").casefold())
        if token not in {"the", "and", "for", "with", "from", "that", "this", "their", "are", "was",
                         "és", "vagy", "hogy", "egy", "az", "mint", "van", "volt", "nem"}
    }


def match_external_signals_to_pains(
    signals: list[dict[str, Any]],
    pains: list[dict[str, Any]],
    *,
    company_contexts: list[dict[str, Any]] | None = None,
    min_shared_terms: int = 2,
) -> list[dict[str, Any]]:
    """Suggest explainable links to company dossiers and pain hypotheses.

    Matches are keyword-overlap research candidates only. This function never
    asserts causality, creates business records, or changes opportunity scores.
    """
    if isinstance(min_shared_terms, bool) or not isinstance(min_shared_terms, int) or min_shared_terms < 1:
        raise ValueError("min_shared_terms must be a positive integer")
    pain_rows = []
    for pain in pains:
        if not isinstance(pain, dict) or pain.get("status") == "rejected":
            continue
        category = str(pain.get("category") or "other")
        keywords = _PAIN_KEYWORDS.get(category, ())
        text = f"{pain.get('statement') or ''} {' '.join(keywords)}"
        pain_rows.append({
            "id": str(pain.get("id") or ""),
            "lead_id": str(pain.get("lead_id") or ""),
            "category": category,
            "tokens": _tokens(text),
        })

    company_rows = []
    seen_company_ids: set[str] = set()
    for company in company_contexts or []:
        if not isinstance(company, dict):
            continue
        company_id = str(company.get("company_id") or company.get("lead_id") or "")
        if not company_id or company_id in seen_company_ids:
            continue
        seen_company_ids.add(company_id)
        dossier = company.get("dossier") if isinstance(company.get("dossier"), dict) else {}
        text_parts = [
            str(company.get("company_name") or ""),
            str(company.get("industry") or ""),
            str(dossier.get("summary") or ""),
            str(dossier.get("industry") or ""),
            str(dossier.get("business_model") or ""),
            str(dossier.get("products_services") or ""),
            str(dossier.get("description") or ""),
        ]
        facts = dossier.get("facts")
        if isinstance(facts, list):
            for fact in facts[:100]:
                if not isinstance(fact, dict):
                    continue
                for field in ("claim", "statement", "fact", "text", "title", "value"):
                    value = fact.get(field)
                    if isinstance(value, str):
                        text_parts.append(value)
                for source in fact.get("supporting_sources", [])[:5] if isinstance(fact.get("supporting_sources"), list) else []:
                    if isinstance(source, dict) and isinstance(source.get("snippet"), str):
                        text_parts.append(source["snippet"])
        company_rows.append({
            "company_id": company_id,
            "company_name": str(company.get("company_name") or company_id),
            "tokens": _tokens(" ".join(text_parts)),
        })

    matches = []
    for signal in signals:
        if not isinstance(signal, dict):
            continue
        signal_tokens = _tokens(f"{signal.get('title') or ''} {signal.get('summary') or ''}")
        signal_tags = set(signal.get("topic_tags") or [])
        candidates = []
        for pain in pain_rows:
            common = signal_tokens & pain["tokens"]
            if len(common) < min_shared_terms:
                continue
            candidates.append({
                "pain_id": pain["id"],
                "company_id": pain["lead_id"],
                "pain_category": pain["category"],
                "shared_terms": sorted(common)[:8],
                "shared_term_count": len(common),
            })
        company_candidates = []
        for company in company_rows:
            common = signal_tokens & company["tokens"]
            if len(common) < min_shared_terms:
                continue
            company_candidates.append({
                "company_id": company["company_id"],
                "company_name": company["company_name"],
                "shared_terms": sorted(common)[:8],
                "shared_term_count": len(common),
            })
        candidates.sort(key=lambda item: (-item["shared_term_count"], item["pain_category"], item["pain_id"]))
        company_candidates.sort(key=lambda item: (-item["shared_term_count"], item["company_name"].casefold()))
        if candidates or company_candidates:
            matches.append({
                "signal_id": str(signal.get("id") or ""),
                "title": str(signal.get("title") or ""),
                "source_url": str(signal.get("source_url") or ""),
                "source_kind": str(signal.get("source_kind") or ""),
                "topic_tags": sorted(signal_tags),
                "related_pains": candidates[:5],
                "related_companies": company_candidates[:5],
                "match_type": "keyword_overlap_candidate",
                "causality_established": False,
            })
    return matches
