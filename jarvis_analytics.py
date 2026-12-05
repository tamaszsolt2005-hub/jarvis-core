"""Truthful, server-side JARVIS activity analytics built from existing log events."""
from __future__ import annotations

from datetime import datetime, time, timedelta, timezone
from html import escape
import re
from typing import Any
from zoneinfo import ZoneInfo

import pandas as pd
import plotly.graph_objects as go
import streamlit as st

from jarvis_errors import report_error
from jarvis_visual_system import render_page_header
from crm_outcome_learning import build_crm_outcome_learning_report
from human_decision_benchmark import (
    attach_lead_review_predictions_to_outcomes,
    build_human_decision_benchmark,
)


_ANALYTICS_TZ = ZoneInfo("Europe/Budapest")
# Verified Supabase project metadata for the Jarvis project (not the first log event).
_SUPABASE_PROJECT_CREATED_AT = datetime(2026, 11, 13, 16, 2, 24, 276230, tzinfo=timezone.utc)
_RANGE_DAYS = {"7 nap": 7, "30 nap": 30, "90 nap": 90, "1 év": 365}
_COLORS = {
    "blue": "#4DA6FF",
    "cyan": "#4DA6FF",
    "purple": "#4DA6FF",
    "green": "#3FCF9B",
    "orange": "#F0B866",
    "red": "#F2788A",
}


def _module_label(value: Any) -> str:
    module = str(value or "unknown").strip().casefold()
    if module == "chat":
        return "Chat"
    if module.startswith("lead_gen"):
        return "Leadkutatás"
    if module == "dynamic_scraper":
        return "Weboldal-feldolgozás"
    if module == "email_sender":
        return "E-mail modul"
    if module in {"task_actions", "tasks"}:
        return "Feladatkezelés"
    return module.replace("_", " ").strip().title() or "Ismeretlen modul"


def _activity_label(row: Any) -> str:
    module = str(row.get("module") or "").casefold()
    message = str(row.get("message") or "").casefold().split("|", 1)[0]
    level = str(row.get("level") or "info").casefold()
    if level in {"error", "critical", "fatal"}:
        return "Hibajelzés"
    if module == "chat":
        if message == "chat_request":
            return "Beszélgetési kérés"
        if message == "chat_response":
            return "AI-válasz elkészült"
        return "Chat aktivitás"
    if module.startswith("lead_gen"):
        return "Leadkutatási esemény"
    if module == "dynamic_scraper":
        return "Weboldal-feldolgozási esemény"
    if module == "email_sender":
        return "E-mail modul esemény"
    return f"{_module_label(module)} esemény"


def _sparkline_svg(values: list[int], color: str) -> str:
    """Create a tiny SVG trend from real daily counts; no external image or JS."""
    data = [int(value) for value in values[-14:]]
    if len(data) < 2:
        data = ([0] + data) if data else [0, 0]
    low, high = min(data), max(data)
    spread = max(high - low, 1)
    points = []
    for index, value in enumerate(data):
        x = 4 + index * (192 / max(len(data) - 1, 1))
        y = 31 - ((value - low) / spread) * 24
        points.append((x, y))
    path = " ".join(("M" if i == 0 else "L") + f" {x:.1f},{y:.1f}" for i, (x, y) in enumerate(points))
    return (
        '<svg viewBox="0 0 200 36" preserveAspectRatio="none" aria-hidden="true">'
        f'<path d="{path}" fill="none" stroke="{color}" stroke-width="2.2" '
        'stroke-linecap="round" stroke-linejoin="round"/>'
        '</svg>'
    )

def _daily_series(data: pd.DataFrame, labels: list[str], mask: pd.Series | None = None) -> pd.Series:
    subset = data if mask is None else data.loc[mask]
    if subset.empty:
        return pd.Series(0, index=labels, dtype="int64")
    grouped = subset.groupby(subset["local_ts"].dt.strftime("%Y-%m-%d")).size()
    return grouped.reindex(labels, fill_value=0).astype("int64")


def is_analytics_question(question: str) -> bool:
    """Recognize Hungarian and English requests for usage/system analytics."""
    q = str(question or "").casefold()
    return any(term in q for term in (
        "analitika", "analitik", "elemz", "analíz", "analiz", "teljesít",
        "trend", "statiszt", "arány", "diagram", "grafikon", "használati adat",
        "rendszerhasználat", "aktivitási adat",
    ))


def build_chat_analytics_context(
    records: list[dict],
    now: datetime | None = None,
    project_created_at: datetime | None = None,
) -> str:
    """Summarize log events and distinguish project age from observed log coverage."""
    current_local = (now or datetime.now(_ANALYTICS_TZ)).astimezone(_ANALYTICS_TZ)
    created_at = (project_created_at or _SUPABASE_PROJECT_CREATED_AT).astimezone(_ANALYTICS_TZ)
    frame = pd.DataFrame(records or [])
    if frame.empty or "created_at" not in frame:
        return "A naplótábla jelenleg nem tartalmaz elemezhető eseményt. Adatforrás: public.logs."
    frame["created_at_utc"] = pd.to_datetime(frame["created_at"], utc=True, errors="coerce")
    frame = frame.dropna(subset=["created_at_utc"]).copy()
    if frame.empty:
        return "A naplórekordokban nincs érvényes időbélyeg; elemzés nem készíthető."
    frame["module"] = frame.get("module", pd.Series("unknown", index=frame.index)).fillna("unknown").astype(str)
    frame["level"] = frame.get("level", pd.Series("info", index=frame.index)).fillna("info").astype(str).str.casefold()
    frame["message"] = frame.get("message", pd.Series("", index=frame.index)).fillna("").astype(str).str.casefold()
    lines = [
        "JARVIS ANALITIKA – VALÓS SUPABASE-NAPLÓADATOK",
        f"Supabase-projekt létrehozva: {created_at:%Y-%m-%d %H:%M:%S %Z}.",
        f"Ténylegesen megfigyelt naplózási időszak: {frame['created_at_utc'].min().tz_convert(_ANALYTICS_TZ):%Y-%m-%d %H:%M:%S %Z} – {frame['created_at_utc'].max().tz_convert(_ANALYTICS_TZ):%Y-%m-%d %H:%M:%S %Z}.",
        f"Adatforrás: public.logs; beolvasott és időbélyeggel rendelkező rekordok: {len(frame)}.",
        "A projekt létrehozási dátuma és az első naplóbejegyzés dátuma külön adat. A projekt létrehozása előtti kért időszakra nincs naplóadat; ez önmagában nem bizonyít adatvesztést vagy automatikus törlést.",
        "A naptári napok Europe/Budapest szerint értendők; minden időszak az előző azonos hosszúságú időszakkal összehasonlítható.",
        "A jelentést készítő chatkérés válaszeseménye csak a válasz elkészülte után kerül a naplóba, ezért azt a következő analitikai lekérdezés fogja tartalmazni.",
    ]
    for days in (7, 30, 90, 365):
        start_local = datetime.combine(current_local.date() - timedelta(days=days - 1), time.min, tzinfo=_ANALYTICS_TZ)
        previous_start_local = start_local - timedelta(days=days)
        start_utc = pd.Timestamp(start_local.astimezone(timezone.utc))
        previous_start_utc = pd.Timestamp(previous_start_local.astimezone(timezone.utc))
        now_utc = pd.Timestamp(current_local.astimezone(timezone.utc))
        current = frame[(frame["created_at_utc"] >= start_utc) & (frame["created_at_utc"] <= now_utc)]
        previous = frame[(frame["created_at_utc"] >= previous_start_utc) & (frame["created_at_utc"] < start_utc)]
        chat_messages = current.loc[current["module"].str.casefold() == "chat", "message"].str.split("|", n=1).str[0]
        chat_requests = int((chat_messages == "chat_request").sum())
        chat_responses = int((chat_messages == "chat_response").sum())
        errors = int(current["level"].isin(["error", "critical", "fatal"]).sum())
        warnings = int(current["level"].isin(["warn", "warning"]).sum())
        modules = current["module"].value_counts().to_dict()
        lines.append(
            f"{days} nap: esemény={len(current)}, előző időszak={len(previous)}, "
            f"chatkérés={chat_requests}, AI-válasz esemény={chat_responses}, hiba={errors}, figyelmeztetés={warnings}, "
            f"aktív modul={current['module'].nunique()}, modulmegoszlás={modules or 'nincs adat'}."
        )
    latest = frame.sort_values("created_at_utc", ascending=False).head(5)
    safe_latest = [
        f"{row['created_at_utc'].tz_convert(_ANALYTICS_TZ).strftime('%Y-%m-%d %H:%M')} – "
        f"{_activity_label(row)} ({_module_label(row['module'])})"
        for row in latest.to_dict("records")
    ]
    lines.append("Legutóbbi eseménytípusok (üzenettartalom nélkül): " + ("; ".join(safe_latest) if safe_latest else "nincs adat") + ".")
    lines.append(
        "Korlát: ezek naplózott események, nem elégedettség- vagy válaszminőség-mérések. "
        "A chatkérések és válaszesemények csak akkor jelennek meg, ha ténylegesen rögzültek."
    )
    return "\n".join(lines)



def is_executive_analytics_report_request(question: str) -> bool:
    """Identify explicit executive analytics reports that must use deterministic output."""
    q = str(question or "").casefold()
    report_action = any(term in q for term in (
        "készíts", "keszits", "állíts össze", "allits ossze", "kérek", "kerem",
        "generálj", "generalj", "készítsd el", "keszitsd el",
    ))
    report_topic = any(
        term in q for term in ("analitika", "analitik", "statiszt", "rendszerhasználat")
    )
    return report_action and report_topic


def build_executive_analytics_report(
    records: list[dict],
    now: datetime | None = None,
    project_created_at: datetime | None = None,
    truncated: bool = False,
) -> str:
    """Build a deterministic 30-day executive report from real log rows."""
    current_local = (now or datetime.now(_ANALYTICS_TZ)).astimezone(_ANALYTICS_TZ)
    created_at = (project_created_at or _SUPABASE_PROJECT_CREATED_AT).astimezone(_ANALYTICS_TZ)
    frame = pd.DataFrame(records or [])
    if not frame.empty and "created_at" in frame:
        frame["created_at_utc"] = pd.to_datetime(frame["created_at"], utc=True, errors="coerce")
        frame = frame.dropna(subset=["created_at_utc"]).copy()
    else:
        frame = pd.DataFrame(columns=["module", "level", "message", "created_at_utc"])

    if not frame.empty:
        for column, default in (("module", "unknown"), ("level", "info"), ("message", "")):
            if column not in frame:
                frame[column] = default
            frame[column] = frame[column].fillna(default).astype(str)
        frame["level"] = frame["level"].str.casefold()
        frame["message"] = frame["message"].str.casefold()

    end_local = current_local
    start_local = datetime.combine(current_local.date() - timedelta(days=29), time.min, tzinfo=_ANALYTICS_TZ)
    last7_start = datetime.combine(current_local.date() - timedelta(days=6), time.min, tzinfo=_ANALYTICS_TZ)
    previous7_start = last7_start - timedelta(days=7)
    start_utc = pd.Timestamp(start_local.astimezone(timezone.utc))
    end_utc = pd.Timestamp(end_local.astimezone(timezone.utc))
    last7_utc = pd.Timestamp(last7_start.astimezone(timezone.utc))
    previous7_utc = pd.Timestamp(previous7_start.astimezone(timezone.utc))

    recent30 = frame[(frame["created_at_utc"] >= start_utc) & (frame["created_at_utc"] <= end_utc)].copy()
    last7 = frame[(frame["created_at_utc"] >= last7_utc) & (frame["created_at_utc"] <= end_utc)].copy()
    previous7 = frame[(frame["created_at_utc"] >= previous7_utc) & (frame["created_at_utc"] < last7_utc)].copy()

    def count_level(data: pd.DataFrame, levels: set[str]) -> int:
        return int(data["level"].isin(levels).sum()) if not data.empty else 0

    def count_chat(data: pd.DataFrame, event: str) -> int:
        if data.empty:
            return 0
        messages = data.loc[data["module"].str.casefold() == "chat", "message"].str.split("|", n=1).str[0]
        return int((messages == event).sum())

    total = len(recent30)
    errors = count_level(recent30, {"error", "critical", "fatal"})
    warnings = count_level(recent30, {"warn", "warning"})
    module_counts = recent30["module"].value_counts().to_dict() if total else {}
    active_modules = len(module_counts)
    requests = count_chat(recent30, "chat_request")
    responses = count_chat(recent30, "chat_response")

    # Only UUID-linked events are eligible for outcome classification.
    # Legacy events without an ID remain visible as unlinked, never guessed.
    linked_requests: set[str] = set()
    linked_responses: set[str] = set()
    linked_errors: set[str] = set()
    legacy_requests = legacy_responses = 0
    if not recent30.empty:
        for row in recent30.loc[recent30["module"].str.casefold() == "chat", ["message"]].itertuples(index=False):
            match = re.fullmatch(r"(chat_request|chat_response|chat_error)(?:\|request_id=([0-9a-f]{32}))?", row.message)
            if not match:
                continue
            event, event_id = match.groups()
            if event_id is None:
                if event == "chat_request":
                    legacy_requests += 1
                elif event == "chat_response":
                    legacy_responses += 1
            elif event == "chat_request":
                linked_requests.add(event_id)
            elif event == "chat_response":
                linked_responses.add(event_id)
            elif event == "chat_error":
                linked_errors.add(event_id)
    successful_requests = len((linked_requests & linked_responses) - linked_errors)
    failed_requests = len(linked_requests & linked_errors)
    unfinished_requests = len(linked_requests - linked_responses - linked_errors)
    unlinked_requests = legacy_requests
    unlinked_responses = legacy_responses
    previous_total, last_total = len(previous7), len(last7)
    if previous_total:
        delta_text = f"{(last_total - previous_total) / previous_total * 100:+.1f}%"
    elif last_total:
        delta_text = "új aktivitás (az előző 7 napban 0 esemény)"
    else:
        delta_text = "mindkét időszakban 0 esemény"

    if frame.empty:
        observed_text = "Nem áll rendelkezésre érvényes időbélyegű naplórekord."
    else:
        first_seen = frame["created_at_utc"].min().tz_convert(_ANALYTICS_TZ)
        last_seen = frame["created_at_utc"].max().tz_convert(_ANALYTICS_TZ)
        observed_text = f"{first_seen:%Y-%m-%d %H:%M:%S %Z} – {last_seen:%Y-%m-%d %H:%M:%S %Z}"

    lines = [
        "# 30 napos vezetői analitikai jelentés",
        "",
        f"**Jelentés készítésének időpontja:** {current_local:%Y-%m-%d %H:%M:%S %Z} (Europe/Budapest)",
        f"**Vizsgált 30 napos időablak:** {start_local:%Y-%m-%d %H:%M %Z} – {end_local:%Y-%m-%d %H:%M %Z}",
        "",
        "## Vezetői összefoglaló",
        f"A vizsgált időablakban **{total}** naplózott esemény szerepel **{active_modules}** aktív modultól. "
        f"A naplóban {errors} hibaszintű és {warnings} figyelmeztetési szintű esemény található. "
        "Ez kizárólag a naplózott eseményekre vonatkozik, nem bizonyítja önmagában a teljes rendszer hibamentességét.",
        "",
        "## Projekt- és naplózási időszak – külön kezelve",
        f"- **Supabase-projekt létrehozása:** {created_at:%Y-%m-%d %H:%M:%S %Z} (Europe/Budapest; ellenőrzött projektmetaadat).",
        f"- **A beolvasott naplók tényleges megfigyelt időszaka:** {observed_text}.",
        "- A projekt létrehozási időpontja nem azonos az első naplóbejegyzés időpontjával.",
        "- A megfigyelt időszak a lekérdezésben elérhető, érvényes időbélyegű rekordok minimuma és maximuma; nem bizonyít folyamatos aktivitást a teljes időszakban.",
        "",
        "## 1. Tények – adatbázis",
        f"- Összes naplózott esemény a 30 napos ablakban: **{total}**.",
        f"- Hibaszintű esemény (error/critical/fatal): **{errors}** ({errors / total * 100:.1f}% a naplózott eseményekből)." if total else "- Hibaszintű esemény: 0 (nincs esemény, ezért hibaarány nem számítható).",
        f"- Figyelmeztetés (warn/warning): **{warnings}** ({warnings / total * 100:.1f}% a naplózott eseményekből)." if total else "- Figyelmeztetés: 0 (nincs esemény, ezért arány nem számítható).",
        f"- Chatkérések: **{requests}**; AI-válasz események: **{responses}**.",
        f"- Azonosítóval összerendelt kérések: sikeres **{successful_requests}**, sikertelen **{failed_requests}**, befejezetlen **{unfinished_requests}**.",
        f"- Régi, request_id nélküli események: kérés **{unlinked_requests}**, válasz **{unlinked_responses}** (ezek nem rendelhetők össze megbízhatóan).",
        f"- Aktív modulok száma: **{active_modules}**.",
        "",
        "**Modulonkénti eseményszám (30 nap):**",
    ]
    if module_counts:
        lines.extend(
            f"- {module}: {count} ({count / total * 100:.1f}%)"
            for module, count in sorted(module_counts.items(), key=lambda item: (-item[1], item[0]))
        )
    else:
        lines.append("- Nincs naplózott modulaktivitás ebben az időablakban.")

    lines.extend([
        "",
        "## 2. Rövid távú trend – utolsó 7 nap vs. előző 7 nap",
        f"- Utolsó 7 nap: **{last_total}** esemény.",
        f"- Előző 7 nap: **{previous_total}** esemény.",
        f"- Változás: **{delta_text}**.",
    ])
    if last7.empty:
        lines.append("- Az utolsó 7 napban egyetlen modulhoz sem érkezett naplózott esemény.")
    else:
        last7_modules = last7["module"].value_counts().to_dict()
        lines.append("- Utolsó 7 nap modulmegoszlása: " + ", ".join(
            f"{name}: {count}" for name, count in sorted(last7_modules.items(), key=lambda item: (-item[1], item[0]))
        ))

    lines.extend([
        "",
        "## 3. Következtetések és bizonytalanságok",
        "- A 0 naplózott hibaszintű esemény nem azonos a 0 tényleges hibával: csak a rögzített level mezőket tükrözi.",
        "- Ha egy modulhoz az utolsó 7 napban nem tartozik esemény, az csak naplózási inaktivitást jelez; önmagában nem bizonyítja a modul leállását vagy ütemezési problémáját.",
        "- Az eseményszám nem méri a válaszok minőségét, a felhasználói elégedettséget, az üzleti konverziót vagy a sikeres kézbesítést.",
        "- A sikeres/sikertelen/befejezetlen bontás kizárólag azonosítóval összekapcsolt, a vizsgált időablakban naplózott kérésekre vonatkozik; a régi azonosító nélküli események külön szerepelnek.",
        "- A 7 napos összehasonlítás Europe/Budapest naptári napjai szerint készült; a százalékos változás nevezője az előző 7 nap eseményszáma.",
    ])
    if truncated:
        lines.append("- **Adatlefedettségi korlát:** a lekérdezés elérte az 5000 rekordos korlátot, ezért az összesítés és a megfigyelt időszak nem feltétlenül teljes.")
    lines.extend([
        "",
        "## 4. Rangsorolt javaslatok",
        "1. **Automatizált modulok ütemezésének ellenőrzése:** csak akkor vizsgáld az email_sender, lead_gen vagy dynamic_scraper futását, ha ezeknek az adott héten működniük kellett volna. A naplóhiány önmagában nem bizonyít leállást.",
        "2. **A naplózás teljességének ellenőrzése:** vesd össze a várt futások számát a rögzített eseményekkel, és külön naplózd a megkezdett, sikeres és sikertelen futásokat.",
        "3. **A teljesítménymérés bővítése:** üzleti döntéshez külön mérd a feladat sikerességét, feldolgozási időt és üzleti eredményt; a puszta eseményszám ezek helyettesítésére nem alkalmas.",
        "",
        "## Adatforrás és módszertan",
        "Forrás: Supabase public.logs; module, level, message és created_at mezők. A kérés- és válaszesemények request_id alapján kapcsolódnak; nyers naplóüzenet nem kerül a jelentésbe. A projekt létrehozási időpontja külön, ellenőrzött projektmetaadat.",
    ])
    return "\n".join(lines)


def _change_label(current: int, previous: int) -> str:
    if previous == 0:
        return "Új aktivitás" if current > 0 else "Nincs aktivitás"
    change = ((current - previous) / previous) * 100
    sign = "+" if change > 0 else ""
    return f"{sign}{change:.0f}% az előző időszakhoz képest"


def _metric_card(title: str, value: str, detail: str, icon: str, color: str, spark: list[int]) -> str:
    return (
        f'<div class="jarvis-kpi" style="--kpi-accent:{color}">'
        f'<div class="jarvis-kpi-top"><span class="jarvis-kpi-icon">{icon}</span>'
        f'<span class="jarvis-kpi-value">{escape(value)}</span></div>'
        f'<div class="jarvis-kpi-label">{escape(title)}</div>'
        f'<div class="jarvis-kpi-detail">{escape(detail)}</div>'
        f'<div class="jarvis-kpi-spark">{_sparkline_svg(spark, color)}</div>'
        '</div>'
    )


def _empty_chart(message: str) -> None:
    st.markdown(f'<div class="jarvis-empty">{escape(message)}</div>', unsafe_allow_html=True)


def _chart_layout(fig: go.Figure, height: int = 300) -> go.Figure:
    fig.update_layout(
        template="plotly_dark",
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(0,0,0,0)",
        font={"family": "IBM Plex Sans, Arial, sans-serif", "color": "#B4C0D4", "size": 12},
        margin={"l": 8, "r": 8, "t": 12, "b": 8},
        height=height,
        showlegend=False,
        hoverlabel={"bgcolor": "#141D2D", "bordercolor": "#32415C", "font": {"color": "#E9EEF6"}},
    )
    fig.update_xaxes(
        showgrid=False, zeroline=False, linecolor="#222D42",
        tickfont={"family": "IBM Plex Sans, Arial, sans-serif", "color": "#8393AD"},
    )
    fig.update_yaxes(
        showgrid=True, gridcolor="#222D42", zeroline=False, linecolor="#222D42",
        tickfont={"family": "IBM Plex Sans, Arial, sans-serif", "color": "#8393AD"},
    )
    return fig




def _read_analytics_rows(db: Any, table: str, columns: str, *,
                         start_utc: datetime | None = None,
                         end_utc: datetime | None = None,
                         date_column: str = "created_at",
                         limit: int = 5000) -> list[dict[str, Any]] | None:
    """Bounded, read-only optional source; unavailable modules never break the page."""
    try:
        query = db.table(table).select(columns)
        if start_utc is not None:
            start_value = (
                start_utc.astimezone(_ANALYTICS_TZ).date().isoformat()
                if date_column == "local_day" else start_utc.isoformat()
            )
            query = query.gte(date_column, start_value)
        if end_utc is not None:
            end_value = (
                end_utc.astimezone(_ANALYTICS_TZ).date().isoformat()
                if date_column == "local_day" else end_utc.isoformat()
            )
            query = query.lte(date_column, end_value)
        rows = getattr(query.limit(limit).execute(), "data", None)
        return [row for row in rows if isinstance(row, dict)] if isinstance(rows, list) else None
    except Exception:
        return None


def _render_business_analytics(db: Any, current_start_utc: datetime,
                               now_utc: datetime, selected_range: str) -> None:
    """Cross-module operating overview; every number comes from a named DB source."""
    accounts = _read_analytics_rows(db, "email_sender_accounts",
        "id,sender_email,provider,daily_limit,enabled", limit=500)
    sender_stats = _read_analytics_rows(db, "email_sender_daily_stats",
        "sender_account_id,local_day,sent_count,reserved_count",
        start_utc=current_start_utc, end_utc=now_utc,
        date_column="local_day", limit=5000)
    today_stats = _read_analytics_rows(db, "email_sender_daily_stats",
        "sender_account_id,local_day,sent_count,reserved_count",
        start_utc=now_utc, end_utc=now_utc,
        date_column="local_day", limit=500)
    leads = _read_analytics_rows(db, "leads", "id,status,created_at",
        start_utc=current_start_utc, end_utc=now_utc)
    tasks = _read_analytics_rows(db, "tasks", "id,status,priority,due_at,created_at,completed_at",
        start_utc=current_start_utc, end_utc=now_utc)
    jobs = _read_analytics_rows(db, "company_research_jobs",
        "job_id,status,created_at,updated_at,attempt_count",
        start_utc=current_start_utc, end_utc=now_utc)
    drafts = _read_analytics_rows(db, "lead_email_drafts",
        "id,status,generated_at,approved_at", start_utc=current_start_utc,
        end_utc=now_utc, date_column="generated_at")
    recs = _read_analytics_rows(db, "company_saas_recommendations",
        "id,status,created_at", start_utc=current_start_utc, end_utc=now_utc)
    reviews = _read_analytics_rows(db, "company_saas_recommendation_reviews",
        "id,decision,pricing_signal,created_at,price_amount,price_currency",
        start_utc=current_start_utc, end_utc=now_utc)

    market_signals = _read_analytics_rows(db, "market_intelligence_signals",
        "id,source_kind,status,captured_at,published_at",
        start_utc=current_start_utc, end_utc=now_utc,
        date_column="captured_at", limit=5000)
    market_sources = _read_analytics_rows(db, "market_intelligence_sources",
        "source_key,enabled,last_status,last_fetched_at", limit=100)
    market_runs = _read_analytics_rows(db, "market_intelligence_runs",
        "id,status,started_at,completed_at,sources_checked,items_seen,items_inserted",
        start_utc=current_start_utc, end_utc=now_utc,
        date_column="started_at", limit=500)

    st.markdown("## Üzleti és operatív teljesítmény")
    st.caption(f"Időszak: {selected_range}. A modulok külön adatforrásból számolnak; a nem elérhető adatot nem becsüljük.")
    if accounts is None or sender_stats is None:
        sent = reserved = active_senders = None
    else:
        ids = {str(x.get("id")) for x in accounts}
        sent = sum(int(x.get("sent_count") or 0) for x in sender_stats if str(x.get("sender_account_id")) in ids)
        reserved = sum(int(x.get("reserved_count") or 0) for x in sender_stats if str(x.get("sender_account_id")) in ids)
        active_senders = sum(x.get("enabled") is True for x in accounts)

    metric_rows = [
        ("Kiküldött e-mailek", sent, "Feladói napi számlálók összege"),
        ("Függő e-mail foglalások", reserved, "Le nem zárt küldési foglalások"),
        ("Aktív feladók", active_senders, "Engedélyezett feladói fiókok"),
        ("Új leadek", len(leads) if leads is not None else None, "A kiválasztott időszakban létrehozva"),
        ("Feladatok", len(tasks) if tasks is not None else None, "A kiválasztott időszakban létrehozva"),
        ("Kutatási futások", len(jobs) if jobs is not None else None, "Kutatási job rekordok"),
        ("E-mail piszkozatok", len(drafts) if drafts is not None else None, "Leadhez kötött piszkozatok"),
        ("SaaS-ajánlások", len(recs) if recs is not None else None, "Ajánlási snapshotok"),
        ("Külső piaci jelzések", len(market_signals) if market_signals is not None else None, "RSS-ből begyűjtött hírek és technológiai/szabályozási jelek"),
        ("Aktív piaci források", sum(row.get("enabled") is True for row in market_sources) if market_sources is not None else None, "Engedélyezett külső RSS-források"),
    ]
    for offset in range(0, len(metric_rows), 4):
        cols = st.columns(4, gap="medium")
        for col, (label, value, help_text) in zip(cols, metric_rows[offset:offset+4]):
            with col:
                st.metric(label, "N/A" if value is None else f"{value:,}".replace(",", " "), help=help_text)

    left, right = st.columns([1.2, 1], gap="medium")
    with left:
        with st.container(border=True):
            st.markdown("### Feladói fiókok – napi teljesítmény")
            if accounts is None or sender_stats is None or today_stats is None:
                _empty_chart("A feladói statisztika ebben a környezetben nem érhető el.")
            elif not accounts:
                _empty_chart("Még nincs konfigurált feladói fiók.")
            else:
                totals: dict[str, dict[str, int]] = {}
                for row in sender_stats:
                    item = totals.setdefault(str(row.get("sender_account_id")), {"sent": 0, "reserved": 0})
                    item["sent"] += int(row.get("sent_count") or 0)
                    item["reserved"] += int(row.get("reserved_count") or 0)
                today_by_sender: dict[str, dict[str, int]] = {}
                for row in today_stats:
                    item = today_by_sender.setdefault(str(row.get("sender_account_id")), {"sent": 0, "reserved": 0})
                    item["sent"] += int(row.get("sent_count") or 0)
                    item["reserved"] += int(row.get("reserved_count") or 0)
                html = ["<table class='jarvis-analytics-table'><thead><tr><th>Feladó</th><th>Szolgáltató</th><th>Ma kiküldve</th><th>Ma függő</th><th>Napi limit</th><th>Időszaki küldés</th><th>Állapot</th></tr></thead><tbody>"]
                for account in accounts:
                    item = today_by_sender.get(str(account.get("id")), {"sent": 0, "reserved": 0})
                    period_item = totals.get(str(account.get("id")), {"sent": 0, "reserved": 0})
                    html.append(
                        f"<tr><td>{escape(str(account.get('sender_email') or '—'))}</td>"
                        f"<td>{escape(str(account.get('provider') or '—').upper())}</td>"
                        f"<td>{item['sent']}</td><td>{item['reserved']}</td>"
                        f"<td>{int(account.get('daily_limit') or 0)}</td>"
                        f"<td>{period_item['sent']}</td>"
                        f"<td>{'Aktív' if account.get('enabled') else 'Kikapcsolva'}</td></tr>"
                    )
                html.append("</tbody></table>")
                st.markdown("".join(html), unsafe_allow_html=True)
                st.caption(f"Összesített küldés: {sent or 0}; függő foglalás: {reserved or 0}. Időzóna: Europe/Budapest.")

    with right:
        with st.container(border=True):
            st.markdown("### Modulállapotok")
            groups = [("Leadek", leads), ("Feladatok", tasks), ("Kutatási jobok", jobs),
                      ("E-mail piszkozatok", drafts), ("SaaS-ajánlások", recs),
                      ("Külső piaci jelzések", market_signals), ("Piaci gyűjtési futások", market_runs)]
            shown = False
            for title, rows in groups:
                if rows is None:
                    continue
                shown = True
                counts: dict[str, int] = {}
                for row in rows:
                    key = str(row.get("status") or "nincs státusz")
                    counts[key] = counts.get(key, 0) + 1
                st.markdown(f"**{title}**")
                st.caption(" · ".join(f"{escape(k)}: {v}" for k, v in sorted(counts.items())))
            if not shown:
                _empty_chart("Az üzleti modulok adatai nem olvashatók.")

    with st.container(border=True):
        st.markdown("### Emberi értékelés és üzleti validáció")
        if reviews is None:
            _empty_chart("Az ajánlások emberi értékelése nem érhető el.")
        elif not reviews:
            _empty_chart("A kiválasztott időszakban nincs rögzített értékelés.")
        else:
            decisions: dict[str, int] = {}
            pricing: dict[str, int] = {}
            for row in reviews:
                d = str(row.get("decision") or "ismeretlen")
                p = str(row.get("pricing_signal") or "unverified")
                decisions[d] = decisions.get(d, 0) + 1
                pricing[p] = pricing.get(p, 0) + 1
            st.markdown("**Döntések:** " + " · ".join(f"{escape(k)}: {v}" for k, v in sorted(decisions.items())))
            st.markdown("**Árazási jelzések:** " + " · ".join(f"{escape(k)}: {v}" for k, v in sorted(pricing.items())))
            verified = sum(row.get("pricing_signal") in {"budget_confirmed", "price_accepted", "paid_pilot", "paid_customer"} for row in reviews)
            st.metric("Dokumentált erős árazási jelzés", verified)
            st.caption("Ez ember által rögzített jelzés, nem automatikusan igazolt bevétel vagy fizető ügyfélszám.")

    _render_decision_learning(db)


def _read_decision_learning_rows(db: Any, table: str, order_column: str,
                                 limit: int) -> list[dict[str, Any]] | None:
    """Bounded read-only history read for the decision-learning panel."""
    try:
        result = (
            db.table(table).select("*").order(order_column, desc=True)
            .limit(limit).execute()
        )
        rows = getattr(result, "data", None)
        return [row for row in rows if isinstance(row, dict)] if isinstance(rows, list) else None
    except Exception:
        return None


def build_decision_learning_report(db: Any, *, min_cohort_size: int = 3,
                                   min_benchmark_sample_size: int = 10) -> dict[str, Any]:
    """Build read-only CRM outcome and point-in-time decision benchmark data."""
    leads = _read_analytics_rows(db, "leads", "id,company_name,notes", limit=1500)
    tasks = _read_analytics_rows(
        db, "tasks", "id,lead_id,status,notes,completed_at,created_at", limit=3000
    )
    lifecycle_states = _read_analytics_rows(
        db, "lead_customer_lifecycle", "lead_id,stage,updated_at", limit=1500
    )
    lifecycle_events = _read_analytics_rows(
        db, "lead_customer_lifecycle_events",
        "id,lead_id,event_type,to_stage,summary,created_at", limit=3000
    )
    crm_available = all(
        value is not None
        for value in (leads, tasks, lifecycle_states, lifecycle_events)
    )
    crm_report: dict[str, Any] | None = None
    if crm_available:
        crm_report = build_crm_outcome_learning_report(
            leads or [], tasks or [], lifecycle_states or [], lifecycle_events or [],
            min_cohort_size=min_cohort_size,
        )

    review_events: list[dict[str, Any]] = []
    review_sources = (
        ("lead_review_events", "lead_review", "created_at"),
        ("market_pattern_review_events", "market_pattern_review", "reviewed_at"),
        ("saas_opportunity_review_events", "opportunity_review", "reviewed_at"),
    )
    available_sources: list[str] = []
    unavailable_sources: list[str] = []
    for table, source, timestamp_column in review_sources:
        rows = _read_decision_learning_rows(db, table, timestamp_column, 3000)
        if rows is None:
            unavailable_sources.append(source)
            continue
        available_sources.append(source)
        for event in rows:
            review_events.append({
                **event,
                "source": source,
                "entity_id": event.get("id"),
                "reviewed_at": event.get(timestamp_column),
            })

    benchmark_report: dict[str, Any] | None = None
    if available_sources:
        outcome_rows = crm_report.get("leads", []) if crm_report else []
        enriched_outcomes = attach_lead_review_predictions_to_outcomes(
            outcome_rows, review_events
        )
        benchmark_report = build_human_decision_benchmark(
            review_events, enriched_outcomes,
            min_sample_size=min_benchmark_sample_size,
        )

    return {
        "crm_available": crm_available,
        "crm": crm_report,
        "benchmark_available": bool(available_sources),
        "benchmark": benchmark_report,
        "available_review_sources": available_sources,
        "unavailable_review_sources": unavailable_sources,
        "read_only": True,
        "automatic_score_updates": False,
        "automatic_model_training": False,
        "outreach_triggered": False,
    }


def _render_decision_learning(db: Any) -> None:
    st.markdown("## Döntési tanulás")
    report = build_decision_learning_report(db)
    if not report["crm_available"]:
        st.info("A CRM outcome-adatok egy része nem érhető el; a hiányzó adatot nem tekintjük nulla eredménynek.")
    elif report["crm"] is not None:
        crm = report["crm"]
        counts = crm["counts"]
        metric_values = [
            ("Pozitív eredmény", counts["positive"]),
            ("Negatív eredmény", counts["negative"]),
            ("Válasz nélkül", counts["no_response"]),
            ("Ellentmondás", counts["conflict"]),
            ("Értékelhető csoport", sum(item["eligible_for_learning"] for item in crm["segments"])),
        ]
        cols = st.columns(5, gap="medium")
        for col, (label, value) in zip(cols, metric_values):
            with col:
                st.metric(label, value)

        eligible = [item for item in crm["segments"] if item["eligible_for_learning"]]
        if eligible:
            cohort_rows = [{
                "Csoport": f"{item['dimension']} · {item['value']}",
                "Döntési minta": item["decision_sample_count"],
                "Pozitív": item["positive_count"],
                "Negatív": item["negative_count"],
                "Pozitív arány": f"{item['positive_rate']:.0%}",
            } for item in sorted(
                eligible,
                key=lambda row: (
                    row["positive_rate"] if row["positive_rate"] is not None else -1,
                    row["decision_sample_count"],
                ),
                reverse=True,
            )]
            st.markdown("### Összehasonlítható CRM-csoportok")
            st.dataframe(cohort_rows, width="stretch", hide_index=True)
        else:
            st.info("Még nincs legalább 3 pozitív/negatív döntést tartalmazó összehasonlítható csoport.")

        st.caption(
            f"Leadek: {crm['total_leads']} · besorolt: {crm['classified_leads']} · "
            f"semleges válaszhiány: {counts['no_response']} · kizárt ellentmondás: {counts['conflict']}."
        )

    if not report["benchmark_available"]:
        st.info("Az emberi döntési benchmark egyik review-adatforrása sem érhető el.")
    elif report["benchmark"] is not None:
        benchmark = report["benchmark"]
        st.markdown("### Pontozás és későbbi üzleti eredmények")
        st.caption(
            f"Review esemény: {benchmark['review_event_count']} · "
            f"előzetes score-ral értékelhető: {benchmark['scorable_review_count']} · "
            f"későbbi CRM eredményjelölt: {benchmark['outcome_candidate_count']} · "
            f"összekapcsolható: {benchmark['scorable_outcome_count']}."
        )
        benchmark_rows = []
        for source, metrics in benchmark["human_decision_by_source"].items():
            benchmark_rows.append({
                "Forrás": source,
                "Minta": metrics["sample_count"],
                "ROC AUC": metrics["roc_auc"] if metrics["roc_auc"] is not None else "—",
                "Average precision": metrics["average_precision"] if metrics["average_precision"] is not None else "—",
                "Értelmezhető": "Igen" if metrics["ranking_eligible_for_interpretation"] else "Még nem",
            })
        if benchmark_rows:
            st.dataframe(benchmark_rows, width="stretch", hide_index=True)
        else:
            st.info("Még nincs időben rögzített, emberi döntés előtti pontszám-pillanatkép.")
        outcome = benchmark["later_business_outcome"]
        if outcome["sample_count"]:
            st.caption(
                f"Későbbi CRM-kimenet: n={outcome['sample_count']} · "
                f"ROC AUC={outcome['roc_auc'] if outcome['roc_auc'] is not None else '—'} · "
                f"átlagos pozitív score={outcome['mean_positive_score']} · "
                f"átlagos negatív score={outcome['mean_negative_score']}."
            )
        else:
            st.caption("A későbbi üzleti eredményekhez még nincs elegendő, időben korábbi score-pillanatkép.")

    st.caption(
        "Csak olvasási elemzés. Nem tanít modellt, nem módosít pontszámot, "
        "nem indít megkeresést. Kis mintából nem készül automatikus következtetés."
    )


def render_analytics(db: Any) -> None:
    """Render truthful system and business analytics from read-only Supabase sources."""
    

    now_local = datetime.now(_ANALYTICS_TZ)
    header_time = now_local.strftime("%H:%M")
    render_page_header(
        "Analitika",
        "Egységes áttekintés az e-mail, lead, CRM, kutatás, feladat és rendszer teljesítményéről.",
        "ÜZLETI INTELLIGENCIA / ANALITIKA",
        streamlit_api=st,
    )
    st.markdown(
        f'<div class="jarvis-analytics-status jarvis-analytics-title">◷ &nbsp; Helyi idő · {escape(header_time)} (Europe/Budapest)</div>',
        unsafe_allow_html=True,
    )

    selected_range = st.session_state.get("jarvis_analytics_range", "30 nap")
    if selected_range not in _RANGE_DAYS:
        selected_range = "30 nap"
    period_days = _RANGE_DAYS[selected_range]
    start_date = now_local.date() - timedelta(days=period_days - 1)
    current_start_local = datetime.combine(start_date, time.min, tzinfo=_ANALYTICS_TZ)
    previous_start_local = current_start_local - timedelta(days=period_days)
    current_start_utc = current_start_local.astimezone(timezone.utc)
    previous_start_utc = previous_start_local.astimezone(timezone.utc)
    now_utc = now_local.astimezone(timezone.utc)

    try:
        result = (
            db.table("logs")
            .select("module,level,message,created_at")
            .gte("created_at", previous_start_utc.isoformat())
            .lte("created_at", now_utc.isoformat())
            .order("created_at", desc=True)
            .limit(5000)
            .execute()
        )
        records = result.data or []
    except Exception as exc:
        report_error(
            exc,
            module="jarvis_analytics",
            operation="load_analytics_logs",
            severity="error",
            db=db,
        )
        st.error("Az analitikai naplók most nem tölthetők be.")
        st.caption(f"Hibatípus: {type(exc).__name__}. A meglévő adatokhoz nem történt módosítás.")
        return

    _render_business_analytics(db, current_start_utc, now_utc, selected_range)

    frame = pd.DataFrame(records, columns=["module", "level", "message", "created_at"])
    if not frame.empty:
        frame["created_at_utc"] = pd.to_datetime(frame["created_at"], utc=True, errors="coerce")
        frame = frame.dropna(subset=["created_at_utc"]).copy()
        frame["local_ts"] = frame["created_at_utc"].dt.tz_convert(_ANALYTICS_TZ)
        frame["module"] = frame["module"].fillna("unknown").astype(str)
        frame["level"] = frame["level"].fillna("info").astype(str).str.casefold()
        frame["message"] = frame["message"].fillna("").astype(str)
        frame["module_label"] = frame["module"].map(_module_label)

    if frame.empty:
        current = frame.copy()
        previous = frame.copy()
    else:
        current = frame[frame["created_at_utc"] >= pd.Timestamp(current_start_utc)].copy()
        previous = frame[
            (frame["created_at_utc"] >= pd.Timestamp(previous_start_utc))
            & (frame["created_at_utc"] < pd.Timestamp(current_start_utc))
        ].copy()

    def count_errors(data: pd.DataFrame) -> int:
        return int(data["level"].isin(["error", "critical", "fatal"]).sum()) if not data.empty else 0

    def count_chat_requests(data: pd.DataFrame) -> int:
        return int(((data["module"].str.casefold() == "chat") & (data["message"].str.split("|", n=1).str[0] == "chat_request")).sum()) if not data.empty else 0

    current_events = int(len(current))
    previous_events = int(len(previous))
    current_chat = count_chat_requests(current)
    previous_chat = count_chat_requests(previous)
    current_errors = count_errors(current)
    previous_errors = count_errors(previous)
    def count_warnings(data: pd.DataFrame) -> int:
        return int(data["level"].isin(["warn", "warning"]).sum()) if not data.empty else 0
    current_warnings = count_warnings(current)
    previous_warnings = count_warnings(previous)
    current_modules = int(current["module"].nunique()) if not current.empty else 0
    previous_modules = int(previous["module"].nunique()) if not previous.empty else 0

    daily_index = pd.date_range(start=start_date, end=now_local.date(), freq="D")
    daily_labels = [day.strftime("%Y-%m-%d") for day in daily_index]
    daily_counts = _daily_series(current, daily_labels)

    if current.empty:
        daily_active_modules = [0] * len(daily_labels)
    else:
        daily_active_modules = (
            current.assign(local_day=current["local_ts"].dt.strftime("%Y-%m-%d"))
            .groupby("local_day")["module"].nunique()
            .reindex(daily_labels, fill_value=0)
            .tolist()
        )

    metrics = [
        ("Naplózott események", f"{current_events:,}".replace(",", " "), _change_label(current_events, previous_events), "◉", _COLORS["blue"], daily_counts.tolist()),
        ("Chatkérések", f"{current_chat:,}".replace(",", " "), _change_label(current_chat, previous_chat), "◌", _COLORS["purple"], (
            _daily_series(current, daily_labels, current["message"].str.split("|", n=1).str[0] == "chat_request").tolist()
            if not current.empty else [0] * len(daily_labels)
        )),
        ("Hibajelzések", f"{current_errors:,}".replace(",", " "), _change_label(current_errors, previous_errors), "⚡", _COLORS["cyan"], (
            _daily_series(current, daily_labels, current["level"].isin(["error", "critical", "fatal"])).tolist()
            if not current.empty else [0] * len(daily_labels)
        )),
        ("Figyelmeztetések", f"{current_warnings:,}".replace(",", " "), _change_label(current_warnings, previous_warnings), "!", _COLORS["orange"], (
            _daily_series(current, daily_labels, current["level"].isin(["warn", "warning"])).tolist()
            if not current.empty else [0] * len(daily_labels)
        )),
        ("Aktív modulok", f"{current_modules:,}".replace(",", " "), _change_label(current_modules, previous_modules), "✦", _COLORS["orange"], daily_active_modules),
    ]

    st.markdown(
        '<div class="jarvis-kpi-grid">'
        + "".join(
            _metric_card(title, value, detail, icon, color, spark)
            for title, value, detail, icon, color, spark in metrics
        )
        + "</div>",
        unsafe_allow_html=True,
    )

    st.markdown("<div style='height:16px'></div>", unsafe_allow_html=True)
    left, right = st.columns([1.9, 1.05], gap="medium")

    with left:
        with st.container(border=True):
            trend_title, trend_period = st.columns([1.25, 1.7], gap="small")
            with trend_title:
                st.markdown('<div class="jarvis-panel-title">↗ &nbsp; Naplózott aktivitási trend</div>'
                            '<div class="jarvis-panel-subtitle">Napi eseményszám</div>',
                            unsafe_allow_html=True)
            with trend_period:
                st.radio(
                    "Időszak",
                    options=list(_RANGE_DAYS.keys()),
                    index=list(_RANGE_DAYS.keys()).index(selected_range),
                    horizontal=True,
                    key="jarvis_analytics_range",
                    label_visibility="collapsed",
                )
            if current.empty:
                _empty_chart("Ebben az időszakban még nincs naplózott aktivitás.")
            else:
                trend = go.Figure()
                trend.add_trace(go.Scatter(
                    x=[item.strftime("%Y-%m-%d") for item in daily_index],
                    y=daily_counts.tolist(),
                    mode="lines+markers",
                    line={"color": _COLORS["cyan"], "width": 3, "shape": "spline"},
                    marker={"size": 7, "color": _COLORS["cyan"], "line": {"color": "#D9F8FF", "width": 1}},
                    fill="tozeroy",
                    fillcolor="rgba(0,207,255,.12)",
                    hovertemplate="%{x}<br>%{y} esemény<extra></extra>",
                ))
                trend.update_xaxes(showgrid=False, zeroline=False, tickfont={"color": "#AFC1DC"})
                trend.update_yaxes(showgrid=True, gridcolor="rgba(76,111,151,.18)", zeroline=False,
                                   rangemode="tozero", title=None, tickfont={"color": "#AFC1DC"})
                st.plotly_chart(_chart_layout(trend, 320), width="stretch", config={"displayModeBar": False, "responsive": True})

    with right:
        with st.container(border=True):
            st.markdown('<div class="jarvis-panel-title">◉ &nbsp; Modulaktivitás</div>'
                        '<div class="jarvis-panel-subtitle">A háttérmodulok naplózott eseményeinek megoszlása</div>',
                        unsafe_allow_html=True)
            if current.empty:
                _empty_chart("Nincs megjeleníthető modulaktivitás.")
            else:
                module_counts = current["module_label"].value_counts()
                donut = go.Figure(go.Pie(
                    labels=module_counts.index.tolist(),
                    values=module_counts.values.tolist(),
                    hole=.68,
                    sort=False,
                    marker={"colors": [_COLORS["blue"], _COLORS["purple"], _COLORS["green"], _COLORS["orange"], _COLORS["cyan"]]},
                    textinfo="none",
                    hovertemplate="%{label}<br>%{value} esemény (%{percent})<extra></extra>",
                ))
                donut.update_layout(annotations=[{
                    "text": f"<b>{current_events}</b><br><span style='font-size:10px'>esemény</span>",
                    "showarrow": False, "font": {"color": "#F4F7FF", "size": 20},
                }])
                st.plotly_chart(_chart_layout(donut, 320), width="stretch", config={"displayModeBar": False, "responsive": True})

    bottom_left, bottom_middle, bottom_right = st.columns([1, 1.12, 1.08], gap="medium")

    with bottom_left:
        with st.container(border=True):
            st.markdown('<div class="jarvis-panel-title">◷ &nbsp; Aktivitási időszakok</div>'
                        '<div class="jarvis-panel-subtitle">Az események eloszlása helyi idő szerint</div>',
                        unsafe_allow_html=True)
            if current.empty:
                _empty_chart("Nincs elegendő időbélyeg az aktivitás elemzéséhez.")
            else:
                hours = current["local_ts"].dt.hour
                bins = [0, 6, 12, 18, 24]
                labels = ["00–06", "06–12", "12–18", "18–24"]
                buckets = pd.cut(hours, bins=bins, labels=labels, right=False, include_lowest=True)
                hour_counts = buckets.value_counts(sort=False).reindex(labels, fill_value=0)
                total = int(hour_counts.sum())
                percentages = [(int(value) / total * 100) if total else 0 for value in hour_counts.values]
                activity = go.Figure(go.Bar(
                    x=labels, y=hour_counts.values,
                    marker={"color": [_COLORS["blue"], "#2187E8", "#3B9AD8", "#1761B8"],
                            "line": {"color": "#4BB9FF", "width": 1}},
                    text=[f"{value:.0f}%" for value in percentages],
                    textposition="outside",
                    hovertemplate="%{x}<br>%{y} esemény<extra></extra>",
                ))
                activity.update_xaxes(showgrid=False, tickfont={"color": "#AFC1DC"})
                activity.update_yaxes(showgrid=False, visible=False, rangemode="tozero")
                st.plotly_chart(_chart_layout(activity, 235), width="stretch", config={"displayModeBar": False, "responsive": True})

    with bottom_middle:
        with st.container(border=True):
            st.markdown('<div class="jarvis-panel-title">✦ &nbsp; Főbb modulok</div>'
                        '<div class="jarvis-panel-subtitle">Modulonkénti eseményszám a kiválasztott időszakban</div>',
                        unsafe_allow_html=True)
            if current.empty:
                _empty_chart("Még nincs elegendő adat a modulok összehasonlításához.")
            else:
                module_counts = current["module_label"].value_counts().sort_values(ascending=True)
                module_total = max(int(module_counts.sum()), 1)
                bar = go.Figure(go.Bar(
                    x=module_counts.values,
                    y=module_counts.index.tolist(),
                    orientation="h",
                    marker={"color": [_COLORS["blue"], _COLORS["purple"], _COLORS["green"], _COLORS["orange"], _COLORS["cyan"]]},
                    text=[f"{(value / module_total) * 100:.0f}%" for value in module_counts.values],
                    textposition="outside",
                    hovertemplate="%{y}<br>%{x} esemény<extra></extra>",
                ))
                bar.update_xaxes(visible=False, range=[0, max(int(module_counts.max()) * 1.25, 1)])
                bar.update_yaxes(showgrid=False, tickfont={"color": "#DCE8FA"})
                st.plotly_chart(_chart_layout(bar, 235), width="stretch", config={"displayModeBar": False, "responsive": True})

    with bottom_right:
        with st.container(border=True):
            st.markdown('<div class="jarvis-panel-title">◷ &nbsp; Legutóbbi aktivitás</div>'
                        '<div class="jarvis-panel-subtitle">Legfrissebb naplózott események</div>',
                        unsafe_allow_html=True)
            if current.empty:
                _empty_chart("Még nincs megjeleníthető esemény.")
            else:
                recent_rows = current.sort_values("created_at_utc", ascending=False).head(8).to_dict("records")
                recent_html = []
                for row in recent_rows:
                    event_time = row["local_ts"]
                    local_time = (
                        event_time.strftime("%H:%M")
                        if event_time.date() == now_local.date()
                        else event_time.strftime("%d.%m %H:%M")
                    )
                    is_error = str(row.get("level") or "").casefold() in {"error", "critical", "fatal", "warn", "warning"}
                    dot_class = "jarvis-recent-dot error" if is_error else "jarvis-recent-dot"
                    description = escape(_activity_label(row))
                    recent_html.append(
                        f'<div class="jarvis-recent"><span class="{dot_class}"></span>'
                        f'<span class="jarvis-recent-time">{local_time}</span>'
                        f'<span class="jarvis-recent-label">{description}</span></div>'
                    )
                st.markdown("".join(recent_html), unsafe_allow_html=True)

    with st.expander("Naplóesemények keresése és szűrése", expanded=False):
        st.caption("A szűrők csak az alábbi részletes listát érintik; a fenti mutatók a teljes kiválasztott időszakot összesítik.")
        search_col, level_col = st.columns([2, 1], gap="medium")
        with search_col:
            event_query = st.text_input(
                "Keresés a naplóban",
                placeholder="Modul, esemény vagy részletszöveg…",
                key="jarvis_analytics_event_search",
            ).strip().casefold()
        with level_col:
            level_options = ["Összes szint", "info", "warning", "error", "critical", "fatal"]
            selected_level = st.selectbox(
                "Naplószint",
                options=level_options,
                key="jarvis_analytics_event_level",
            )
        filtered_events = current.copy()
        if selected_level != "Összes szint":
            if selected_level == "warning":
                filtered_events = filtered_events[filtered_events["level"].isin(["warn", "warning"])]
            else:
                filtered_events = filtered_events[filtered_events["level"] == selected_level]
        if event_query:
            searchable = (
                filtered_events["module"].str.casefold()
                + " " + filtered_events["level"].str.casefold()
                + " " + filtered_events["message"].str.casefold()
            )
            filtered_events = filtered_events[searchable.str.contains(event_query, regex=False, na=False)]
        st.caption(f"{len(filtered_events)} találat · legfeljebb 100 esemény jelenik meg")
        if filtered_events.empty:
            st.info("Nincs a szűrésnek megfelelő naplóesemény.")
        else:
            detail = filtered_events.sort_values("created_at_utc", ascending=False).head(100).copy()
            detail["Időpont"] = detail["local_ts"].dt.strftime("%Y-%m-%d %H:%M:%S")
            detail["Modul"] = detail["module_label"]
            detail["Szint"] = detail["level"]
            detail["Esemény"] = detail["message"].str.slice(0, 500)
            st.dataframe(
                detail[["Időpont", "Modul", "Szint", "Esemény"]],
                use_container_width=True,
                hide_index=True,
            )

    if len(records) >= 5000:
        st.warning("Az elérhető naplóbejegyzések elérték az 5000-es lekérdezési korlátot; az összesítés nem biztos, hogy teljes.")
    st.markdown(
        '<div class="jarvis-data-note">Az analitika tényleges naplóadatokra épül. A chatüzenetek és AI-válaszok tartalma nem kerül a naplóba; nem mért mutatókhoz nem jelenítünk meg becslést.</div>',
        unsafe_allow_html=True,
    )
