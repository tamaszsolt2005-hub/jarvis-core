"""Read-only company and market change monitoring over recorded JARVIS snapshots."""
from __future__ import annotations

import json
from collections import defaultdict
from datetime import datetime, timedelta, timezone
from typing import Any

import pandas as pd
import streamlit as st

from jarvis_auth import has_permission
from jarvis_visual_system import render_page_header, render_summary_metrics


def _parse_time(value: Any) -> datetime | None:
    if not value:
        return None
    try:
        parsed = datetime.fromisoformat(str(value).replace("Z", "+00:00"))
        if parsed.tzinfo is None:
            parsed = parsed.replace(tzinfo=timezone.utc)
        return parsed.astimezone(timezone.utc)
    except (TypeError, ValueError, OverflowError):
        return None


def _changed_dossier_fields(previous: Any, current: Any) -> list[str]:
    if not isinstance(previous, dict) or not isinstance(current, dict):
        return ["dossier"]
    ignored = {"evidence_records", "generated_at", "captured_at", "snapshot_id"}
    keys = (set(previous) | set(current)) - ignored
    changed = []
    for key in sorted(keys):
        try:
            before = json.dumps(previous.get(key), sort_keys=True, ensure_ascii=False, default=str)
            after = json.dumps(current.get(key), sort_keys=True, ensure_ascii=False, default=str)
        except (TypeError, ValueError):
            before, after = str(previous.get(key)), str(current.get(key))
        if before != after:
            changed.append(key[:80])
    return changed[:20]


def build_market_change_report(
    snapshots: list[dict[str, Any]],
    patterns: list[dict[str, Any]],
    review_events: list[dict[str, Any]],
    *,
    now: datetime | None = None,
    stale_after_days: int = 90,
) -> dict[str, Any]:
    """Compare immutable company snapshots and market review events deterministically."""
    if isinstance(stale_after_days, bool) or not isinstance(stale_after_days, int) or stale_after_days < 1:
        raise ValueError("stale_after_days must be a positive integer")
    reference = now or datetime.now(timezone.utc)
    if reference.tzinfo is None:
        raise ValueError("now must be timezone-aware")

    by_lead: dict[str, list[dict[str, Any]]] = defaultdict(list)
    for row in snapshots or []:
        if isinstance(row, dict) and row.get("lead_id"):
            by_lead[str(row["lead_id"])].append(row)

    company_changes = []
    stale_companies = []
    for lead_id, rows in by_lead.items():
        ordered = sorted(
            rows,
            key=lambda row: (
                _parse_time(row.get("researched_at") or row.get("created_at"))
                or datetime.min.replace(tzinfo=timezone.utc),
                str(row.get("snapshot_id") or ""),
            ),
        )
        latest = ordered[-1]
        latest_time = _parse_time(latest.get("researched_at") or latest.get("created_at"))
        age_days = (
            max(0, (reference.astimezone(timezone.utc) - latest_time).total_seconds() / 86400)
            if latest_time else None
        )
        if age_days is None or age_days > stale_after_days:
            stale_companies.append({
                "lead_id": lead_id,
                "company_domain": str(latest.get("company_domain") or "ismeretlen"),
                "last_researched_at": latest.get("researched_at") or latest.get("created_at"),
                "age_days": round(age_days, 1) if age_days is not None else None,
            })
        if len(ordered) < 2:
            continue
        previous = ordered[-2]
        previous_hash = str(previous.get("content_sha256") or "")
        latest_hash = str(latest.get("content_sha256") or "")
        fields = _changed_dossier_fields(previous.get("dossier"), latest.get("dossier"))
        if previous_hash and latest_hash and previous_hash != latest_hash:
            company_changes.append({
                "lead_id": lead_id,
                "company_domain": str(latest.get("company_domain") or "ismeretlen"),
                "previous_research": previous.get("researched_at"),
                "latest_research": latest.get("researched_at"),
                "changed_fields": ", ".join(fields) if fields else "tartalomváltozás (mezőszintű diff nem elérhető)",
                "previous_snapshot_id": previous.get("snapshot_id"),
                "latest_snapshot_id": latest.get("snapshot_id"),
            })

    cutoff = reference.astimezone(timezone.utc) - timedelta(days=30)
    recent_patterns = []
    for row in patterns or []:
        if not isinstance(row, dict):
            continue
        created = _parse_time(row.get("created_at"))
        if created and created >= cutoff:
            recent_patterns.append({
                "id": row.get("id"),
                "title": str(row.get("title") or "Névtelen piaci mintázat")[:240],
                "status": str(row.get("status") or "unknown"),
                "confidence": row.get("confidence"),
                "created_at": row.get("created_at"),
                "updated_at": row.get("updated_at"),
            })

    recent_reviews = [
        {
            "market_pattern_id": row.get("market_pattern_id"),
            "decision": row.get("decision"),
            "note": str(row.get("note") or "")[:500],
            "reviewed_at": row.get("reviewed_at"),
        }
        for row in (review_events or [])
        if isinstance(row, dict)
        and (_parse_time(row.get("reviewed_at")) or datetime.min.replace(tzinfo=timezone.utc)) >= cutoff
    ]
    return {
        "company_snapshot_changes": sorted(
            company_changes,
            key=lambda row: str(row.get("latest_research") or ""),
            reverse=True,
        ),
        "stale_companies": sorted(
            stale_companies,
            key=lambda row: (row.get("age_days") is None, -(row.get("age_days") or 0)),
        ),
        "recent_market_patterns": sorted(
            recent_patterns,
            key=lambda row: str(row.get("created_at") or ""),
            reverse=True,
        ),
        "recent_pattern_reviews": sorted(
            recent_reviews,
            key=lambda row: str(row.get("reviewed_at") or ""),
            reverse=True,
        ),
        "snapshot_company_count": len(by_lead),
        "stale_after_days": stale_after_days,
        "window_days": 30,
        "read_only": True,
        "external_market_feed_connected": False,
    }


def load_market_change_report(db: Any, *, now: datetime | None = None) -> dict[str, Any]:
    """Load bounded, immutable source records; this function never starts a worker."""
    if db is None or not callable(getattr(db, "table", None)):
        raise ValueError("An authenticated database client is required.")
    snapshots = (
        db.table("company_research_snapshots")
        .select("snapshot_id,lead_id,company_domain,researched_at,content_sha256,dossier,created_at")
        .order("researched_at", desc=True)
        .limit(2000)
        .execute()
    ).data or []
    patterns = (
        db.table("market_problem_patterns")
        .select("id,title,status,confidence,created_at,updated_at")
        .order("updated_at", desc=True)
        .limit(500)
        .execute()
    ).data or []
    reviews = (
        db.table("market_pattern_review_events")
        .select("id,market_pattern_id,decision,note,reviewed_at")
        .order("reviewed_at", desc=True)
        .limit(500)
        .execute()
    ).data or []
    if any(not isinstance(rows, list) or any(not isinstance(row, dict) for row in rows) for rows in (snapshots, patterns, reviews)):
        raise RuntimeError("The market monitoring data source returned an unexpected response.")
    report = build_market_change_report(snapshots, patterns, reviews, now=now)
    report["snapshot_limit"] = 2000
    return report


def render_market_change_page(db: Any, *, auth_enabled: bool, role: str | None) -> None:
    render_page_header(
        "Piaci változások",
        "A JARVIS által rögzített vállalati kutatási verziók, új piaci mintázatok és emberi felülvizsgálati döntések idővonalas áttekintése.",
        "MARKET INTELLIGENCE / CHANGE MONITOR",
        streamlit_api=st,
    )
    if auth_enabled and not has_permission(role, "research.read"):
        st.error("A piaci változások megtekintéséhez nincs megfelelő jogosultság.")
        return
    try:
        report = load_market_change_report(db)
    except Exception as exc:
        st.error("A piaci változások adatforrása nem érhető el. Nem jelenítünk meg becsült vagy kitalált jelzéseket.")
        st.caption(type(exc).__name__)
        return

    render_summary_metrics(
        [
            ("Követett cégek", report["snapshot_company_count"]),
            ("Módosult dossziék", len(report["company_snapshot_changes"])),
            ("Elavult kutatások", len(report["stale_companies"])),
            ("Új piaci mintázat · 30 nap", len(report["recent_market_patterns"])),
            ("Felülvizsgálatok · 30 nap", len(report["recent_pattern_reviews"])),
        ],
        streamlit_api=st,
        min_card_width=165,
    )
    changes_tab, patterns_tab, freshness_tab = st.tabs(
        ["Cégváltozások", "Piaci jelzések", "Frissítési igény"]
    )
    with changes_tab:
        rows = report["company_snapshot_changes"]
        if rows:
            st.dataframe(pd.DataFrame(rows), width="stretch", hide_index=True)
        else:
            st.info("A rendelkezésre álló verziók között nem találtunk rögzített tartalomváltozást.")
    with patterns_tab:
        st.markdown("#### Új, forrásolt piaci mintázatok")
        rows = report["recent_market_patterns"]
        if rows:
            st.dataframe(pd.DataFrame(rows), width="stretch", hide_index=True)
        else:
            st.info("Az elmúlt 30 napban nincs újonnan rögzített piaci mintázat.")
        st.markdown("#### Emberi felülvizsgálatok")
        reviews = report["recent_pattern_reviews"]
        if reviews:
            st.dataframe(pd.DataFrame(reviews), width="stretch", hide_index=True)
        else:
            st.caption("Nincs rögzített felülvizsgálati döntés az elmúlt 30 napból.")
    with freshness_tab:
        rows = report["stale_companies"]
        if rows:
            st.dataframe(pd.DataFrame(rows), width="stretch", hide_index=True)
            st.warning(
                f"{len(rows)} cég dossziéja régebbi {report['stale_after_days']} napnál, "
                "vagy hiányzik a kutatási dátuma."
            )
        else:
            st.success(f"Minden követett dosszié {report['stale_after_days']} napon belül frissült.")
    st.caption(
        "Olvasási mód · 30 napos változási ablak · legfeljebb 2 000 kutatási verzió. "
        "Ez a modul a JARVIS-ban rögzített változásokat figyeli; külső hírcsatorna vagy automatikus webes monitor még nincs bekötve. "
        "Nem indít kutatást, nem ír adatbázist és nem küld riasztást."
    )
