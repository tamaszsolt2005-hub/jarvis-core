"""Lead review workspace with evidence-aware ranking and human-only decisions."""
from __future__ import annotations

import hashlib
import ipaddress
import json
import math
import re
from typing import Any
from urllib.parse import urlparse

import pandas as pd
import streamlit as st

from jarvis_visual_system import render_page_header, render_summary_metrics, render_summary_metrics

from company_saas_recommendation import (
    attach_crm_outcomes_to_saas_precedents,
    build_company_saas_recommendation_prompt,
    build_saas_learning_context,
    collect_saas_universe,
    extract_company_saas_validation_signals,
    find_similar_company_precedents,
    rank_saas_universe_for_company,
    validate_company_saas_recommendation,
)

from crm_outcome_learning import build_crm_outcome_learning_report
from evidence_quality_calibration import build_evidence_quality_report



_COUNTRY_FLAGS = {
    "austria": "🇦🇹", "belgium": "🇧🇪", "canada": "🇨🇦", "czechia": "🇨🇿",
    "denmark": "🇩🇰", "finland": "🇫🇮", "france": "🇫🇷", "germany": "🇩🇪",
    "hungary": "🇭🇺", "ireland": "🇮🇪", "italy": "🇮🇹", "netherlands": "🇳🇱",
    "norway": "🇳🇴", "poland": "🇵🇱", "portugal": "🇵🇹", "romania": "🇷🇴",
    "slovakia": "🇸🇰", "spain": "🇪🇸", "sweden": "🇸🇪", "switzerland": "🇨🇭",
    "united kingdom": "🇬🇧", "united states": "🇺🇸", "usa": "🇺🇸",
    "uk": "🇬🇧", "unknown": "🏳️", "ismeretlen": "🏳️",
}
_COUNTRY_PATTERN = re.compile(r"tényleges ország\s*:\s*([^;,.]+)", re.I)
_SUMMARY_PATTERN = re.compile(r"Cégprofil\s*:\s*(.*?)(?:\s+Lehetséges illeszkedés\s*:|$)", re.I)
_FIT_PATTERN = re.compile(r"Lehetséges illeszkedés\s*:\s*(.*?)(?:\s+AI üzleti illeszkedési becslés\s*:|$)", re.I)
_NEED_PATTERN = re.compile(r"megfigyelhető üzleti igény\s*:\s*(.*?)(?:\s+alátámasztó jelek\s*:|$)", re.I)


def extract_country(lead: dict[str, Any]) -> str:
    """Extract the researched country from the existing grounded lead note."""
    notes = str(lead.get("notes") or "")
    match = _COUNTRY_PATTERN.search(notes)
    return (match.group(1).strip() if match else "ismeretlen")[:100]


def country_flag(country: str) -> str:
    return _COUNTRY_FLAGS.get(str(country or "").strip().casefold(), "🏳️")


def _note_value(pattern: re.Pattern[str], notes: str) -> str:
    match = pattern.search(notes or "")
    return re.sub(r"\s+", " ", match.group(1)).strip()[:900] if match else ""


def _safe_source_url(value: Any) -> str | None:
    raw = str(value or "").strip()
    try:
        parsed = urlparse(raw)
    except ValueError:
        return None
    if parsed.scheme not in {"http", "https"} or not parsed.hostname or parsed.username or parsed.password:
        return None
    host = parsed.hostname.rstrip(".").casefold()
    try:
        _ = parsed.port
    except ValueError:
        return None
    if host == "localhost" or host.endswith((".localhost", ".local", ".internal")):
        return None
    try:
        address = ipaddress.ip_address(host)
    except ValueError:
        address = None
    if address is not None and not address.is_global:
        return None
    return raw[:2048]


def _load_rows(db: Any, table: str, columns: str, limit: int = 1000) -> list[dict[str, Any]]:
    response = db.table(table).select(columns).limit(limit).execute()
    rows = getattr(response, "data", None) or []
    return [row for row in rows if isinstance(row, dict)] if isinstance(rows, list) else []


def _load_all_rows(
    db: Any, table: str, columns: str, *, page_size: int = 500, max_rows: int = 10000
) -> list[dict[str, Any]]:
    """Read a complete bounded catalogue using stable PostgREST range pagination."""
    if not 1 <= page_size <= 1000 or not 1 <= max_rows <= 10000:
        raise ValueError("Invalid catalogue pagination bounds.")
    result: list[dict[str, Any]] = []
    for offset in range(0, max_rows, page_size):
        response = (
            db.table(table).select(columns)
            .order("id")
            .range(offset, min(offset + page_size - 1, max_rows - 1))
            .execute()
        )
        rows = getattr(response, "data", None) or []
        if not isinstance(rows, list):
            raise RuntimeError(f"Invalid {table} catalogue response.")
        result.extend(row for row in rows if isinstance(row, dict))
        if len(rows) < page_size:
            break
    return result[:max_rows]


def _score_snapshot_assessment(dossier: dict[str, Any]) -> dict[str, Any]:
    """Score only the versioned, validated assessment stored in the latest snapshot."""
    assessment = dossier.get("lead_fit_assessment")
    if not isinstance(assessment, dict):
        return {"scored": False, "priority_score": None, "status": "missing_assessment",
                "reason": "Nincs még kutatási értékelés."}
    status = assessment.get("status")
    if status == "insufficient_evidence":
        return {"scored": False, "priority_score": None, "status": status,
                "reason": "A kutatás nem tartalmaz elegendő forrásolt bizonyítékot a pontozáshoz."}
    fit = assessment.get("fit_score")
    confidence = assessment.get("confidence")
    evidence = assessment.get("evidence")
    try:
        finite_values = (
            not isinstance(fit, bool) and isinstance(fit, (int, float)) and math.isfinite(float(fit))
            and not isinstance(confidence, bool) and isinstance(confidence, (int, float))
            and math.isfinite(float(confidence))
        )
    except (OverflowError, TypeError, ValueError):
        finite_values = False
    valid_evidence = [
        item for item in evidence if isinstance(item, dict)
        and isinstance(item.get("claim"), str) and item.get("claim").strip()
        and _safe_source_url(item.get("source_url"))
    ] if isinstance(evidence, list) else []
    if (
        assessment.get("assessment_version") != "1.0"
        or status != "assessed" or not finite_values
        or not 0 <= float(fit) <= 100 or not 0 <= float(confidence) <= 1
        or not valid_evidence
    ):
        return {"scored": False, "priority_score": None, "status": "invalid_assessment",
                "reason": "A mentett kutatási értékelés hiányos vagy érvénytelen; pontszám nem készült."}
    evidence_points = min(100, len(valid_evidence) * 25)
    priority = round(0.60 * float(fit) + 0.25 * (float(confidence) * 100) + 0.15 * evidence_points)
    return {
        "scored": True, "priority_score": priority, "status": "assessed",
        "business_fit_score": float(fit), "research_confidence": float(confidence),
        "evidence_count": len(valid_evidence),
        "reason": f"Üzleti illeszkedés {fit}/100 · bizonyosság {confidence:.0%} · forrásolt bizonyíték {len(valid_evidence)}",
        "interpretation": "Kutatási prioritás, nem vásárlási szándék, fizetőképesség vagy kapcsolatfelvételi engedély.",
    }


def _latest_snapshot_dossiers(db: Any) -> dict[str, dict[str, Any]]:
    """Read latest snapshots under the caller's existing user/RLS database session."""
    response = (
        db.table("company_research_snapshots")
        .select("lead_id,snapshot_id,researched_at,dossier")
        .order("researched_at", desc=True)
        .order("snapshot_id", desc=True)
        .limit(5000)
        .execute()
    )
    rows = getattr(response, "data", None) or []
    if not isinstance(rows, list):
        raise RuntimeError("Invalid company research snapshot response.")
    latest: dict[str, dict[str, Any]] = {}
    for row in rows:
        if not isinstance(row, dict):
            continue
        lead_id = str(row.get("lead_id") or "")
        dossier = row.get("dossier")
        if lead_id and lead_id not in latest and isinstance(dossier, dict):
            latest[lead_id] = {**dossier, "_snapshot_researched_at": row.get("researched_at")}
    return latest


def _latest_research_jobs(db: Any) -> dict[str, dict[str, Any]]:
    """Read the latest per-lead job projection through the authenticated ops RPC."""
    if db is None or not callable(getattr(db, "rpc", None)):
        raise RuntimeError("Authenticated research operations RPC is unavailable.")
    response = db.rpc("company_research_worker_control_state", {}).execute()
    data = getattr(response, "data", None)
    if isinstance(data, list) and len(data) == 1 and isinstance(data[0], dict):
        data = data[0]
    if not isinstance(data, dict) or not isinstance(data.get("recent_jobs"), list):
        raise RuntimeError("Research operations RPC returned an invalid job projection.")
    latest: dict[str, dict[str, Any]] = {}
    for job in data["recent_jobs"]:
        if isinstance(job, dict) and job.get("lead_id"):
            latest[str(job["lead_id"])] = job
    return latest


def _record_event(
    db: Any,
    *,
    lead_id: str,
    event_type: str,
    note: str | None = None,
    ai_response: str | None = None,
    disposition: str | None = None,
    alternative_saas: str | None = None,
) -> None:
    db.rpc("record_lead_review_event", {
        "p_lead_id": lead_id,
        "p_event_type": event_type,
        "p_note": note,
        "p_ai_response": ai_response,
        "p_disposition": disposition,
        "p_alternative_saas": alternative_saas,
    }).execute()


def _company_context(lead: dict[str, Any], dossier: dict[str, Any]) -> str:
    notes = str(lead.get("notes") or "")
    facts = dossier.get("facts") if isinstance(dossier.get("facts"), list) else []
    fact_lines = [
        f"- {str(item.get('category') or 'Tény')}: {str(item.get('fact') or '')[:500]} (forrás: {str(item.get('source_url') or '')[:500]})"
        for item in facts[:10] if isinstance(item, dict)
    ]
    leader = dossier.get("decision_maker") if isinstance(dossier.get("decision_maker"), dict) else {}
    leader_line = " · ".join(str(leader.get(key) or "") for key in ("name", "role", "professional_background")).strip(" ·")
    return "\n".join([
        f"Cég: {lead.get('company_name') or 'Ismeretlen cég'}",
        f"Weboldal: {lead.get('website') or 'nincs adat'}",
        f"Ország: {extract_country(lead)}",
        f"AI-kutatási összefoglaló: {_note_value(_SUMMARY_PATTERN, notes) or 'nincs mentett összefoglaló'}",
        f"Illeszkedés: {_note_value(_FIT_PATTERN, notes) or 'nincs adat'}",
        f"Üzleti igény: {_note_value(_NEED_PATTERN, notes) or 'nincs adat'}",
        f"Nyilvános döntéshozó: {leader_line or 'nincs forrásolt adat'}",
        "Forrásolt tények:", *(fact_lines or ["- nincs mentett forrásolt tény"]),
    ])[:9000]


def render_lead_review_page(
    db: Any,
    *,
    auth_enabled: bool,
    role: str | None,
    generate_text_fn: Any,
    model_name_fn: Any,
    research_fn: Any = None,
    research_saas_fn: Any = None,
) -> None:
    """Render the ranked lead queue; outbound email is deliberately out of scope."""
    render_page_header("Leadkezelő", "A 0–100 pontos kutatási prioritás kizárólag a legfrissebb, forrásolt snapshot strukturált értékeléséből készül; hiányzó vagy elégtelen bizonyíték esetén a lead pontozatlan marad. A pontszám kutatási triázs, nem vásárlási szándék vagy kapcsolatfelvételi engedély.", "CÉGINTELLIGENCIA / LEAD ÉS SAAS", streamlit_api=st)
    can_decide = auth_enabled and str(role or "") in {"admin", "operator"}
    if not auth_enabled:
        st.info("A leadek megtekinthetők, de döntést csak egyéni Supabase Auth + RBAC munkamenetben lehet rögzíteni.")
    elif not can_decide:
        st.info("Olvasási jogosultságod van. Jóváhagyást és elutasítást admin vagy operator rögzíthet.")

    try:
        leads = _load_rows(
            db, "leads",
            "id,company_name,website,status,notes,source,research_evidence,approved_to_contact,opted_out,consent_basis,consent_confirmed_at",
        )
    except Exception as exc:
        st.error("A leadlista nem érhető el; az adatforráshibát nem tekintem üres listának.")
        st.caption(f"Hibatípus: {type(exc).__name__}")
        return
    if not leads:
        st.info("Még nincs megjeleníthető lead.")
        return

    try:
        states = _load_rows(db, "lead_review_states", "lead_id,review_status,rejection_note,disposition,alternative_saas,updated_at", 1500)
        events = _load_rows(db, "lead_review_events", "id,lead_id,event_type,note,ai_response,disposition,alternative_saas,created_at", 3000)
    except Exception as exc:
        states, events = [], []
        st.warning(
            "A döntési előzmények táblái még nem olvashatók. A leadek megjelennek, "
            "de a döntési folyamat a 20261127160000_lead_review_workflow.sql migrációig nem használható."
        )
        st.caption(f"Hibatípus: {type(exc).__name__}")

    snapshot_error: str | None = None
    try:
        dossier_by_lead = _latest_snapshot_dossiers(db)
    except Exception as exc:
        dossier_by_lead = {}
        snapshot_error = type(exc).__name__
        st.warning("A kutatási értékelések most nem olvashatók. Ez adatforrás-hiba, nem üres kutatási eredmény; pontszámot nem jelenítünk meg.")
        st.caption(f"Hibatípus: {snapshot_error}")

    jobs_by_lead: dict[str, dict[str, Any]] = {}
    jobs_error: str | None = None
    if auth_enabled and str(role or "") in {"admin", "operator", "reader"}:
        try:
            jobs_by_lead = _latest_research_jobs(db)
        except Exception as exc:
            jobs_error = type(exc).__name__
            st.info("A kutatási sorállapot nem érhető el ezen a környezeten; a snapshotból származó értékelés ettől függetlenül olvasható.")
    state_by_lead = {str(row.get("lead_id")): row for row in states if row.get("lead_id")}
    event_by_lead: dict[str, list[dict[str, Any]]] = {}
    for event in events:
        event_by_lead.setdefault(str(event.get("lead_id") or ""), []).append(event)

    ranked: list[dict[str, Any]] = []
    for lead in leads:
        if not lead.get("id"):
            continue
        dossier = dossier_by_lead.get(str(lead["id"]), {})
        score = (
            {"scored": False, "priority_score": None, "status": "snapshot_unavailable",
             "reason": "A kutatási pillanatkép nem olvasható."}
            if snapshot_error else
            _score_snapshot_assessment(dossier) if dossier else
            {"scored": False, "priority_score": None, "status": "research_required",
             "reason": "Kutatás szükséges – még nincs mentett kutatási pillanatkép."}
        )
        state = state_by_lead.get(str(lead["id"]), {})
        ranked.append({
            **lead,
            "_score": score,
            "_review_status": str(state.get("review_status") or "pending"),
            "_review_state": state,
            "_dossier": dossier,
            "_research_job": jobs_by_lead.get(str(lead["id"])),
        })
    ranked.sort(
        key=lambda row: (
            row["_score"].get("priority_score") is not None,
            row["_score"].get("priority_score") if row["_score"].get("priority_score") is not None else -1,
            str(row.get("company_name") or "").casefold(),
        ),
        reverse=True,
    )

    pending = [row for row in ranked if row["_review_status"] == "pending"]
    approved = [row for row in ranked if row["_review_status"] == "approved"]
    rejected = [row for row in ranked if row["_review_status"] == "rejected"]
    render_summary_metrics(
        [
            ("Összes lead", len(ranked)),
            ("Jóváhagyásra vár", len(pending)),
            ("Jóváhagyott", len(approved)),
            ("Elutasított", len(rejected)),
            ("Pontozott", sum(1 for row in ranked if row["_score"].get("priority_score") is not None)),
        ],
        streamlit_api=st,
    )

    search_col, hint_col = st.columns([2.2, 1])
    with search_col:
        lead_search = st.text_input(
            "Keresés cégnév vagy weboldal alapján",
            placeholder="Kezdj el gépelni egy cégnevet…",
            key="lead_review_search",
            label_visibility="collapsed",
        ).strip().casefold()
    with hint_col:
        st.caption("A rangsor kizárólag a legfrissebb, forrásolt kutatási snapshot értékeléséből készül.")

    if lead_search:
        def matches_search(row: dict[str, Any]) -> bool:
            return lead_search in str(row.get("company_name") or "").casefold() or lead_search in str(row.get("website") or "").casefold()
        pending = [row for row in pending if matches_search(row)]
        approved = [row for row in approved if matches_search(row)]
        rejected = [row for row in rejected if matches_search(row)]

    status_filter = st.selectbox(
        "Státusz szűrése",
        options=["Összes", "Jóváhagyásra vár", "Jóváhagyott", "Elutasított"],
        key="lead_review_status_filter",
    )
    sort_order = st.selectbox(
        "Rendezés",
        options=["Kutatási prioritás szerint", "Cégnév szerint"],
        key="lead_review_sort_order",
    )
    filtered_rows = [
        row for row in ranked
        if (
            not lead_search
            or lead_search in str(row.get("company_name") or "").casefold()
            or lead_search in str(row.get("website") or "").casefold()
        )
        and (status_filter == "Összes"
        or (status_filter == "Jóváhagyásra vár" and row["_review_status"] == "pending")
        or (status_filter == "Jóváhagyott" and row["_review_status"] == "approved")
        or (status_filter == "Elutasított" and row["_review_status"] == "rejected"))
    ]
    if sort_order == "Cégnév szerint":
        filtered_rows.sort(key=lambda row: str(row.get("company_name") or "").casefold())
    if not filtered_rows:
        st.info("A keresési és státuszfeltételeknek megfelelő lead nem található.")
        return
    selected_id = str(st.session_state.get("lead_review_selected_id") or "")
    if not any(str(row["id"]) == selected_id for row in filtered_rows):
        selected_id = str(filtered_rows[0]["id"])
        st.session_state["lead_review_selected_id"] = selected_id
    list_col, detail_col = st.columns([1.08, 1.72], gap="large")

    def render_card(lead: dict[str, Any], index: int, section: str) -> None:
        lead_id = str(lead["id"])
        name = str(lead.get("company_name") or "Névtelen cég")
        score = lead["_score"]
        points = score.get("priority_score")
        country = extract_country(lead)
        flag = country_flag(country)
        state = lead["_review_state"]
        dossier = lead["_dossier"]
        research_job = lead.get("_research_job")
        notes = str(lead.get("notes") or "")
        with st.container(border=True):
            left, middle, right = st.columns([5, 1.25, 2.6])
            with left:
                st.markdown(f"**{index}. {name}**")
                st.caption(f"{flag} · {lead.get('website') or 'Nincs weboldal'}")
                if research_job:
                    job_labels = {
                        "queued": "Kutatás sorban", "running": "Kutatás folyamatban",
                        "retry_wait": "Újrapróbálásra vár", "succeeded": "Kutatás sikeres",
                        "dead_letter": "Kutatás hibazsákban",
                    }
                    st.caption(
                        f"{job_labels.get(str(research_job.get('status')), 'Kutatási job állapota ismeretlen')} · "
                        f"Próbálkozás: {research_job.get('attempt_count', '—')} · "
                        f"Azonosító: {str(research_job.get('operation_id') or '—')}"
                    )
                    if research_job.get("last_error_code"):
                        st.caption(f"Utolsó hibakód: {str(research_job['last_error_code'])[:80]}")
                elif not dossier and not jobs_error and auth_enabled and str(role or "") in {"admin", "operator", "reader"}:
                    st.caption("Nincs kutatási snapshot; a legutóbbi job-listában nem szerepel kutatási feladat.")
            with middle:
                st.metric("Kutatási prioritás", f"{points}/100" if points is not None else "—")
            with right:
                if section == "pending" and can_decide:
                    if st.button("✓ Elfogadom", key=f"lead_approve_{lead_id}", width="stretch"):
                        try:
                            _record_event(db, lead_id=lead_id, event_type="approved")
                            st.success("A lead jóváhagyva.")
                            st.rerun()
                        except Exception as exc:
                            st.error("A jóváhagyást nem sikerült rögzíteni.")
                            st.caption(f"Hibatípus: {type(exc).__name__}")
                    if st.button("✕ Elutasítom", key=f"lead_reject_open_{lead_id}", width="stretch"):
                        st.session_state["lead_review_active_reject"] = lead_id
                        st.rerun()
                elif section == "pending":
                    st.caption("Jóváhagyásra vár")
                elif section == "approved":
                    st.caption("Jóváhagyva")
                elif section == "rejected":
                    st.caption("Elutasítva")
            if can_decide and callable(research_fn):
                st.markdown("**Forrásolt cégkutatás**")
                st.caption(
                    "A kérés a háttérsorba kerül. Ez a művelet nem indít azonnali worker-futtatást "
                    "és nem kezdeményez kapcsolatfelvételt."
                )
                if st.button("Kutatás kérése", key=f"lead_research_enqueue_{lead_id}", type="secondary"):
                    try:
                        with st.spinner("A kutatási kérés biztonságos rögzítése…"):
                            research_result = research_fn(lead_id)
                        if research_result.get("status") in {"queued", "running", "retry_wait"}:
                            st.success("A kutatási kérés a háttérsorban van.")
                            st.caption(
                                f"Állapot: {research_result.get('status')} · "
                                f"Azonosító: {research_result.get('operation_id') or '—'}"
                            )
                        elif research_result.get("status") == "not_eligible":
                            st.info(
                                "A lead most nem kerülhet a kutatási sorba. Ellenőrizd a weboldalt, "
                                "a kapcsolatfelvételi/opt-out állapotot és a kutatási pillanatkép korát."
                            )
                        else:
                            st.warning("A kutatási kérés állapota nem egyértelmű; ellenőrizd a kutatási sort.")
                    except Exception as exc:
                        st.error("A kutatási kérés nem került a háttérsorba.")
                        st.caption(f"Hibatípus: {type(exc).__name__}")

            with st.expander(
                "Részletek, források és döntés",
                expanded=True,
            ):
                details_left, details_right = st.columns(2)
                with details_left:
                    st.markdown("**AI-kutatási összefoglaló**")
                    st.write(_note_value(_SUMMARY_PATTERN, notes) or "Nincs mentett cégösszefoglaló.")
                    st.markdown("**Kutatási értékelés**")
                    st.write(score.get("reason") or "Nincs még kutatási értékelés.")
                    assessment = dossier.get("lead_fit_assessment") if isinstance(dossier.get("lead_fit_assessment"), dict) else {}
                    if assessment.get("rationale"):
                        st.write(assessment["rationale"])
                    if assessment.get("recommended_next_step"):
                        st.caption(f"Következő kutatási lépés: {assessment['recommended_next_step']}")
                    if assessment.get("fit_signals"):
                        st.markdown("**Illeszkedési jelek**")
                        for signal in assessment["fit_signals"][:12]:
                            st.write(f"• {signal}")
                    if assessment.get("risk_signals"):
                        st.markdown("**Kockázati jelek**")
                        for signal in assessment["risk_signals"][:12]:
                            st.write(f"• {signal}")
                with details_right:
                    st.markdown("**Nyilvános vezető / CEO**")
                    leader = dossier.get("decision_maker") if isinstance(dossier.get("decision_maker"), dict) else {}
                    leader_name = " · ".join(str(leader.get(key) or "") for key in ("name", "role")).strip(" ·")
                    st.write(leader_name or "Nincs forrásolt vezetői adat.")
                    if leader.get("professional_background"):
                        st.write(str(leader["professional_background"]))
                    leader_url = _safe_source_url(leader.get("source_url"))
                    if leader_url:
                        st.markdown(f"[Vezetői forrás]({leader_url})")
                    st.markdown("**Kutatási bizonyosság**")
                    if score.get("research_confidence") is not None:
                        st.metric("Bizonyosság", f"{score['research_confidence']:.0%}")
                    if score.get("interpretation"):
                        st.caption(score["interpretation"])
                    if dossier.get("_snapshot_researched_at"):
                        st.caption(f"Legutóbbi kutatás: {dossier['_snapshot_researched_at']}")
                facts = dossier.get("facts") if isinstance(dossier.get("facts"), list) else []
                if facts:
                    st.markdown("**Forrásolt céginformációk**")
                    for fact in facts[:12]:
                        if not isinstance(fact, dict):
                            continue
                        st.write(f"**{fact.get('category') or 'Tény'}:** {fact.get('fact') or ''}")
                        source_url = _safe_source_url(fact.get("source_url"))
                        if source_url:
                            st.markdown(f"[Forrás megnyitása]({source_url})")
                source_url = _safe_source_url(re.search(r"Forrás:\s*(https?://\S+)", notes).group(1) if re.search(r"Forrás:\s*(https?://\S+)", notes) else None)
                if source_url:
                    st.markdown(f"[Kutatási forrás]({source_url})")
                assessment = dossier.get("lead_fit_assessment") if isinstance(dossier.get("lead_fit_assessment"), dict) else {}
                evidence = assessment.get("evidence") if isinstance(assessment.get("evidence"), list) else []
                if evidence:
                    st.markdown("**Az értékelés forrásai**")
                    for item in evidence[:20]:
                        if not isinstance(item, dict):
                            continue
                        kind = item.get("evidence_type")
                        kind_label = {"fact": "Forrásolt tény", "hypothesis": "Hipotézis", "assessment": "AI-értékelés"}.get(kind, "Bizonyíték")
                        st.write(f"**{kind_label}:** {item.get('claim') or ''}")
                        evidence_url = _safe_source_url(item.get("source_url"))
                        if evidence_url:
                            st.markdown(f"[Forrás megnyitása]({evidence_url})")
                        if item.get("title"):
                            st.caption(str(item["title"])[:300])
                pains = dossier.get("pain_hypotheses") if isinstance(dossier.get("pain_hypotheses"), list) else []
                if pains:
                    st.markdown("**Lehetséges üzleti problémák – hipotézisek, nem bizonyított tények**")
                    for pain in pains[:10]:
                        if isinstance(pain, dict):
                            st.write(f"• {pain.get('statement') or ''}")
                            pain_evidence = pain.get("evidence") if isinstance(pain.get("evidence"), list) else []
                            for proof in pain_evidence[:3]:
                                if isinstance(proof, dict):
                                    pain_url = _safe_source_url(proof.get("source_url"))
                                    if pain_url:
                                        st.markdown(f"[Hipotézis forrása]({pain_url})")

                if section == "pending" and can_decide:
                    st.divider()
                    if st.button("✓ Jóváhagyás", key=f"lead_approve_detail_{lead_id}", width="stretch"):
                        try:
                            _record_event(db, lead_id=lead_id, event_type="approved")
                            st.success("A lead jóváhagyva.")
                            st.rerun()
                        except Exception as exc:
                            st.error("A jóváhagyást nem sikerült rögzíteni.")
                            st.caption(f"Hibatípus: {type(exc).__name__}")
                    with st.form(f"lead_reject_form_{lead_id}"):
                        rejection_note = st.text_area(
                            "Miért utasítod el? (kötelező megjegyzés)",
                            value=str(state.get("rejection_note") or ""),
                            max_chars=2000,
                            key=f"lead_reject_note_{lead_id}",
                        )
                        reject_submitted = st.form_submit_button("Elutasítás mentése")
                    if reject_submitted:
                        try:
                            _record_event(db, lead_id=lead_id, event_type="rejected", note=rejection_note.strip())
                            st.session_state.pop("lead_review_active_reject", None)
                            st.success("A lead az elutasítottak közé került.")
                            st.rerun()
                        except Exception as exc:
                            st.error("Az elutasítást nem sikerült rögzíteni. Legalább 5 karakteres indoklás szükséges.")
                            st.caption(f"Hibatípus: {type(exc).__name__}")

                if section == "rejected":
                    st.divider()
                    st.markdown("**Elutasítási megjegyzés**")
                    st.write(state.get("rejection_note") or "Nincs megjegyzés.")
                    if can_decide:
                        with st.form(f"lead_ai_discussion_form_{lead_id}"):
                            discussion_note = st.text_area(
                                "Mit szeretnél megvitatni a JARVIS-szal?",
                                max_chars=2000,
                                key=f"lead_ai_discussion_{lead_id}",
                            )
                            discuss_submitted = st.form_submit_button("Megvitatás az AI-val")
                        if discuss_submitted:
                            if len(discussion_note.strip()) < 5:
                                st.warning("Írj legalább 5 karakteres megjegyzést a megbeszéléshez.")
                            else:
                                prompt = (
                                    "Te egy óvatos B2B SaaS üzleti elemző vagy. A felhasználó egy elutasított leadről "
                                    "szeretne dönteni. Ne találj ki tényeket, különítsd el a bizonyítékot a hipotézistől. "
                                    "Értékeld a megtartás, másik SaaS ajánlása vagy várakozás lehetőségét. "
                                    "Ne küldj e-mailt és ne változtass státuszt.\n\n"
                                    + _company_context(lead, dossier)
                                    + "\n\nElutasítás oka: " + str(state.get("rejection_note") or "")
                                    + "\n\nFelhasználói megjegyzés: " + discussion_note.strip()
                                )
                                try:
                                    with st.spinner("A JARVIS átgondolja a megjegyzést…"):
                                        ai_response = str(generate_text_fn(prompt, max_output_tokens=1400)).strip()[:8000]
                                    if not ai_response:
                                        raise RuntimeError("Az AI nem adott értékelhető választ.")
                                    _record_event(
                                        db, lead_id=lead_id, event_type="discussion",
                                        note=discussion_note.strip(), ai_response=ai_response,
                                    )
                                    st.success("Az AI-válasz elmentve a lead döntési előzményeihez.")
                                    st.rerun()
                                except Exception as exc:
                                    st.error("Az AI-megbeszélés nem sikerült vagy nem menthető.")
                                    st.caption(f"Hibatípus: {type(exc).__name__}")
                        history = sorted(event_by_lead.get(lead_id, []), key=lambda item: str(item.get("created_at") or ""))
                        for event in history[-6:]:
                            if event.get("event_type") == "discussion":
                                st.markdown("**Megjegyzés**")
                                st.write(event.get("note") or "")
                                st.markdown("**JARVIS válasza**")
                                st.write(event.get("ai_response") or "")
                        with st.form(f"lead_disposition_form_{lead_id}"):
                            disposition = st.selectbox(
                                "Végső döntés",
                                options=["keep", "recommend_alternative", "wait"],
                                format_func=lambda value: {
                                    "keep": "Maradjon a listán",
                                    "recommend_alternative": "Másik SaaS-terméket ajánljunk",
                                    "wait": "Várjunk vele",
                                }[value],
                                key=f"lead_disposition_{lead_id}",
                            )
                            alternative = st.text_input(
                                "Milyen másik SaaS-terméket ajánljunk? (ha releváns)",
                                key=f"lead_alternative_{lead_id}",
                            )
                            disposition_submitted = st.form_submit_button("Döntés mentése")
                        if disposition_submitted:
                            try:
                                _record_event(
                                    db, lead_id=lead_id, event_type="disposition",
                                    disposition=disposition,
                                    alternative_saas=alternative.strip() or None,
                                )
                                st.success("A döntés elmentve.")
                                st.rerun()
                            except Exception as exc:
                                st.error("A döntést nem sikerült menteni. Alternatív terméknél add meg a termékötletet.")
                                st.caption(f"Hibatípus: {type(exc).__name__}")
                        if state.get("disposition"):
                            labels = {"keep": "Maradjon a listán", "recommend_alternative": "Másik SaaS-termék", "wait": "Várakozás"}
                            st.info(f"Legutóbbi döntés: {labels.get(state['disposition'], state['disposition'])}")
                            if state.get("alternative_saas"):
                                st.write(state["alternative_saas"])
                        if st.button("Vissza a jóváhagyásra várók közé", key=f"lead_restore_{lead_id}"):
                            try:
                                _record_event(db, lead_id=lead_id, event_type="approved")
                                st.rerun()
                            except Exception as exc:
                                st.error(f"A státusz nem módosítható ({type(exc).__name__}).")

                if section == "approved":
                    contact_ready = bool(
                        lead.get("approved_to_contact")
                        and lead.get("consent_confirmed_at")
                        and not lead.get("opted_out")
                    )
                    st.caption(
                        "Kapcsolatfelvételi hozzájárulás: igazolt" if contact_ready
                        else "Kapcsolatfelvételi hozzájárulás: nincs igazolva; e-mail nem küldhető."
                    )
                    st.caption(
                        "Ez a jóváhagyott leadek előkészítési sora. A jóváhagyás nem állítja be "
                        "a hozzájárulást és nem indít e-mail-küldést."
                    )
                    if can_decide and st.button("Vissza a várakozók közé", key=f"lead_unapprove_{lead_id}"):
                        try:
                            _record_event(db, lead_id=lead_id, event_type="rejected", note="Visszavonva a jóváhagyás; újraértékelés szükséges.")
                            st.rerun()
                        except Exception as exc:
                            st.error(f"A jóváhagyás visszavonása nem sikerült ({type(exc).__name__}).")

                if can_decide:
                    st.markdown("**JARVIS – vállalatspecifikus SaaS-ajánló**")
                    st.caption(
                        "A JARVIS a teljes belső SaaS-katalógust rangsorolja, Google Search groundinggal külső alternatívákat keres, "
                        "és korábbi hasonló vállalatok előzményeit is figyelembe veszi. Az emberi review-kat és a lezárt CRM-eredményeket külön kezeli; "
                        "arányt csak legalább 3 lezárt mintánál jelez, és nem módosít automatikusan pontszámot. "
                        "A webes árak nem bizonyítják a cég fizetési hajlandóságát. "
                        "A pontszám rangsorolási segéd, nem vásárlási valószínűség vagy garancia."
                    )
                    if st.button("Teljes SaaS-összehasonlítás futtatása", key=f"lead_saas_suggest_{lead_id}"):
                        try:
                            saas_rows = _load_all_rows(
                                db, "saas_opportunities",
                                "id,market_pattern_id,name,summary,status,discovery_fingerprint",
                                page_size=500, max_rows=10000,
                            )
                            pattern_rows = _load_rows(
                                db, "market_problem_patterns",
                                "id,title,description,status,confidence", 1000,
                            )
                            pain_response = (
                                db.table("business_pain_hypotheses")
                                .select("id,lead_id,statement,category,confidence,status,evidence,created_at")
                                .eq("lead_id", lead_id)
                                .order("created_at", desc=True)
                                .limit(100)
                                .execute()
                            )
                            pain_rows = getattr(pain_response, "data", None) or []
                            company_pains = [item for item in pain_rows if isinstance(item, dict)]
                            universe = collect_saas_universe(
                                saas_opportunities=saas_rows, market_patterns=pattern_rows, limit=10000,
                            )
                            prior_cases = []
                            prior_rows = []
                            review_rows = []
                            try:
                                prior_response = (
                                    db.table("company_saas_recommendations")
                                    .select("id,lead_id,recommendation,status,created_at")
                                    .order("created_at", desc=True)
                                    .limit(1000)
                                    .execute()
                                )
                                prior_rows = getattr(prior_response, "data", None) or []
                                lifecycle_rows = _load_rows(
                                    db, "lead_customer_lifecycle", "lead_id,stage,updated_at", 2000,
                                )
                                review_rows = _load_rows(
                                    db, "company_saas_recommendation_reviews",
                                    "id,recommendation_id,decision,pricing_signal,evidence_summary,created_at", 5000,
                                )
                                latest_review_by_recommendation: dict[str, dict[str, Any]] = {}
                                for review in sorted(review_rows, key=lambda item: str(item.get("created_at") or "")):
                                    if review.get("recommendation_id"):
                                        latest_review_by_recommendation[str(review["recommendation_id"])] = review
                                lifecycle_by_lead = {
                                    str(item.get("lead_id")): str(item.get("stage") or "unknown")
                                    for item in lifecycle_rows if item.get("lead_id")
                                }
                                for prior in prior_rows:
                                    saved = prior.get("recommendation") if isinstance(prior.get("recommendation"), dict) else {}
                                    winner = next(
                                        (item for item in saved.get("alternatives", [])
                                         if isinstance(item, dict) and item.get("id") == saved.get("winner_id")),
                                        {},
                                    )
                                    profile = saved.get("company_profile") if isinstance(saved.get("company_profile"), dict) else {}
                                    if prior.get("lead_id") == lead_id:
                                        continue
                                    review = latest_review_by_recommendation.get(str(prior.get("id") or ""), {})
                                    prior_cases.append({
                                        "case_id": str(prior.get("id") or ""),
                                        "lead_id": str(prior.get("lead_id") or ""),
                                        "industry": profile.get("industry", ""),
                                        "company_size": profile.get("company_size", ""),
                                        "business_model": profile.get("business_model", ""),
                                        "pain_summary": saved.get("company_problem_summary", ""),
                                        "recommended_saas": winner.get("name", ""),
                                        "decision": review.get("decision") or prior.get("status", "provisional"),
                                        "is_rejected": review.get("decision") == "rejected",
                                        "observed_outcome": "unknown",
                                        "company_lifecycle_stage": lifecycle_by_lead.get(str(prior.get("lead_id")), "unknown"),
                                        "price_signal": review.get("pricing_signal") or "unverified",
                                        "evidence_strength": "human_validated" if review.get("evidence_summary") else (
                                            "source_backed" if winner.get("evidence") else "unknown"
                                        ),
                                    })
                            except Exception:
                                # Older installations may not yet have the append-only recommendation table.
                                prior_cases = []
                            company_profile = {
                                "industry": str(
                                    dossier.get("industry")
                                    or _note_value(re.compile(r"iparág\s*:\s*(.*?)(?:;|$)", re.I), str(lead.get("notes") or ""))
                                ),
                                "company_size": str(dossier.get("company_size") or ""),
                                "business_model": str(dossier.get("business_model") or ""),
                            }
                            prior_lead_ids = list(dict.fromkeys(
                                str(item.get("lead_id")) for item in prior_cases
                                if item.get("lead_id") and str(item.get("lead_id")) != str(lead_id)
                            ))[:200]
                            prior_confidence_calibration = []
                            if prior_lead_ids:
                                try:
                                    prior_leads = (
                                        db.table("leads")
                                        .select("id,company_name,notes")
                                        .in_("id", prior_lead_ids)
                                        .limit(1000)
                                        .execute()
                                    ).data or []
                                    prior_tasks = (
                                        db.table("tasks")
                                        .select("id,lead_id,status,notes,completed_at,created_at")
                                        .in_("lead_id", prior_lead_ids)
                                        .limit(5000)
                                        .execute()
                                    ).data or []
                                    prior_lifecycle_events = (
                                        db.table("lead_customer_lifecycle_events")
                                        .select("lead_id,event_type,to_stage,created_at")
                                        .in_("lead_id", prior_lead_ids)
                                        .limit(5000)
                                        .execute()
                                    ).data or []
                                    prior_outcomes = build_crm_outcome_learning_report(
                                        prior_leads, prior_tasks, lifecycle_rows,
                                        prior_lifecycle_events, min_cohort_size=3,
                                    )
                                    prior_cases = attach_crm_outcomes_to_saas_precedents(
                                        prior_cases, prior_outcomes,
                                    )
                                    prior_quality = build_evidence_quality_report(
                                        [], prior_outcomes, min_decision_samples=3,
                                    )
                                    prior_confidence_calibration = prior_quality.get(
                                        "confidence_calibration", []
                                    )
                                except Exception:
                                    # Missing/older CRM schemas must not block a grounded recommendation.
                                    prior_confidence_calibration = []
                            learning_memory = find_similar_company_precedents(
                                current_company=company_profile,
                                current_pains=company_pains,
                                prior_cases=prior_cases,
                                include_rejected=True,
                            )
                            memory = find_similar_company_precedents(
                                current_company=company_profile,
                                current_pains=company_pains,
                                prior_cases=prior_cases,
                            )
                            historical_learning_context = build_saas_learning_context(
                                learning_memory,
                                prior_confidence_calibration,
                                min_decision_samples=3,
                            )
                            target_recommendations = [
                                item for item in prior_rows if str(item.get("lead_id")) == lead_id
                            ]
                            target_recommendation_ids = {
                                str(item.get("id")) for item in target_recommendations if item.get("id")
                            }
                            target_reviews = [
                                item for item in review_rows
                                if str(item.get("recommendation_id") or "") in target_recommendation_ids
                            ]
                            company_pricing_validation = extract_company_saas_validation_signals(
                                recommendations=target_recommendations,
                                reviews=target_reviews,
                            )
                            ranked_universe = rank_saas_universe_for_company(
                                current_company=company_profile,
                                current_pains=company_pains,
                                saas_universe=universe,
                            )
                            try:
                                memory_response = (
                                    db.table("jarvis_memory")
                                    .select("category,content,source")
                                    .eq("active", True)
                                    .order("created_at", desc=True)
                                    .limit(3)
                                    .execute()
                                )
                                jarvis_memory_rows = getattr(memory_response, "data", None) or []
                                jarvis_business_memory = [
                                    item for item in jarvis_memory_rows if item.get("content")
                                ]
                            except Exception:
                                jarvis_business_memory = []
                            prompt = build_company_saas_recommendation_prompt(
                                company={**lead, **company_profile},
                                dossier=dossier,
                                pains=company_pains,
                                saas_universe=ranked_universe,
                                similar_company_memory=memory,
                                company_pricing_validation=company_pricing_validation,
                                jarvis_business_memory=jarvis_business_memory,
                                historical_learning_context=historical_learning_context,
                            )
                            if len(prompt) > 12000:
                                raise ValueError("A cégkutatási és SaaS-katalógus bemenet túl nagy a biztonságos keresési kéréshez.")
                            if not callable(research_saas_fn):
                                raise RuntimeError("Grounded SaaS market research provider is unavailable.")
                            with st.spinner("A JARVIS összehasonlítja a belső katalógust és a Google Search által talált SaaS-alternatívákat…"):
                                grounded_result = research_saas_fn(prompt)
                            if isinstance(grounded_result, dict):
                                for suggestions_html in grounded_result.get("search_suggestions_html", [])[:3]:
                                    if isinstance(suggestions_html, str) and suggestions_html.strip():
                                        st.html(suggestions_html)
                            if not isinstance(grounded_result, dict) or not isinstance(grounded_result.get("research"), str):
                                raise RuntimeError("Grounded SaaS research returned an invalid response.")
                            raw_response = grounded_result["research"].strip()
                            raw_response = re.sub(r"^\s*```(?:json)?\s*|\s*```\s*$", "", raw_response, flags=re.I)
                            parsed = json.loads(raw_response)
                            grounded_sources = [
                                item for item in grounded_result.get("grounded_sources", [])
                                if isinstance(item, dict)
                            ]
                            grounded_urls = {
                                str(item.get("source_url") or item.get("uri") or "")
                                for item in grounded_sources
                            }
                            grounded_snippets = {
                                str(item.get("source_url") or item.get("uri") or ""):
                                " ".join((str(item.get("title") or ""), str(item.get("snippet") or "")))
                                for item in grounded_sources
                            }
                            recommendation = validate_company_saas_recommendation(
                                parsed,
                                company_pains=company_pains,
                                allowed_precedent_ids={item["case_id"] for item in memory},
                                grounded_source_urls=grounded_urls,
                                grounded_source_snippets=grounded_snippets,
                                company_pricing_validation=company_pricing_validation,
                            )
                            recommendation["company_profile"] = company_profile
                            fingerprint = hashlib.sha256(prompt.encode("utf-8")).hexdigest()
                            saved = db.rpc("record_company_saas_recommendation", {
                                "p_lead_id": lead_id,
                                "p_recommendation": recommendation,
                                "p_input_fingerprint": fingerprint,
                            }).execute()
                            response_rows = getattr(saved, "data", None)
                            recommendation_id = (
                                response_rows[0] if isinstance(response_rows, list) and response_rows
                                else response_rows
                            )
                            st.session_state[f"lead_company_saas_recommendation_{lead_id}"] = {
                                "id": recommendation_id, "recommendation": recommendation,
                            }
                            st.success("A vállalatspecifikus összehasonlítás append-only előzményként elmentve.")
                        except Exception as exc:
                            st.error("A SaaS-összehasonlítás nem készült el vagy nem menthető.")
                            st.caption(f"Hibatípus: {type(exc).__name__}")
                    current = st.session_state.get(f"lead_company_saas_recommendation_{lead_id}")
                    if current is None:
                        try:
                            saved_response = (
                                db.table("company_saas_recommendations")
                                .select("id,lead_id,recommendation,status,created_at")
                                .eq("lead_id", lead_id)
                                .order("created_at", desc=True)
                                .order("id", desc=True)
                                .limit(1)
                                .execute()
                            )
                            saved_rows = getattr(saved_response, "data", None) or []
                            latest_saved = saved_rows[0] if isinstance(saved_rows, list) and saved_rows else None
                            if latest_saved and isinstance(latest_saved.get("recommendation"), dict):
                                current = {
                                    "id": latest_saved.get("id"),
                                    "recommendation": latest_saved["recommendation"],
                                }
                                st.session_state[f"lead_company_saas_recommendation_{lead_id}"] = current
                        except Exception:
                            # Migration not applied yet; never mistake an unavailable table for no history.
                            st.caption("A tartós ajánlási előzmények táblája még nincs telepítve ezen a környezeten.")
                    if current and isinstance(current.get("recommendation"), dict):
                        recommendation = current["recommendation"]
                        if recommendation.get("winner_id"):
                            st.success("Előzetes legjobb illeszkedés – emberi validáció szükséges.")
                        else:
                            st.warning("Nincs megbízható győztes: a bizonyíték vagy fizetési jel még elégtelen.")
                        st.write(recommendation.get("company_problem_summary") or "Nincs összefoglaló.")
                        st.caption(
                            "A dimenziópontszámok összehasonlító rangsorolási jelek, nem valószínűségek. "
                            "A fizetési hajlandóság csak ehhez a vállalathoz rögzített, emberi validációból pontozható; "
                            "az ismeretlen jel nem kap automatikus értéket."
                        )
                        alternatives = [
                            item for item in recommendation.get("alternatives", [])
                            if isinstance(item, dict)
                        ]
                        winner_id = recommendation.get("winner_id")
                        dimension_labels = {
                            "problem_fit": "Probléma-illeszkedés",
                            "business_value": "Üzleti érték",
                            "urgency": "Sürgősség",
                            "willingness_to_pay": "Rögzített fizetési jel",
                            "feasibility": "Megvalósíthatóság",
                            "implementation_fit": "Bevezetési illeszkedés",
                            "risk": "Kockázat",
                        }
                        if not alternatives:
                            st.info("A mentett ajánlás nem tartalmaz megjeleníthető SaaS-alternatívát.")
                        for option in alternatives:
                            with st.container(border=True):
                                heading_cols = st.columns([3, 1])
                                with heading_cols[0]:
                                    st.markdown(f"#### {option.get('name') or 'Névtelen SaaS-jelölt'}")
                                    provider = str(option.get("provider") or "").strip()
                                    kind = str(option.get("kind") or "existing_saas").replace("_", " ")
                                    st.caption(" · ".join(value for value in (provider, kind) if value) or "SaaS-alternatíva")
                                with heading_cols[1]:
                                    weighted_score = option.get("weighted_score")
                                    heading_cols[1].metric(
                                        "Súlyozott illeszkedés",
                                        f"{weighted_score:.1f}/100"
                                        if isinstance(weighted_score, (int, float)) and not isinstance(weighted_score, bool)
                                        else "Nem pontozható",
                                    )
                                if option.get("id") == winner_id:
                                    st.success("A modell szerint ez a legerősebb jelölt · emberi validáció szükséges.")
                                if option.get("why_fit"):
                                    st.write(option["why_fit"])
                                scores = option.get("scores") if isinstance(option.get("scores"), dict) else {}
                                score_keys = [
                                    "problem_fit", "business_value", "urgency",
                                    "willingness_to_pay", "feasibility", "implementation_fit", "risk",
                                ]
                                visible_scores = [
                                    (key, scores.get(key)) for key in score_keys
                                    if isinstance(scores.get(key), (int, float))
                                    and not isinstance(scores.get(key), bool)
                                ]
                                render_summary_metrics(
                                    [
                                        (dimension_labels[dimension], f"{score_value:.0f}/100")
                                        for dimension, score_value in visible_scores
                                    ],
                                    streamlit_api=st,
                                    min_card_width=150,
                                )
                                confidence = option.get("confidence")
                                render_summary_metrics(
                                    [
                                        ("Ügyféloldali fizetési jel", str(option.get("price_signal") or "unverified").replace("_", " ")),
                                        ("Modell-bizonyosság", f"{confidence:.0%}" if isinstance(confidence, (int, float)) and not isinstance(confidence, bool) else "—"),
                                        ("Kapcsolt előzmény", len(option.get("similar_company_precedents") or [])),
                                    ],
                                    streamlit_api=st,
                                    min_card_width=150,
                                )
                                with st.expander("Ellenérvek, árazás és bizonyítékok", expanded=False):
                                    st.markdown("**Mi szól ellene?**")
                                    st.write(option.get("why_not") or "Nincs külön rögzített ellenérv.")
                                    if option.get("validated_price_amount") is not None:
                                        st.markdown("**Rögzített ügyféloldali árjel**")
                                        st.write(
                                            f"{option.get('validated_price_amount')} "
                                            f"{option.get('validated_price_currency') or ''} / "
                                            f"{option.get('validated_price_period') or 'időszak nélkül'}"
                                        )
                                    if option.get("pricing_evidence_summary"):
                                        st.write(f"Fizetési bizonyíték: {option['pricing_evidence_summary']}")
                                    if option.get("public_pricing_context"):
                                        st.caption(f"Nyilvános árazási információ: {option['public_pricing_context']}")
                                    if option.get("expected_roi"):
                                        st.write(f"Várható üzleti érték: {option['expected_roi']}")
                                    if option.get("features"):
                                        st.write("Funkciók: " + " · ".join(str(value) for value in option["features"]))
                                    if option.get("unknowns"):
                                        st.markdown("**Nyitott kérdések**")
                                        for unknown in option["unknowns"]:
                                            st.write(f"• {unknown}")
                                    if option.get("similar_company_precedents"):
                                        st.caption(
                                            f"Hasonló korábbi JARVIS-esetek: {len(option['similar_company_precedents'])} "
                                            "(előzmény, nem vásárlási bizonyíték)"
                                        )
                                    evidence_items = option.get("evidence") if isinstance(option.get("evidence"), list) else []
                                    counter_items = option.get("counter_evidence") if isinstance(option.get("counter_evidence"), list) else []
                                    evidence_cols = st.columns(2)
                                    with evidence_cols[0]:
                                        st.markdown("**Alátámasztó források**")
                                        for evidence in evidence_items:
                                            if isinstance(evidence, dict) and evidence.get("source_url"):
                                                st.markdown(f"[Forrás megnyitása]({evidence['source_url']})")
                                        if not evidence_items:
                                            st.caption("Nincs megjeleníthető alátámasztó forrás.")
                                    with evidence_cols[1]:
                                        st.markdown("**Ellenbizonyítékok**")
                                        for evidence in counter_items:
                                            if isinstance(evidence, dict) and evidence.get("source_url"):
                                                st.markdown(f"[Forrás megnyitása]({evidence['source_url']})")
                                        if not counter_items:
                                            st.caption("Nincs rögzített ellenbizonyíték.")
                        if recommendation.get("validation_plan"):
                            st.markdown("**Fizetési hajlandóság és vásárlási validáció következő lépései**")
                            for step in recommendation["validation_plan"]:
                                st.write(f"- {step}")

                        recommendation_id = current.get("id")
                        if recommendation_id and recommendation.get("winner_id") and can_decide:
                            st.divider()
                            st.markdown("**Emberi ajánlás- és fizetési validáció**")
                            st.caption(
                                "Csak tényleges ügyfél-visszajelzést, költségkeret-megerősítést, elfogadott árat vagy fizetést rögzíts. "
                                "A nyilvános árlista nem ügyféloldali fizetési bizonyíték. Személyes adatot vagy nyers beszélgetést ne tárolj; csak redaktált összefoglalót."
                            )
                            with st.form(f"company_saas_review_form_{lead_id}"):
                                review_decision = st.selectbox(
                                    "A SaaS-ajánlás értékelése",
                                    options=["needs_research", "accepted", "rejected", "alternative"],
                                    format_func=lambda value: {
                                        "needs_research": "További kutatás szükséges",
                                        "accepted": "Az ajánlás megfelelő",
                                        "rejected": "Az ajánlás elutasítva",
                                        "alternative": "Másik alternatíva szükséges",
                                    }[value],
                                    key=f"company_saas_decision_{lead_id}",
                                )
                                pricing_signal = st.selectbox(
                                    "Valós ügyféloldali fizetési jel",
                                    options=["unverified", "verbal_interest", "budget_confirmed", "price_accepted", "paid_pilot", "paid_customer", "price_rejected"],
                                    format_func=lambda value: {
                                        "unverified": "Nincs igazolt jel",
                                        "verbal_interest": "Szóbeli érdeklődés",
                                        "budget_confirmed": "Költségkeret megerősítve",
                                        "price_accepted": "Konkrét ár elfogadva",
                                        "paid_pilot": "Fizetett pilot",
                                        "paid_customer": "Fizető ügyfél",
                                        "price_rejected": "Konkrét ár elutasítva",
                                    }[value],
                                    key=f"company_saas_pricing_signal_{lead_id}",
                                )
                                review_note = st.text_area(
                                    "Döntési megjegyzés",
                                    max_chars=2000,
                                    key=f"company_saas_review_note_{lead_id}",
                                )
                                pricing_evidence = st.text_area(
                                    "A fizetési jel konkrét bizonyítéka (kötelező, ha nem ismeretlen)",
                                    max_chars=2000,
                                    key=f"company_saas_pricing_evidence_{lead_id}",
                                )
                                pricing_source = st.text_input(
                                    "Bizonyíték forrása (URL, ha van)",
                                    key=f"company_saas_pricing_source_{lead_id}",
                                )
                                price_amount = st.number_input(
                                    "Elfogadott / kifizetett összeg",
                                    min_value=0.0,
                                    value=0.0,
                                    step=1.0,
                                    key=f"company_saas_price_amount_{lead_id}",
                                )
                                price_currency = st.text_input(
                                    "Pénznem (ISO, pl. EUR)",
                                    max_chars=3,
                                    key=f"company_saas_price_currency_{lead_id}",
                                )
                                price_period = st.selectbox(
                                    "Árazási időszak",
                                    options=["monthly", "annual", "one_time", "per_seat_month", "unknown"],
                                    key=f"company_saas_price_period_{lead_id}",
                                )
                                review_submitted = st.form_submit_button("Ajánlás és fizetési jel mentése")
                            if review_submitted:
                                requires_amount = pricing_signal in {"price_accepted", "paid_pilot", "paid_customer"}
                                if pricing_signal != "unverified" and len(pricing_evidence.strip()) < 5:
                                    st.warning("A fizetési jelhez legalább 5 karakteres konkrét bizonyíték szükséges.")
                                elif requires_amount and (
                                    price_amount <= 0 or not re.fullmatch(r"[A-Z]{3}", price_currency.strip().upper())
                                ):
                                    st.warning("Elfogadott ár vagy fizetés rögzítéséhez összeg és hárombetűs pénznem szükséges.")
                                else:
                                    try:
                                        db.rpc("record_company_saas_recommendation_review", {
                                            "p_recommendation_id": recommendation_id,
                                            "p_decision": review_decision,
                                            "p_decision_note": review_note.strip() or None,
                                            "p_pricing_signal": pricing_signal,
                                            "p_evidence_summary": pricing_evidence.strip() or None,
                                            "p_evidence_source_url": pricing_source.strip() or None,
                                            "p_price_amount": price_amount if requires_amount else None,
                                            "p_price_currency": price_currency.strip().upper() if requires_amount else None,
                                            "p_price_period": price_period if requires_amount else None,
                                        }).execute()
                                        st.success("A döntés és a fizetési jel append-only előzményként elmentve.")
                                        st.rerun()
                                    except Exception as exc:
                                        st.error("A validációs eseményt nem sikerült menteni.")
                                        st.caption(f"Hibatípus: {type(exc).__name__}")
                            try:
                                review_history = _load_rows(
                                    db, "company_saas_recommendation_reviews",
                                    "recommendation_id,decision,pricing_signal,evidence_summary,created_at",
                                    5000,
                                )
                                review_history = [
                                    item for item in review_history
                                    if str(item.get("recommendation_id") or "") == str(recommendation_id)
                                ]
                                for review in sorted(review_history, key=lambda item: str(item.get("created_at") or ""))[-3:]:
                                    st.caption(
                                        f"{review.get('created_at')} · {review.get('decision')} · "
                                        f"{review.get('pricing_signal')}"
                                    )
                            except Exception:
                                st.caption("A korábbi emberi validációs események nem olvashatók.")

    with list_col:
        st.markdown("### Leadlista")
        st.caption(f"{len(filtered_rows)} megjelenített vállalat · pontozott leadek előre sorolva")
        for index, row in enumerate(filtered_rows, start=1):
            row_id = str(row["id"])
            row_name = str(row.get("company_name") or "Névtelen cég")
            row_score = row["_score"].get("priority_score")
            row_status = {
                "pending": "Jóváhagyásra vár",
                "approved": "Jóváhagyott",
                "rejected": "Elutasított",
            }.get(row["_review_status"], row["_review_status"])
            selected = row_id == selected_id
            with st.container(border=True):
                if st.button(
                    f"{'▸ ' if selected else ''}{row_name}",
                    key=f"lead_select_{row_id}",
                    width="stretch",
                    type="primary" if selected else "secondary",
                ):
                    st.session_state["lead_review_selected_id"] = row_id
                    st.rerun()
                score_label = f"{row_score}/100" if row_score is not None else (
                    "Kutatási adatok nem elérhetők" if row["_score"].get("status") == "snapshot_unavailable"
                    else "Kutatás szükséges" if row["_score"].get("status") == "research_required"
                    else "Nincs még kutatási értékelés"
                )
                st.caption(
                    f"{country_flag(extract_country(row))}  ·  "
                    f"{row.get('website') or 'Nincs weboldal megadva'}  ·  "
                    f"{score_label}  ·  {row_status}"
                )
                row_job = row.get("_research_job")
                if row_job:
                    job_labels = {
                        "queued": "Kutatás sorban", "running": "Kutatás folyamatban",
                        "retry_wait": "Újrapróbálásra vár", "succeeded": "Kutatás sikeres",
                        "dead_letter": "Hibazsák",
                    }
                    st.caption(
                        f"{job_labels.get(str(row_job.get('status')), 'Ismeretlen kutatási állapot')} · "
                        f"próbálkozás {row_job.get('attempt_count', '—')} · "
                        f"job: {str(row_job.get('operation_id') or '—')}"
                    )
                    if row_job.get("last_error_code"):
                        st.caption(f"Utolsó hibakód: {str(row_job['last_error_code'])[:80]}")
                elif not row["_dossier"] and not jobs_error and auth_enabled and str(role or "") in {"admin", "operator", "reader"}:
                    st.caption("Nincs kutatási snapshot; a legutóbbi job-listában nem szerepel kutatási feladat.")
                if row["_dossier"].get("_snapshot_researched_at"):
                    evidence_items = (
                        row["_dossier"].get("lead_fit_assessment", {}).get("evidence", [])
                        if isinstance(row["_dossier"].get("lead_fit_assessment"), dict) else []
                    )
                    st.caption(
                        f"Utolsó kutatás: {row['_dossier']['_snapshot_researched_at']} · "
                        f"Forrásolt értékelési elemek: {len(evidence_items) if isinstance(evidence_items, list) else 0}"
                    )
                assessment = row["_dossier"].get("lead_fit_assessment") if isinstance(row["_dossier"].get("lead_fit_assessment"), dict) else {}
                if row["_score"].get("research_confidence") is not None:
                    st.caption(
                        f"Bizonyosság: {row['_score']['research_confidence']:.0%} · "
                        f"Források: {row['_score'].get('evidence_count', 0)}"
                    )
                st.caption(str(assessment.get("rationale") or row["_score"].get("reason") or "Nincs még kutatási értékelés.")[:220])
                compact_signals = []
                if assessment.get("fit_signals"):
                    compact_signals.append("Illeszkedés: " + "; ".join(str(x) for x in assessment["fit_signals"][:2]))
                if assessment.get("risk_signals"):
                    compact_signals.append("Kockázat: " + "; ".join(str(x) for x in assessment["risk_signals"][:2]))
                if compact_signals:
                    st.caption(" · ".join(compact_signals)[:260])
    with detail_col:
        selected_row = next((row for row in filtered_rows if str(row["id"]) == selected_id), None)
        if selected_row:
            st.markdown("### Kiválasztott vállalat")
            section = selected_row["_review_status"]
            render_card(selected_row, filtered_rows.index(selected_row) + 1, section)


    st.caption(
        f"A rangsor {len(ranked)} leadből készült. A pontozatlan rekordok a pontozottak után jelennek meg. "
        f"Az AI-modell: {str(model_name_fn())[:120]}. E-mail-küldés ezen az oldalon nem történik."
    )
