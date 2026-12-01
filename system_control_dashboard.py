"""Central JARVIS system-control overview.

Only controls backed by authenticated, audited runtime operations are actionable.
Environment- and workflow-managed automations are shown transparently as such;
the page never pretends that a UI toggle can override server-side safety gates.
"""
from __future__ import annotations

from typing import Any

import streamlit as st

from jarvis_auth import has_permission
from jarvis_common import env_bool
from email_utils import EMAIL_DELIVERY_ENABLED
from company_research_ops_dashboard import (
    _nonnegative_int,
    load_worker_control_state,
    set_worker_paused,
)
from jarvis_visual_system import render_workspace_eyebrow


def _status_label(active: bool) -> str:
    return "Aktív" if active else "Kikapcsolva"


def _render_automation_card(
    title: str,
    status: str,
    detail: str,
    *,
    tone: str = "info",
) -> None:
    with st.container(border=True):
        st.markdown(f"**{title}**")
        if tone == "success":
            st.success(status)
        elif tone == "warning":
            st.warning(status)
        elif tone == "error":
            st.error(status)
        else:
            st.info(status)
        st.caption(detail)


def render_system_control_page(
    db: Any,
    *,
    auth_enabled: bool,
    role: str | None,
) -> None:
    """Render the central automation and safety-control page."""
    render_workspace_eyebrow("SYSTEM CONTROL / AUTOMATION GOVERNANCE", st)
    st.title("Rendszervezérlő")
    st.caption(
        "Automatizmusok, futási állapotok, költségkorlátok és biztonsági kapuk "
        "egyetlen felügyeleti nézetben."
    )

    if not auth_enabled or not has_permission(role, "research.manage"):
        st.error("A Rendszervezérlő használatához adminisztrátori vagy operátori jogosultság szükséges.")
        return

    st.markdown("### Automatizmusok állapota")
    col1, col2 = st.columns(2)
    with col1:
        _render_automation_card(
            "Automatikus cégkutatás",
            _status_label(env_bool("JARVIS_COMPANY_RESEARCH_SCHEDULE_ENABLED", False)),
            "A GitHub Actions ütemezett kutatási workflow-ja ezt a szerveroldali kapcsolót ellenőrzi.",
            tone="success" if env_bool("JARVIS_COMPANY_RESEARCH_SCHEDULE_ENABLED", False) else "warning",
        )
        _render_automation_card(
            "Bejövő e-mail figyelése",
            _status_label(env_bool("EMAIL_INBOX_MONITOR_ENABLED", False)),
            "Csak a bejövő levelek és leiratkozási kérelmek feldolgozása. Kimenő levelet nem küld.",
            tone="success" if env_bool("EMAIL_INBOX_MONITOR_ENABLED", False) else "warning",
        )
        _render_automation_card(
            "Napi vezetői briefing",
            "Ütemezett workflow",
            "A GitHub Actions naponta készít olvasási célú jelentést; futása a GitHub Actions konfigurációjától függ.",
        )
    with col2:
        _render_automation_card(
            "Kimenő e-mailküldés",
            "Kódszinten tiltva",
            "A felületi kapcsoló, környezeti változó vagy felhasználói jóváhagyás sem tudja feloldani. Külön kód- és biztonsági felülvizsgálat szükséges.",
            tone="error",
        )
        _render_automation_card(
            "Proaktív monitorozás",
            "Ütemezett workflow",
            "A napi monitor csak jelentést készít. A futás a GitHub Actions konfigurációjától függ.",
        )
        _render_automation_card(
            "Automatikus válasz e-mailre",
            "Tiltva",
            "A bejövő postafiók figyelése nem jogosít fel automatikus válaszküldésre.",
            tone="warning",
        )

    st.divider()
    st.markdown("### Cégkutatási worker")
    st.caption("Ez az automatizmus közvetlenül, hitelesített adatbázis-művelettel vezérelhető.")
    try:
        state = load_worker_control_state(db)
    except Exception as exc:
        st.error("A worker állapota nem olvasható. A vezérlést biztonsági okból letiltottuk.")
        st.caption(type(exc).__name__)
        return

    if not isinstance(state.get("paused"), bool) or not state.get("updated_at"):
        st.error("Hiányos worker-vezérlési állapot; biztonsági okból nincs módosítási lehetőség.")
        return

    paused = state["paused"]
    if paused:
        st.warning("A worker jelenleg szünetel.")
    else:
        st.success("A worker jelenleg engedélyezett állapotban van.")

    counts = state.get("counts") if isinstance(state.get("counts"), dict) else {}
    labels = (("Várakozik", "queued"), ("Fut", "running"), ("Újrapróbálás", "retry_wait"),
              ("Sikeres", "succeeded"), ("Hibazsák", "dead_letter"))
    metrics = st.columns(len(labels))
    for column, (label, key) in zip(metrics, labels):
        column.metric(label, _nonnegative_int(counts.get(key, 0)))

    budget = state.get("budget_today") if isinstance(state.get("budget_today"), dict) else {}
    reserved = _nonnegative_int(budget.get("reserved_microusd", 0)) / 1_000_000
    committed = _nonnegative_int(
        budget.get("committed_microusd", budget.get("reserved_microusd", 0))
    ) / 1_000_000
    actual = _nonnegative_int(budget.get("actual_microusd", 0)) / 1_000_000
    limit = _nonnegative_int(budget.get("limit_microusd", 0)) / 1_000_000
    b1, b2, b3, b4 = st.columns(4)
    b1.metric("Függő foglalás", f"${reserved:,.4f}")
    b2.metric("Lekötött költség", f"${committed:,.4f}")
    b3.metric("Tényleges költség", f"${actual:,.4f}")
    b4.metric("Napi keret", f"${limit:,.4f}" if limit else "Nincs beállítva")

    with st.form("jarvis_system_worker_control"):
        note = st.text_input(
            "Indoklás (kötelező)",
            placeholder="Pl. költségellenőrzés / karbantartás",
            max_chars=500,
        )
        action = st.radio(
            "Worker művelet",
            ("Szüneteltetés" if not paused else "Folytatás",),
            horizontal=True,
        )
        submitted = st.form_submit_button(
            "Worker szüneteltetése" if not paused else "Worker folytatása",
            type="primary",
            use_container_width=True,
        )
    if submitted:
        if len(note.strip()) < 5:
            st.error("Adj meg legalább 5 karakteres indoklást.")
            return
        try:
            set_worker_paused(db, paused=not paused, note=note.strip())
        except Exception as exc:
            st.error("A worker állapotát nem sikerült módosítani.")
            st.caption(type(exc).__name__)
            return
        st.success("A worker vezérlési állapota frissült.")
        st.rerun()

    st.caption(f"Utolsó vezérlési módosítás: {state.get('updated_at')}")
    st.divider()
    st.markdown("### Biztonsági szabályok")
    st.markdown(
        "- Kimenő e-mailküldés: kódszinten tiltott; ezt ez az oldal nem írhatja felül.\n"
        "- Worker vezérlés: hitelesített admin/operator RPC, kötelező indoklással és naplózással.\n"
        "- Kutatási költségek: a szerveroldali napi keret és kvótakapu marad érvényben.\n"
        "- Ütemezett workflow-k: a GitHub Actions beállításai kezelik; itt csak a ténylegesen ellenőrizhető állapot jelenik meg."
    )
