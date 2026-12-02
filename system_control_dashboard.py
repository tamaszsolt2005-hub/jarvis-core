"""Central JARVIS system-control overview.

Only controls backed by authenticated, audited runtime operations are actionable.
Environment- and workflow-managed automations are shown transparently as such;
the page never pretends that a UI toggle can override server-side safety gates.
"""
from __future__ import annotations

from typing import Any

import streamlit as st

from jarvis_auth import has_permission
from automation_control import load_automation_controls_state, set_automation_controls
from company_research_ops_dashboard import (
    _nonnegative_int,
    load_worker_control_state,
    set_worker_paused,
)
from jarvis_visual_system import render_page_header, render_summary_metrics, render_workspace_eyebrow  # legacy test seam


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
    render_page_header("Rendszervezérlő", "Automatizmusok, futási állapotok, költségkorlátok és biztonsági kapuk egyetlen felügyeleti nézetben.", "SYSTEM CONTROL / AUTOMATION GOVERNANCE", streamlit_api=st)

    if not auth_enabled or not has_permission(role, "research.manage"):
        st.error("A Rendszervezérlő használatához adminisztrátori vagy operátori jogosultság szükséges.")
        return

    st.markdown("### Ütemezett automatizmusok")
    automation_specs = (
        ("company_research_schedule", "Automatikus cégkutatás",
         "Új kutatási feladatokat keres és a meglévő dossziékat frissíti. A szerveroldali költségkeret és worker-pause kapu ettől függetlenül érvényes."),
        ("email_inbox_monitor", "Bejövő e-mail figyelése",
         "Csak a bejövő válaszokat és leiratkozási kérelmeket dolgozza fel. Automatikus válasz vagy kimenő levél nem engedélyezett."),
        ("daily_briefing", "Napi vezetői briefing",
         "Olvasási célú, napi összefoglalót készít a meglévő JARVIS-adatokból."),
        ("proactive_monitor", "Proaktív monitorozás",
         "A meglévő adatok változásait figyeli, és egy technikai pillanatképet frissít. Nem módosít leadet vagy feladatot, nem küld üzenetet és nem indít külső megkeresést."),
        ("global_lead_research", "Globális cégkutatás",
         "Nyilvános céges információkat kutat; nem ad kapcsolatfelvételi engedélyt és nem küld e-mailt."),
    )
    try:
        automation_state = load_automation_controls_state(db)
    except Exception as exc:
        st.error("Az automatizmusok adatbázis-állapota nem olvasható; a kapcsolókat biztonsági okból letiltottuk.")
        st.caption(type(exc).__name__)
        return

    with st.form("jarvis_automation_controls_form"):
        selected_controls: dict[str, bool] = {}
        control_columns = st.columns(2)
        for index, (key, title, detail) in enumerate(automation_specs):
            item = automation_state.get(key)
            if not isinstance(item, dict) or not isinstance(item.get("enabled"), bool):
                st.error(f"Hiányos adatbázis-állapot: {title}. A módosítás le van tiltva.")
                return
            with control_columns[index % 2]:
                selected_controls[key] = st.toggle(
                    title,
                    value=item["enabled"],
                    key=f"jarvis_automation_toggle_{key}",
                    help=detail,
                )
                st.caption(detail)
                st.caption(
                    f"Állapot: {'Bekapcsolva' if item['enabled'] else 'Kikapcsolva'} · "
                    f"utolsó módosítás: {item.get('updated_at') or 'nincs adat'}"
                )
        change_note = st.text_input(
            "Módosítás indoka (kötelező, legalább 5 karakter)",
            max_chars=500,
            placeholder="Pl. napi működés engedélyezése / karbantartás",
        )
        save_controls = st.form_submit_button(
            "Automatizmusok mentése",
            type="primary",
            use_container_width=True,
        )
    st.caption(
        "A mentés nem indít azonnali futást. A módosítás a következő ütemezett "
        "vagy kézzel indított GitHub Actions-futásnál lép érvénybe."
    )
    if save_controls:
        changed = {
            key: enabled
            for key, enabled in selected_controls.items()
            if automation_state[key]["enabled"] is not enabled
        }
        if not changed:
            st.info("Nem történt változás.")
        elif len(change_note.strip()) < 5:
            st.error("Adj meg legalább 5 karakteres indoklást.")
        else:
            try:
                set_automation_controls(db, changed, note=change_note.strip())
            except Exception as exc:
                st.error("Az automatizmusok módosítása nem sikerült. Ellenőrizd az adatbázis-kapcsolatot és töltsd újra az oldalt.")
                st.caption(type(exc).__name__)
                return
            st.success("Az automatizmusok adatbázisban rögzített állapota frissült.")
            st.rerun()

    recent_events = automation_state.get("recent_events")
    st.markdown("#### Kapcsolómódosítások naplója")
    if isinstance(recent_events, list) and recent_events:
        st.dataframe(recent_events, width="stretch", hide_index=True)
    else:
        st.caption("Még nincs rögzített automatizmus-kapcsoló módosítás.")

    st.markdown("### Kimenő e-mail és automatikus válasz")
    col1, col2 = st.columns(2)
    with col1:
        _render_automation_card(
            "Kimenő e-mailküldés",
            "Kódszinten tiltva",
            "Ezt a vezérlőoldal nem tudja feloldani. Külön kód- és biztonsági felülvizsgálat szükséges.",
            tone="error",
        )
    with col2:
        _render_automation_card(
            "Automatikus válasz e-mailre",
            "Tiltva",
            "A bejövő postafiók figyelése nem jogosít fel automatikus válaszküldésre.",
            tone="warning",
        )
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
    render_summary_metrics(
        [(label, _nonnegative_int(counts.get(key, 0))) for label, key in labels],
        streamlit_api=st,
    )

    budget = state.get("budget_today") if isinstance(state.get("budget_today"), dict) else {}
    reserved = _nonnegative_int(budget.get("reserved_microusd", 0)) / 1_000_000
    committed = _nonnegative_int(
        budget.get("committed_microusd", budget.get("reserved_microusd", 0))
    ) / 1_000_000
    actual = _nonnegative_int(budget.get("actual_microusd", 0)) / 1_000_000
    limit = _nonnegative_int(budget.get("limit_microusd", 0)) / 1_000_000
    render_summary_metrics(
        [
            ("Függő foglalás", f"${reserved:,.4f}"),
            ("Lekötött költség", f"${committed:,.4f}"),
            ("Tényleges költség", f"${actual:,.4f}"),
            ("Napi keret", f"${limit:,.4f}" if limit else "Nincs beállítva"),
        ],
        streamlit_api=st,
        min_card_width=165,
    )

    with st.form("jarvis_system_worker_control"):
        note = st.text_input(
            "Indoklás (kötelező)",
            placeholder="Pl. költségellenőrzés / karbantartás",
            max_chars=500,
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
        "- Ütemezett automatizmusok: adatbázis-kapcsolók vezérlik; hiányzó adat vagy DB-hiba esetén a futás tiltott.\n"
        "- Minden módosítás admin/operator jogosultságot és kötelező indoklást igényel, auditnaplóba kerül."
    )
