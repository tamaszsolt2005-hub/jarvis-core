"""Read-only business-data integrity checks for JARVIS.

The Guardian reports suspicious records; it never repairs, deletes, or writes to
business tables. Missing optional tables are reported as unavailable so schema
drift is distinguishable from clean data.
"""
from __future__ import annotations

from collections import defaultdict
import hashlib
import json
from datetime import datetime, timedelta, timezone
from typing import Any
from urllib.parse import urlsplit
import re

import streamlit as st

from jarvis_visual_system import render_page_header, render_summary_metrics


MAX_ROWS = 5000
STALE_RESEARCH_DAYS = 90

TABLE_COLUMNS = {
    "leads": "id,company_name,website,email,created_at,updated_at",
    "company_research_snapshots": "lead_id,snapshot_id,researched_at,created_at,dossier,content_sha256,schema_version",
    "business_pain_hypotheses": "id,lead_id,snapshot_id,status,evidence,created_at,updated_at",
    "market_problem_patterns": "id,title,status,created_at,updated_at",
    "market_pattern_pains": "market_pattern_id,company_pain_id,created_at",
    "intelligence_evidence": "evidence_id,source_domain,entity_type,entity_id,lead_id,snapshot_id,source_url,excerpt,evidence_type,observed_at,captured_at,created_at",
    "intelligence_entities": "id,entity_type,source_id,lead_id,status,label,created_at",
    "intelligence_relationships": "id,source_entity_id,target_entity_id,relationship_type,created_at",
    "lead_customer_lifecycle": "lead_id,stage,updated_at",
    "lead_customer_lifecycle_events": "id,lead_id,event_type,from_stage,to_stage,created_at",
    "saas_opportunities": "id,market_pattern_id,name,status,created_at,updated_at",
    "opportunity_assessments": "id,opportunity_id,market_pattern_id,approval_status,created_at",
}
TABLE_ORDER = {
    "leads": ("id",),
    "company_research_snapshots": ("snapshot_id",),
    "business_pain_hypotheses": ("id",),
    "market_problem_patterns": ("id",),
    "market_pattern_pains": ("market_pattern_id", "company_pain_id"),
    "intelligence_evidence": ("evidence_id",),
    "intelligence_entities": ("id",),
    "intelligence_relationships": ("id",),
    "lead_customer_lifecycle": ("lead_id",),
    "lead_customer_lifecycle_events": ("id",),
    "saas_opportunities": ("id",),
    "opportunity_assessments": ("id",),
}

OPTIONAL_COLUMN_QUERIES = {
    "saas_opportunity_scores": (
        "saas_opportunities",
        "id,scoring_status,score_problem_evidence,score_business_value,score_willingness_to_pay,score_feasibility,score_reusability,score_risk,assessment_confidence,weighted_score",
    ),
}

VALID_LIFECYCLE_STAGES = {"approved_lead", "contacted", "responded", "qualified", "proposal", "pilot", "customer", "lost"}


def _normal_name(value: Any) -> str:
    return re.sub(r"\s+", " ", str(value or "").strip().casefold()) or ""


def _normal_domain(value: Any) -> str:
    raw = str(value or "").strip()
    if not raw:
        return ""
    candidate = raw if "://" in raw else f"https://{raw}"
    try:
        host = (urlsplit(candidate).hostname or "").casefold().removeprefix("www.")
    except ValueError:
        return ""
    return host


def _normal_email(value: Any) -> str:
    return str(value or "").strip().casefold()


def _parse_time(value: Any) -> datetime | None:
    if not value:
        return None
    try:
        parsed = datetime.fromisoformat(str(value).replace("Z", "+00:00"))
        if parsed.tzinfo is None:
            parsed = parsed.replace(tzinfo=timezone.utc)
        return parsed.astimezone(timezone.utc)
    except (TypeError, ValueError):
        return None


def _finding(code: str, severity: str, category: str, title: str, detail: str,
             entity_type: str = "database", entity_id: str = "") -> dict[str, str]:
    return {
        "code": code, "severity": severity, "category": category,
        "title": title[:140], "detail": detail[:300],
        "entity_type": entity_type, "entity_id": str(entity_id or "")[:100],
    }


def _fetch_table(db: Any, table: str, columns: str, limit: int, order_by: tuple[str, ...] = ()) -> tuple[list[dict[str, Any]], dict[str, Any]]:
    """Fetch in bounded 1000-row pages; fall back safely for simple test clients."""
    rows: list[dict[str, Any]] = []
    offset = 0
    page_size = min(1000, limit)
    try:
        while len(rows) < limit:
            query = db.table(table).select(columns)
            order_fn = getattr(query, "order", None)
            if callable(order_fn):
                for column in order_by:
                    query = query.order(column)
            range_fn = getattr(query, "range", None)
            if callable(range_fn):
                response = range_fn(offset, offset + page_size - 1).execute()
            else:
                response = query.limit(page_size).execute()
            page = getattr(response, "data", None)
            if not isinstance(page, list) or any(not isinstance(row, dict) for row in page):
                raise TypeError("unexpected response shape")
            rows.extend(page[: max(0, limit - len(rows))])
            if len(page) < page_size:
                break
            if not callable(range_fn):
                return rows, {"available": True, "rows": len(rows), "truncated": True}
            offset += len(page)
        return rows, {"available": True, "rows": len(rows), "truncated": len(rows) >= limit}
    except Exception as exc:
        return [], {
            "available": False, "rows": 0, "truncated": False,
            "error": type(exc).__name__,
        }

def _duplicates(rows: list[dict[str, Any]], field: str, normalizer, label: str,
                findings: list[dict[str, str]]) -> None:
    groups: dict[str, list[str]] = defaultdict(list)
    for row in rows:
        key = normalizer(row.get(field))
        if key:
            groups[key].append(str(row.get("id") or ""))
    for key, ids in groups.items():
        if len(ids) > 1:
            findings.append(_finding(
                f"duplicate_{field}", "high", "duplicates",
                f"Duplikált {label}", f"{len(ids)} rekord ugyanarra a normalizált értékre mutat.",
                "lead", ", ".join(ids[:5]),
            ))


def analyze_data_quality(
    tables: dict[str, list[dict[str, Any]]],
    table_status: dict[str, dict[str, Any]] | None = None,
    *,
    now: datetime | None = None,
    stale_after_days: int = STALE_RESEARCH_DAYS,
    row_limit: int = MAX_ROWS,
) -> dict[str, Any]:
    """Analyze bounded row snapshots without database access or mutation."""
    now = (now or datetime.now(timezone.utc)).astimezone(timezone.utc)
    findings: list[dict[str, str]] = []
    status = table_status or {}
    leads = tables.get("leads", [])
    lead_ids = {str(row.get("id")) for row in leads if row.get("id")}
    snapshots = tables.get("company_research_snapshots", [])
    snapshot_keys = {
        (str(row.get("lead_id")), str(row.get("snapshot_id")))
        for row in snapshots if row.get("lead_id") and row.get("snapshot_id")
    }
    pains = tables.get("business_pain_hypotheses", [])
    pain_ids = {str(row.get("id")) for row in pains if row.get("id")}
    patterns = tables.get("market_problem_patterns", [])
    pattern_ids = {str(row.get("id")) for row in patterns if row.get("id")}
    graph_entities = tables.get("intelligence_entities", [])
    graph_entity_ids = {str(row.get("id")) for row in graph_entities if row.get("id")}
    leads_available = status.get("leads", {}).get("available", True)
    snapshots_available = status.get("company_research_snapshots", {}).get("available", True)
    pains_available = status.get("business_pain_hypotheses", {}).get("available", True)
    patterns_available = status.get("market_problem_patterns", {}).get("available", True)
    graph_available = status.get("intelligence_entities", {}).get("available", True)
    opportunities_available = status.get("saas_opportunities", {}).get("available", True)

    _duplicates(leads, "company_name", _normal_name, "cégnév", findings)
    _duplicates(leads, "website", _normal_domain, "webdomain", findings)
    _duplicates(leads, "email", _normal_email, "e-mail", findings)
    _duplicates(patterns, "title", _normal_name, "piaciminta-cím", findings)
    for row in patterns:
        if row.get("status") not in {"candidate", "under_review", "validated", "rejected"}:
            findings.append(_finding("invalid_pattern_status", "high", "statuses",
                "Ismeretlen piaci mintázat-státusz", "A piaci mintázat státusza kívül esik az engedélyezett állapotokon.",
                "market_problem_pattern", row.get("id", "")))

    for row in graph_entities:
        lead_id = str(row.get("lead_id") or "")
        if leads_available and lead_id and lead_id not in lead_ids:
            findings.append(_finding("orphan_graph_entity_lead", "high", "relationships",
                "Árva gráf-entitás", "Az intelligenciagráf entitása nem létező leadre hivatkozik.",
                "intelligence_entities", row.get("id", "")))

    for row in pains:
        lead_id = str(row.get("lead_id") or "")
        if leads_available and lead_id and lead_id not in lead_ids:
            findings.append(_finding("orphan_pain_lead", "critical", "relationships",
                "Árva problémahipotézis", "A problémahipotézis nem létező leadre hivatkozik.",
                "business_pain_hypothesis", row.get("id", "")))
        snapshot_id = str(row.get("snapshot_id") or "")
        if snapshots_available and lead_id and snapshot_id and (lead_id, snapshot_id) not in snapshot_keys:
            findings.append(_finding("orphan_pain_snapshot", "high", "relationships",
                "Hiányzó kutatási snapshot", "A problémahipotézishez rendelt cégkutatási snapshot nem található.",
                "business_pain_hypothesis", row.get("id", "")))
        if row.get("status") not in {"hypothesis", "under_review", "supported", "rejected"}:
            findings.append(_finding("invalid_pain_status", "high", "statuses",
                "Ismeretlen hipotézis-státusz", "A problémahipotézis státusza kívül esik az engedélyezett állapotokon.",
                "business_pain_hypothesis", row.get("id", "")))

    for row in tables.get("market_pattern_pains", []):
        if patterns_available and str(row.get("market_pattern_id") or "") not in pattern_ids:
            findings.append(_finding("orphan_pattern_link", "critical", "relationships",
                "Árva piaci mintázat-kapcsolat", "A kapcsolat célja nem létező piaci mintázat.",
                "market_pattern_pains", row.get("company_pain_id", "")))
        if pains_available and str(row.get("company_pain_id") or "") not in pain_ids:
            findings.append(_finding("orphan_pain_link", "critical", "relationships",
                "Árva probléma-kapcsolat", "A kapcsolat nem létező problémahipotézisre mutat.",
                "market_pattern_pains", row.get("market_pattern_id", "")))

    evidence_groups: dict[tuple[str, str, str, str], list[dict[str, Any]]] = defaultdict(list)
    for evidence in tables.get("intelligence_evidence", []):
        raw_url = str(evidence.get("source_url") or "").strip()
        try:
            parsed_url = urlsplit(raw_url if "://" in raw_url else f"https://{raw_url}")
            canonical_url = (
                f"{(parsed_url.hostname or '').casefold().removeprefix('www.')}"
                f"{parsed_url.path.rstrip('/')}"
            )
        except ValueError:
            canonical_url = raw_url.casefold().rstrip("/")
        excerpt = re.sub(r"\s+", " ", str(evidence.get("excerpt") or "").strip().casefold())
        key = (
            str(evidence.get("source_domain") or ""),
            str(evidence.get("entity_id") or ""),
            canonical_url,
            excerpt,
        )
        if canonical_url and excerpt:
            evidence_groups[key].append(evidence)
    for key, grouped in evidence_groups.items():
        if len(grouped) > 1:
            findings.append(_finding(
                "duplicate_evidence", "medium", "duplicates",
                "Duplikált bizonyíték", f"{len(grouped)} bizonyíték azonos forrásra és tartalomra mutat.",
                "intelligence_evidence", ", ".join(str(item.get("evidence_id") or "") for item in grouped[:5]),
            ))
        evidence_types = {str(item.get("evidence_type") or "").casefold() for item in grouped}
        if len(evidence_types - {""}) > 1:
            findings.append(_finding(
                "contradictory_evidence", "high", "evidence",
                "Ellentmondó bizonyítékjelölések",
                "Azonos forrás és tartalom egyszerre támogató és cáfoló bizonyítékként szerepel.",
                "intelligence_evidence", ", ".join(str(item.get("evidence_id") or "") for item in grouped[:5]),
            ))

    for row in tables.get("intelligence_evidence", []):
        lead_id = str(row.get("lead_id") or "")
        if leads_available and lead_id and lead_id not in lead_ids:
            findings.append(_finding("orphan_evidence_lead", "high", "relationships",
                "Árva bizonyíték-lead kapcsolat", "A központi bizonyítékindex nem létező leadre hivatkozik.",
                "intelligence_evidence", row.get("evidence_id", "")))
        source_domain = row.get("source_domain")
        entity_id = str(row.get("entity_id") or "")
        if pains_available and source_domain == "opportunity" and entity_id and entity_id not in pain_ids:
            findings.append(_finding("orphan_evidence_pain", "high", "relationships",
                "Árva opportunity-bizonyíték", "A bizonyíték nem létező problémahipotézishez kapcsolódik.",
                "intelligence_evidence", row.get("evidence_id", "")))

    for row in tables.get("saas_opportunities", []):
        pattern_id = str(row.get("market_pattern_id") or "")
        if patterns_available and pattern_id and pattern_id not in pattern_ids:
            findings.append(_finding("orphan_saas_pattern", "critical", "relationships",
                "Árva SaaS-lehetőség", "A SaaS-lehetőség nem létező piaci mintázatra hivatkozik.",
                "saas_opportunity", row.get("id", "")))
        if row.get("status") not in {"draft", "under_review", "shortlisted", "rejected"}:
            findings.append(_finding("invalid_saas_status", "high", "statuses",
                "Ismeretlen SaaS-státusz", "A SaaS-lehetőség státusza kívül esik az engedélyezett állapotokon.",
                "saas_opportunity", row.get("id", "")))

    opportunity_ids = {str(row.get("id")) for row in tables.get("saas_opportunities", []) if row.get("id")}
    for row in tables.get("opportunity_assessments", []):
        if opportunities_available and str(row.get("opportunity_id") or "") not in opportunity_ids:
            findings.append(_finding("orphan_opportunity_assessment", "critical", "relationships",
                "Árva Opportunity-értékelés", "Az értékelés nem létező SaaS-lehetőséghez hivatkozik.",
                "opportunity_assessment", row.get("id", "")))
        if patterns_available and str(row.get("market_pattern_id") or "") not in pattern_ids:
            findings.append(_finding("orphan_assessment_pattern", "critical", "relationships",
                "Árva értékelési mintázat", "Az értékelés nem létező piaci mintázatra hivatkozik.",
                "opportunity_assessment", row.get("id", "")))

    for row in tables.get("intelligence_relationships", []):
        source_id = str(row.get("source_entity_id") or "")
        target_id = str(row.get("target_entity_id") or "")
        if graph_available and (source_id not in graph_entity_ids or target_id not in graph_entity_ids):
            findings.append(_finding("orphan_graph_edge", "high", "relationships",
                "Árva intelligenciagráf-kapcsolat", "A gráfkapcsolat egyik végpontja hiányzik.",
                "intelligence_relationships", f"{source_id}->{target_id}"))

    for table in ("lead_customer_lifecycle", "lead_customer_lifecycle_events"):
        for row in tables.get(table, []):
            lead_id = str(row.get("lead_id") or "")
            if leads_available and lead_id and lead_id not in lead_ids:
                findings.append(_finding(f"orphan_{table}", "critical", "relationships",
                    "Árva CRM rekord", f"A(z) {table} rekord nem létező leadre hivatkozik.",
                    table, row.get("id", lead_id)))

    lifecycle_events = tables.get("lead_customer_lifecycle_events", [])
    events_by_lead: dict[str, list[dict[str, Any]]] = defaultdict(list)
    for event in lifecycle_events:
        if event.get("event_type") == "stage_changed":
            events_by_lead[str(event.get("lead_id") or "")].append(event)
            old, new = event.get("from_stage"), event.get("to_stage")
            if old not in VALID_LIFECYCLE_STAGES or new not in VALID_LIFECYCLE_STAGES:
                findings.append(_finding("invalid_lifecycle_transition", "high", "statuses",
                    "Érvénytelen CRM státuszátmenet", "A naplózott státuszváltás nem engedélyezett átmenet.",
                    "lead_customer_lifecycle_events", event.get("id", "")))
    current_lifecycle = {str(row.get("lead_id")): row for row in tables.get("lead_customer_lifecycle", [])}
    for lead_id, lifecycle in current_lifecycle.items():
        if lifecycle.get("stage") not in VALID_LIFECYCLE_STAGES:
            findings.append(_finding("invalid_current_lifecycle_stage", "high", "statuses",
                "Ismeretlen aktuális CRM-státusz", "A CRM rekord státusza kívül esik az engedélyezett állapotokon.",
                "lead_customer_lifecycle", lead_id))
    for lead_id, events in events_by_lead.items():
        ordered = sorted(events, key=lambda item: _parse_time(item.get("created_at")) or datetime.min.replace(tzinfo=timezone.utc))
        for previous, current in zip(ordered, ordered[1:]):
            if current.get("from_stage") != previous.get("to_stage"):
                findings.append(_finding("lifecycle_event_chain_mismatch", "high", "statuses",
                    "Megszakadt CRM státusztörténet", "Az eseménynapló egyik státuszváltásának kiinduló állapota nem egyezik az előző esemény célállapotával.",
                    "lead_customer_lifecycle_events", current.get("id", "")))
        if ordered and lead_id in current_lifecycle:
            latest_stage = ordered[-1].get("to_stage")
            current_stage = current_lifecycle[lead_id].get("stage")
            if latest_stage and current_stage and latest_stage != current_stage:
                findings.append(_finding("lifecycle_state_mismatch", "high", "statuses",
                    "CRM státusz és eseménynapló eltér", "A legutóbbi státuszváltási esemény nem egyezik az aktuális CRM státusszal.",
                    "lead_customer_lifecycle", lead_id))

    stale_before = now - timedelta(days=max(1, stale_after_days))
    latest_snapshot: dict[str, datetime] = {}
    for row in snapshots:
        timestamp = _parse_time(row.get("researched_at") or row.get("created_at"))
        lead_id = str(row.get("lead_id") or "")
        if timestamp and lead_id and (lead_id not in latest_snapshot or timestamp > latest_snapshot[lead_id]):
            latest_snapshot[lead_id] = timestamp
        dossier = row.get("dossier")
        if not isinstance(dossier, dict):
            findings.append(_finding("incomplete_dossier", "medium", "research",
                "Hiányos kutatási dosszié", "A snapshot dossier mezője nem strukturált objektum.",
                "company_research_snapshot", row.get("snapshot_id", "")))
            continue
        if not isinstance(dossier.get("facts"), list) or not isinstance(dossier.get("decision_maker", {}), dict):
            findings.append(_finding("incomplete_dossier_shape", "medium", "research",
                "Hiányos kutatási dosszié", "A dossier facts mezője listának, a decision_maker objektumnak kell lennie.",
                "company_research_snapshot", row.get("snapshot_id", "")))
        if not isinstance(dossier.get("evidence_records", []), list):
            findings.append(_finding("invalid_dossier_evidence", "medium", "research",
                "Hibás kutatási bizonyítéklista", "A dossier evidence_records mezője nem lista.",
                "company_research_snapshot", row.get("snapshot_id", "")))
        digest = str(row.get("content_sha256") or "")
        if digest:
            canonical = {"facts": dossier.get("facts", []), "decision_maker": dossier.get("decision_maker", {})}
            for optional_key in ("pain_hypotheses", "lead_fit_assessment"):
                if dossier.get(optional_key):
                    canonical[optional_key] = dossier[optional_key]
            actual_digest = hashlib.sha256(json.dumps(canonical, ensure_ascii=False, sort_keys=True, separators=(",", ":")).encode("utf-8")).hexdigest()
            if actual_digest != digest:
                findings.append(_finding("snapshot_fingerprint_mismatch", "high", "research",
                    "Kutatási snapshot ellenőrzőösszeg-eltérés", "A dossier tartalma nem egyezik a tárolt SHA-256 lenyomattal.",
                    "company_research_snapshot", row.get("snapshot_id", "")))

    for lead in leads:
        lead_id = str(lead.get("id") or "")
        timestamp = latest_snapshot.get(lead_id)
        if timestamp and timestamp < stale_before:
            age_days = (now - timestamp).days
            findings.append(_finding("stale_research", "medium", "research",
                "Elavult cégkutatás", f"Az utolsó kutatási snapshot {age_days} napos.",
                "lead", lead_id))

    for row in tables.get("saas_opportunities", []):
        if row.get("scoring_status") == "scored":
            dimensions = (
                "score_problem_evidence", "score_business_value",
                "score_willingness_to_pay", "score_feasibility",
                "score_reusability", "score_risk", "assessment_confidence",
            )
            if any(row.get(field) is None for field in dimensions) or row.get("weighted_score") is None:
                findings.append(_finding("incomplete_scored_opportunity", "critical", "statuses",
                    "Hiányos pontozott lehetőség", "A scored állapotú SaaS-lehetőség pontozási mezői hiányosak.",
                    "saas_opportunity", row.get("id", "")))

    for table, table_info in status.items():
        if not table_info.get("available"):
            findings.append(_finding("schema_unavailable", "medium", "schema",
                f"Nem ellenőrizhető tábla: {table}",
                "A tábla vagy a kért oszlopok nem érhetők el; az adott ellenőrzés kimaradt. "
                f"Hibaosztály: {table_info.get('error', 'unknown')}.",
                "table", table))

    if any(item.get("truncated") for item in status.values()):
        findings.append(_finding("scan_truncated", "medium", "coverage",
            "Az ellenőrzés rekordszáma korlátozott", f"Legalább egy tábla elérte a {row_limit} soros vizsgálati korlátot.",
            "database", ""))

    severity_order = {"critical": 0, "high": 1, "medium": 2, "low": 3}
    findings.sort(key=lambda item: (severity_order.get(item["severity"], 9), item["category"], item["code"]))
    counts = {level: sum(item["severity"] == level for item in findings)
              for level in ("critical", "high", "medium", "low")}
    available_tables = sum(bool(item.get("available")) for item in status.values())
    return {
        "scanned_at": now.isoformat(),
        "rows_scanned": sum(int(item.get("rows", 0)) for item in status.values()),
        "tables_available": available_tables,
        "tables_total": len(status),
        "truncated": any(item.get("truncated") for item in status.values()),
        "counts": counts,
        "findings": findings,
        "table_status": status,
    }


def run_data_quality_guardian(db: Any, *, limit: int = MAX_ROWS,
                              stale_after_days: int = STALE_RESEARCH_DAYS,
                              now: datetime | None = None) -> dict[str, Any]:
    """Read bounded, explicitly selected columns and analyze them; never writes."""
    if db is None or not callable(getattr(db, "table", None)):
        raise ValueError("A database client is required.")
    if isinstance(limit, bool) or not isinstance(limit, int) or not 1 <= limit <= MAX_ROWS:
        raise ValueError(f"limit must be between 1 and {MAX_ROWS}.")
    tables: dict[str, list[dict[str, Any]]] = {}
    table_status: dict[str, dict[str, Any]] = {}
    for table, columns in TABLE_COLUMNS.items():
        rows, status = _fetch_table(db, table, columns, limit, TABLE_ORDER.get(table, ()))
        tables[table] = rows
        table_status[table] = status
    for key, (table, columns) in OPTIONAL_COLUMN_QUERIES.items():
        score_rows, score_status = _fetch_table(db, table, columns, limit, ("id",))
        score_status["rows"] = 0
        table_status[key] = score_status
        if score_status["available"]:
            scores_by_id = {str(row.get("id")): row for row in score_rows if row.get("id")}
            for row in tables.get(table, []):
                row.update(scores_by_id.get(str(row.get("id")), {}))
    return analyze_data_quality(
        tables, table_status, now=now,
        stale_after_days=stale_after_days, row_limit=limit,
    )


@st.fragment(run_every=900)
def render_data_quality_guardian_page(db: Any) -> None:
    """Render a read-only scan that refreshes every 15 minutes while the page is open."""
    render_page_header("JARVIS Data Quality Guardian", "Olvasási célú adatminőségi ellenőrzés. A Guardian nem javít, nem töröl és nem módosít üzleti rekord.", "ADATGOVERNANCIA / MINŐSÉGELLENŐRZÉS", streamlit_api=st)
    st.button("Ellenőrzés futtatása", key="data_quality_guardian_run")
    with st.spinner("Üzleti adatok konzisztenciájának ellenőrzése…"):
        report = run_data_quality_guardian(db)
    st.session_state["_jarvis_data_quality_report"] = report

    counts = report["counts"]
    render_summary_metrics(
        [
            ("Kritikus", counts["critical"]),
            ("Magas", counts["high"]),
            ("Közepes", counts["medium"]),
            ("Vizsgált sor", report["rows_scanned"]),
        ],
        streamlit_api=st,
        min_card_width=165,
    )
    st.caption(
        f"Utolsó vizsgálat: {report['scanned_at']} · "
        f"Elérhető táblák: {report['tables_available']}/{report['tables_total']}"
    )
    if report["truncated"]:
        st.warning("A vizsgálat legalább egy táblánál elérte a rekordszám-korlátot; az eredmény nem teljes körű.")
    if report["findings"]:
        st.warning(f"{len(report['findings'])} adatminőségi jelzés található.")
        findings = report["findings"]
        filter_col, category_col, search_col = st.columns([1, 1.1, 1.7], gap="medium")
        with filter_col:
            severities = sorted({
                str(item.get("severity") or "")
                for item in findings if item.get("severity")
            })
            selected_severity = st.selectbox(
                "Súlyosság",
                ["Összes", *severities],
                key="data_quality_severity_filter",
            )
        with category_col:
            categories = sorted({
                str(item.get("category") or "")
                for item in findings if item.get("category")
            })
            selected_category = st.selectbox(
                "Terület",
                ["Összes", *categories],
                key="data_quality_category_filter",
            )
        with search_col:
            finding_search = st.text_input(
                "Jelzések keresése",
                placeholder="Cím, rekordazonosító vagy részlet…",
                key="data_quality_finding_search",
            ).strip().casefold()
        visible_findings = [
            item for item in findings
            if (selected_severity == "Összes" or item.get("severity") == selected_severity)
            and (selected_category == "Összes" or item.get("category") == selected_category)
            and (
                not finding_search
                or finding_search in " ".join(str(value) for value in item.values()).casefold()
            )
        ]
        st.caption(f"{len(visible_findings)} / {len(findings)} jelzés megjelenítve")
        if visible_findings:
            st.dataframe(visible_findings, hide_index=True, width="stretch")
        else:
            st.info("Nincs a szűrésnek megfelelő adatminőségi jelzés.")
    else:
        st.success("A vizsgált adatokban nem találtam eltérést.")
    with st.expander("Tábla-hozzáférés és vizsgálati lefedettség"):
        st.dataframe([
            {"Tábla": table, "Elérhető": info["available"],
             "Sor": info["rows"], "Korlátos": info["truncated"],
             "Hibaosztály": info.get("error", "")}
            for table, info in report["table_status"].items()
        ], hide_index=True, width="stretch")
