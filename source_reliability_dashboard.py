"""Read-only source reliability workspace for JARVIS evidence."""
from __future__ import annotations

from collections import defaultdict
from datetime import datetime, timezone
from typing import Any

import pandas as pd
import streamlit as st

from evidence_quality_calibration import build_evidence_quality_report
from jarvis_auth import has_permission
from jarvis_visual_system import render_page_header, render_summary_metrics


EVIDENCE_COLUMNS = (
    "evidence_id,source_domain,source_kind,entity_type,entity_id,lead_id,"
    "snapshot_id,source_url,excerpt,evidence_type,observed_at,captured_at,created_at"
)


def build_source_domain_summary(report: dict[str, Any]) -> list[dict[str, Any]]:
    """Aggregate metadata quality by publisher domain; never imply factual truth."""
    groups: dict[str, list[dict[str, Any]]] = defaultdict(list)
    for row in report.get("evidence", []):
        if isinstance(row, dict):
            groups[str(row.get("domain") or "unknown")].append(row)
    summary = []
    for domain, rows in groups.items():
        scores = [int(row.get("metadata_quality_score") or 0) for row in rows]
        ages = [row.get("age_days") for row in rows if isinstance(row.get("age_days"), (int, float))]
        summary.append({
            "domain": domain,
            "evidence_count": len(rows),
            "average_metadata_score": round(sum(scores) / len(scores), 1) if scores else 0,
            "undated_count": sum(row.get("age_days") is None for row in rows),
            "stale_over_90_days": sum(age > 90 for age in ages),
            "contradicting_evidence": sum(row.get("evidence_type") == "contradicting" for row in rows),
        })
    return sorted(summary, key=lambda row: (-row["evidence_count"], row["domain"]))


def load_source_reliability_report(db: Any, *, now: datetime | None = None) -> dict[str, Any]:
    """Read the bounded evidence index using the caller's authenticated client."""
    if db is None or not callable(getattr(db, "table", None)):
        raise ValueError("An authenticated database client is required.")
    response = (
        db.table("intelligence_evidence")
        .select(EVIDENCE_COLUMNS)
        .order("created_at", desc=True)
        .limit(5000)
        .execute()
    )
    rows = getattr(response, "data", None)
    if not isinstance(rows, list) or any(not isinstance(row, dict) for row in rows):
        raise RuntimeError("The evidence index returned an unexpected response.")
    report = build_evidence_quality_report(rows, now=now)
    report["source_domains"] = build_source_domain_summary(report)
    report["evidence_limit"] = 5000
    return report


def render_source_reliability_page(db: Any, *, auth_enabled: bool, role: str | None) -> None:
    render_page_header(
        "Forrásmegbízhatóság",
        "A bizonyítékok eredetének, dokumentáltságának és időbeli frissességének áttekintése. A pontszám metaadat-minőséget mér, nem garantálja az állítás igazságát.",
        "INTELLIGENCE QUALITY / SOURCE RELIABILITY",
        streamlit_api=st,
    )
    if auth_enabled and not has_permission(role, "research.read"):
        st.error("A forrásminőség megtekintéséhez nincs megfelelő jogosultság.")
        return
    try:
        report = load_source_reliability_report(db)
    except Exception as exc:
        st.error("A forrásbizonyítékok nem érhetők el. Az oldal biztonsági okból nem mutat becsült adatokat.")
        st.caption(type(exc).__name__)
        return

    evidence = report.get("evidence", [])
    stale_count = sum(
        isinstance(row.get("age_days"), (int, float)) and row["age_days"] > 90
        for row in evidence
    )
    contradictory = sum(row.get("evidence_type") == "contradicting" for row in evidence)
    render_summary_metrics(
        [
            ("Bizonyítékok", report.get("evidence_count", 0)),
            ("Átlagos metaadat-minőség", f'{report.get("average_metadata_quality_score") if report.get("average_metadata_quality_score") is not None else "—"}/100'),
            ("90 napnál régebbi", stale_count),
            ("Dátum nélküli", report.get("undated_count", 0)),
            ("Ellentmondó jelzés", contradictory),
        ],
        streamlit_api=st,
        min_card_width=165,
    )
    st.caption(
        "A minősítés forrás-URL, eredetadatok, idézet és megfigyelési dátum alapján készül. "
        "A domainenkénti eredmény nem publisher-rangsor és nem hitelességi garancia."
    )

    domain_rows = report.get("source_domains", [])
    evidence_rows = evidence
    domains_tab, evidence_tab, guidance_tab = st.tabs(
        ["Források", "Bizonyítékok", "Értelmezés"]
    )
    with domains_tab:
        if domain_rows:
            st.dataframe(pd.DataFrame(domain_rows), width="stretch", hide_index=True)
        else:
            st.info("Még nincs indexelt, forráshoz kötött bizonyíték.")
    with evidence_tab:
        if evidence_rows:
            st.dataframe(
                pd.DataFrame(evidence_rows),
                width="stretch",
                hide_index=True,
            )
        else:
            st.info("Nincs megjeleníthető bizonyíték.")
    with guidance_tab:
        st.markdown(
            "- **Erős metaadat:** dokumentált forrás, eredet, idézet és friss dátum.\n"
            "- **Részleges metaadat:** egyes eredet- vagy tartalmi elemek hiányoznak.\n"
            "- **Gyenge vagy dátum nélküli:** a bizonyítékot újra kell ellenőrizni.\n"
            "- **Ellentmondó bizonyíték:** emberi felülvizsgálat szükséges; a rendszer nem választ automatikusan igaz állítást.\n"
            "- A frissességi küszöb 30/90/180/365 napos sávokat használ; a jövőbeli vagy hibás dátum ismeretlenként kezelendő."
        )
    st.caption(f"Olvasási mód · legfeljebb {report['evidence_limit']:,} legutóbbi bizonyíték · nincs automatikus forrás- vagy bizalmi pontszám-módosítás.")
