"""Read-only company-intelligence home dashboard for JARVIS."""
from __future__ import annotations

import time
from datetime import datetime
from html import escape
from typing import Any
from zoneinfo import ZoneInfo

import streamlit as st

from jarvis_visual_system import render_summary_metrics, render_workspace_eyebrow


_CACHE_KEY = "_jarvis_dashboard_overview_cache"
_CACHE_TTL_SECONDS = 60


def _read_rows(
    db: Any,
    table: str,
    columns: str,
    limit: int = 1000,
    *,
    order_by: str | None = None,
    descending: bool = True,
) -> list[dict[str, Any]] | None:
    """Return bounded read-only rows; None means the source was not readable."""
    if db is None or isinstance(limit, bool) or not isinstance(limit, int) or not 1 <= limit <= 1000:
        return None
    try:
        query = db.table(table).select(columns)
        if order_by:
            query = query.order(order_by, desc=descending)
        response = query.limit(limit).execute()
        rows = getattr(response, "data", None)
        if not isinstance(rows, list):
            return None
        return [row for row in rows if isinstance(row, dict)]
    except Exception:
        return None


def _format_timestamp(value: Any) -> str:
    raw = str(value or "").strip()
    if not raw:
        return "Időpont nem érhető el"
    try:
        parsed = datetime.fromisoformat(raw.replace("Z", "+00:00"))
        if parsed.tzinfo is None:
            parsed = parsed.replace(tzinfo=ZoneInfo("UTC"))
        return parsed.astimezone(ZoneInfo("Europe/Budapest")).strftime("%Y. %m. %d. · %H:%M")
    except (TypeError, ValueError, OverflowError):
        return raw[:32]


def _load_overview(
    db: Any,
    *,
    can_view_company_data: bool,
    cache_scope: str,
    refresh: bool,
) -> dict[str, Any]:
    now = time.time()
    cached = st.session_state.get(_CACHE_KEY)
    if (
        not refresh and isinstance(cached, dict)
        and now - float(cached.get("loaded_at", 0)) < _CACHE_TTL_SECONDS
        and bool(cached.get("can_view_company_data")) == can_view_company_data
        and str(cached.get("cache_scope") or "") == str(cache_scope)
    ):
        return cached["data"]

    if not can_view_company_data:
        data = {
            "leads": None, "snapshots": None, "evidence": None,
            "recommendations": None, "jobs": None,
        }
    else:
        data = {
            "leads": _read_rows(
                db, "leads", "id,company_name,website,status,source,created_at", 1000,
                order_by="created_at",
            ),
            "snapshots": _read_rows(
                db, "company_research_snapshots",
                "snapshot_id,lead_id,company_domain,researched_at", 1000,
                order_by="researched_at",
            ),
            "evidence": _read_rows(
                db, "intelligence_evidence",
                "evidence_id,lead_id,source_url,evidence_type,source_domain,captured_at", 1000,
                order_by="captured_at",
            ),
            "recommendations": _read_rows(
                db, "company_saas_recommendations",
                "id,lead_id,recommendation,status,created_at", 1000,
                order_by="created_at",
            ),
            "jobs": _read_rows(
                db, "company_research_jobs",
                "job_id,lead_id,status,created_at", 1000,
                order_by="created_at",
            ),
        }
    st.session_state[_CACHE_KEY] = {
        "loaded_at": now,
        "cache_scope": str(cache_scope),
        "can_view_company_data": can_view_company_data,
        "data": data,
    }
    return data


def _render_module_groups(show_research_ops: bool) -> None:
    groups = [
        ("Cégintelligencia", [
            ("▣", "Cégfelderítés és Leadek", "Új vállalatok, cégprofilok és a kutatási portfólió.", "leads"),
            ("⌕", "Mély cégkutatás", "Forrásolt dossziék, dokumentumok, bizonyítékok és üzleti igények.", "research"),
            ("✧", "Cégspecifikus SaaS-ajánló", "Összehasonlított alternatívák, indoklás és emberi validáció.", "leads"),
            ("◇", "Piaci lehetőségek", "Több vállalaton át ismétlődő problémák és SaaS-termékjelöltek.", "opportunities"),
        ]),
        ("Ügyfél- és napi működés", [
            ("♧", "Ügyfélkapcsolatok", "Életciklus, felelősök, interakciók és következő lépések.", "customers"),
            ("✉", "E-mail központ", "Piszkozatok, ajánlati kapcsolatok és külön jóváhagyási kapuk.", "email_center"),
            ("☑", "Feladatközpont", "Határidők, prioritások és kapcsolódó üzleti feladatok.", "tasks"),
            ("▥", "Üzleti analitika", "Aktivitás, teljesítménymutatók és vezetői áttekintés.", "analytics"),
        ]),
        ("Felügyelet és adminisztráció", [
            ("⚙", "Kutatási műveletek", "Worker-állapot, költségkeret és kutatási sor.", "research_ops"),
            ("▤", "Audit és biztonság", "Eseménynapló, ellenőrzési nyomvonal és integritás.", "audit"),
            ("⌘", "Rendszerbeállítások", "Integrációk, hozzáférések és biztonsági kapuk.", "settings"),
        ]),
    ]
    query = st.text_input(
        "Munkaterület keresése",
        placeholder="Keresés: lead, e-mail, feladat, analitika…",
        key="jarvis_home_module_search",
        help="Kezdj el gépelni, és csak a megfelelő munkaterületek maradnak láthatók.",
    ).strip().casefold()

    visible_count = 0
    for group_title, modules in groups:
        if group_title == "Felügyelet és adminisztráció" and not show_research_ops:
            modules = [item for item in modules if item[3] != "research_ops"]
        if query:
            modules = [
                item for item in modules
                if query in " ".join((item[1], item[2], item[3])).casefold()
            ]
        if not modules:
            continue
        visible_count += len(modules)
        st.markdown(
            f'<div class="jarvis-home-section-title">{escape(group_title)}</div>',
            unsafe_allow_html=True,
        )
        # Keep module cards at a readable width; odd groups continue on a second row.
        column_count = 2
        for start in range(0, len(modules), column_count):
            columns = st.columns(column_count, gap="large")
            for column, item in zip(columns, modules[start:start + column_count]):
                icon, title, description, page_key = item
                with column:
                    with st.container(border=True):
                        st.markdown(
                            '<div class="jarvis-module-card">'
                            f'<div class="jarvis-module-icon">{escape(icon)}</div>'
                            f'<div class="jarvis-module-title">{escape(title)}</div>'
                            f'<div class="jarvis-module-description">{escape(description)}</div>'
                            '</div>',
                            unsafe_allow_html=True,
                        )
                        if st.button(
                            "Munkafolyamat megnyitása  →",
                            key=f"jarvis_home_open_{title}",
                            width="stretch",
                        ):
                            st.session_state["jarvis_page"] = page_key
                            st.rerun()
    if query and visible_count == 0:
        st.info("Nincs találat. Próbálj rövidebb keresőkifejezést, például: lead, e-mail vagy feladat.")


def render_dashboard_home(
    db: Any,
    *,
    can_view_company_data: bool,
    show_research_ops: bool,
    cache_scope: str,
) -> None:
    """Render a read-only, data-backed intelligence overview and module launcher."""
    render_workspace_eyebrow("MUNKATERÜLET / ÁTTEKINTÉS", streamlit_api=st)
    st.markdown(
        '<section class="jarvis-home-hero jarvis-welcome">'
        '<div class="jarvis-home-kicker">PRIVATE BUSINESS INTELLIGENCE</div>'
        '<h1>Üdvözöllek!</h1>'
        '<p>Vállalati bizonyítékok, piaci lehetőségek és következő üzleti lépések egyetlen munkaterületen.</p>'
        '</section>',
        unsafe_allow_html=True,
    )
    refresh_col, freshness_col = st.columns([1, 4])
    with refresh_col:
        refresh = st.button("↻  Adatok frissítése", key="jarvis_home_refresh", width="stretch")
    with freshness_col:
        st.caption("Élő Supabase-olvasás · legfeljebb 60 másodperces gyorsítótárral · kizárólag megjelenítési célra")

    data = _load_overview(
        db,
        can_view_company_data=can_view_company_data,
        cache_scope=cache_scope,
        refresh=refresh
    )
    leads = data["leads"]
    snapshots = data["snapshots"]
    evidence = data["evidence"]
    recommendations = data["recommendations"]
    jobs = data["jobs"]

    if not can_view_company_data:
        leads_value = dossier_value = evidence_value = recommendation_value = "—"
    else:
        leads_value = len(leads) if leads is not None else "—"
        dossier_ids = {
            str(row.get("lead_id")) for row in (snapshots or [])
            if row.get("lead_id")
        }
        dossier_value = len(dossier_ids) if snapshots is not None else "—"
        evidence_value = len(evidence) if evidence is not None else "—"
        recommendation_value = len(recommendations) if recommendations is not None else "—"

    render_summary_metrics(
        [
            ("Felderített vállalat", leads_value),
            ("Forrásolt cégdosszié", dossier_value),
            ("Bizonyíték a tárban", evidence_value),
            ("SaaS-ajánlás", recommendation_value),
        ],
        streamlit_api=st,
        min_card_width=165,
    )
    st.caption(
        "A „—” jel adatforrás-hozzáférési vagy telepítési korlátot jelent, nem nulla rekordot. "
        "A számlálók legfeljebb 1000 legutóbb elérhető rekordból készülnek."
    )

    st.markdown('<div class="jarvis-home-section-title">Cégintelligencia-folyamat</div>', unsafe_allow_html=True)
    st.markdown(
        '<div class="jarvis-home-section-note">A JARVIS munkafolyamata a nyilvános cégfelderítéstől a forrásolt döntés-előkészítésig halad.</div>',
        unsafe_allow_html=True,
    )
    stage_values = [
        ("01", "Felderítés", "Nyilvántartott vállalat", leads_value),
        ("02", "Mély kutatás", "Elkészült dosszié", dossier_value),
        ("03", "Bizonyítékok", "Indexelt forrásrekord", evidence_value),
        ("04", "SaaS-ajánlat", "Elmentett ajánlás", recommendation_value),
    ]
    stage_cards = []
    for number, title, detail, value in stage_values:
        stage_cards.append(
            '<div class="jarvis-home-stage">'
            f'<div class="jarvis-home-stage-index">{escape(number)}</div>'
            '<div class="jarvis-home-stage-copy">'
            f'<div class="jarvis-home-stage-label">{escape(title)}</div>'
            f'<div class="jarvis-home-stage-detail">{escape(detail)}</div>'
            '</div>'
            f'<div class="jarvis-home-stage-value">{escape(str(value))}</div>'
            '</div>'
        )
    st.markdown(
        '<div class="jarvis-home-stage-grid">' + "".join(stage_cards) + '</div>',
        unsafe_allow_html=True,
    )

    left, right = st.columns([1.25, 1], gap="large")
    with left:
        with st.container(border=True):
            st.markdown('<div class="jarvis-home-panel-title">Legutóbbi kutatások</div>', unsafe_allow_html=True)
            st.markdown('<div class="jarvis-home-panel-note">A mentett vállalati dossziék legfrissebb verziói.</div>', unsafe_allow_html=True)
            if snapshots is None:
                st.warning("A kutatási pillanatképek jelenleg nem olvashatók ezen a munkameneten.")
            elif not snapshots:
                st.markdown(
                    '<div class="jarvis-empty-state">Még nincs mentett cégkutatási dosszié. '
                    'A Leadkezelőben kiválasztható egy vállalat, a Mély cégkutatás oldalon pedig áttekinthetők a később mentett eredmények.</div>',
                    unsafe_allow_html=True,
                )
            else:
                lead_by_id = {
                    str(row.get("id")): row for row in (leads or [])
                    if row.get("id")
                }
                latest_by_lead: dict[str, dict[str, Any]] = {}
                for snapshot in sorted(
                    snapshots,
                    key=lambda row: str(row.get("researched_at") or ""),
                    reverse=True,
                ):
                    lead_id = str(snapshot.get("lead_id") or "")
                    if lead_id and lead_id not in latest_by_lead:
                        latest_by_lead[lead_id] = snapshot
                for lead_id, snapshot in list(latest_by_lead.items())[:6]:
                    lead = lead_by_id.get(lead_id, {})
                    name = str(lead.get("company_name") or snapshot.get("company_domain") or "Névtelen vállalat")
                    st.markdown(
                        '<div class="jarvis-home-activity">'
                        '<span class="jarvis-home-activity-mark"></span>'
                        '<div class="jarvis-home-activity-main">'
                        f'<div class="jarvis-home-activity-title">{escape(name[:140])}</div>'
                        f'<div class="jarvis-home-activity-meta">{escape(_format_timestamp(snapshot.get("researched_at")))}'
                        ' · mentett kutatási pillanatkép</div>'
                        '</div>'
                        '</div>',
                        unsafe_allow_html=True,
                    )

    with right:
        with st.container(border=True):
            st.markdown('<div class="jarvis-home-panel-title">Következő fókusz</div>', unsafe_allow_html=True)
            st.markdown('<div class="jarvis-home-panel-note">Olyan következő lépések, amelyek nem indítanak automatikus műveletet.</div>', unsafe_allow_html=True)
            if leads is None:
                st.warning("A céglista nem olvasható. A fókuszlista emiatt nem számítható ki.")
            elif snapshots is None:
                st.info("A dossziéállapot nem érhető el; nem jelölök vállalatot kutatásra váróként.")
            else:
                researched_ids = {
                    str(row.get("lead_id")) for row in snapshots if row.get("lead_id")
                }
                jobs_by_lead: dict[str, dict[str, Any]] = {}
                if jobs is not None:
                    for job in sorted(jobs, key=lambda row: str(row.get("created_at") or "")):
                        lead_id = str(job.get("lead_id") or "")
                        if lead_id:
                            jobs_by_lead[lead_id] = job
                    active_jobs = sum(
                        1 for job in jobs
                        if str(job.get("status") or "") in {"queued", "running", "retry_wait"}
                    )
                    dead_letter_jobs = sum(
                        1 for job in jobs if str(job.get("status") or "") == "dead_letter"
                    )
                    st.caption(
                        f"Kutatási sor · {active_jobs} aktív / újrapróbálásra váró · "
                        f"{dead_letter_jobs} hibazsákban"
                    )
                else:
                    st.caption("A kutatási sor állapota ezen a munkameneten nem olvasható.")
                pending = [
                    row for row in leads
                    if row.get("id") and str(row.get("id")) not in researched_ids
                ][:5]
                if not leads:
                    st.markdown(
                        '<div class="jarvis-empty-state">Még nincs vállalat a kutatási portfólióban. '
                        'A Cégfelderítés és Leadek munkaterületen vehetők fel a vizsgálatra jelölt vállalatok.</div>',
                        unsafe_allow_html=True,
                    )
                elif pending:
                    for lead in pending:
                        name = str(lead.get("company_name") or "Névtelen vállalat")
                        domain = str(lead.get("website") or "Weboldal nincs megadva")
                        job = jobs_by_lead.get(str(lead.get("id")))
                        job_status = str(job.get("status") or "").replace("_", " ") if job else ""
                        detail = (
                            f"{domain} · kutatási sor: {job_status}"
                            if job_status else f"{domain} · még nincs mentett dosszié"
                        )
                        st.markdown(
                            '<div class="jarvis-home-activity">'
                            '<span class="jarvis-home-activity-mark"></span>'
                            '<div class="jarvis-home-activity-main">'
                            f'<div class="jarvis-home-activity-title">{escape(name[:140])}</div>'
                            f'<div class="jarvis-home-activity-meta">{escape(detail[:190])}</div>'
                            '</div>'
                            '</div>',
                            unsafe_allow_html=True,
                        )
                else:
                    st.markdown(
                        '<div class="jarvis-empty-state">A megjelenített céglistában minden vállalathoz található legalább egy kutatási dosszié.</div>',
                        unsafe_allow_html=True,
                    )
            if st.button("Cégkutatás megnyitása  →", key="jarvis_home_go_research", width="stretch"):
                st.session_state["jarvis_page"] = "research"
                st.rerun()

    if recommendations is None:
        st.caption("A cégspecifikus SaaS-ajánlások összesítője ezen a környezeten még nem olvasható.")
    elif recommendations:
        st.markdown('<div class="jarvis-home-section-title">Legutóbbi SaaS-ajánlások</div>', unsafe_allow_html=True)
        for row in recommendations[:3]:
            lead_name = next(
                (
                    str(item.get("company_name") or "Névtelen vállalat")
                    for item in (leads or [])
                    if str(item.get("id") or "") == str(row.get("lead_id") or "")
                ),
                "Kapcsolt vállalat",
            )
            recommendation = row.get("recommendation") if isinstance(row.get("recommendation"), dict) else {}
            alternatives = recommendation.get("alternatives") if isinstance(recommendation.get("alternatives"), list) else []
            winner_id = recommendation.get("winner_id")
            winner = next((item for item in alternatives if isinstance(item, dict) and item.get("id") == winner_id), {})
            winner_name = str(winner.get("name") or "Még nincs megerősített ajánlati győztes")
            st.markdown(
                '<div class="jarvis-home-activity">'
                '<span class="jarvis-home-activity-mark"></span>'
                '<div class="jarvis-home-activity-main">'
                f'<div class="jarvis-home-activity-title">{escape(lead_name[:120])} · {escape(winner_name[:120])}</div>'
                f'<div class="jarvis-home-activity-meta">{escape(str(row.get("status") or "státusz nélkül"))} · {escape(_format_timestamp(row.get("created_at")))}</div>'
                '</div></div>',
                unsafe_allow_html=True,
            )

    st.markdown('<div class="jarvis-home-section-title">Munkaterületek</div>', unsafe_allow_html=True)
    st.markdown(
        '<div class="jarvis-home-section-note">Válaszd ki a következő munkafolyamatot, vagy keress rá név alapján. '
        'A kereső a telefonos használatot is gyorsítja.</div>',
        unsafe_allow_html=True,
    )
    _render_module_groups(show_research_ops=show_research_ops)
