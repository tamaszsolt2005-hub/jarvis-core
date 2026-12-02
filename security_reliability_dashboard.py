"""Admin-only, read-only security and reliability overview."""
from __future__ import annotations

from typing import Any

import pandas as pd
import streamlit as st

from automation_control import load_automation_controls_state
from company_research_ops_dashboard import _build_ops_alerts, load_worker_control_state
from email_utils import EMAIL_DELIVERY_ENABLED
from jarvis_auth import ROLE_PERMISSIONS, has_permission
from jarvis_common import get_secret
from jarvis_visual_system import render_page_header, render_summary_metrics


def build_security_configuration(auth_enabled: bool, role: str | None) -> list[dict[str, Any]]:
    """Expose configuration presence only; never return secret values."""
    supabase_key_names = (
        ("SUPABASE_PUBLISHABLE_KEY", "SUPABASE_ANON_KEY")
        if auth_enabled else ("SUPABASE_SERVICE_ROLE_KEY", "SUPABASE_KEY")
    )
    has_supabase_key = any(bool(get_secret(name)) for name in supabase_key_names)
    return [
        {"control": "Egyéni Supabase Auth", "status": "Aktív" if auth_enabled else "Legacy mód", "ok": auth_enabled},
        {"control": "Supabase URL", "status": "Beállítva" if get_secret("SUPABASE_URL") else "Hiányzik", "ok": bool(get_secret("SUPABASE_URL"))},
        {"control": "Supabase kulcs konfiguráció", "status": "Beállítva" if has_supabase_key else "Hiányzik", "ok": has_supabase_key},
        {"control": "Gemini API konfiguráció", "status": "Beállítva" if get_secret("GEMINI_API_KEY") else "Hiányzik", "ok": bool(get_secret("GEMINI_API_KEY"))},
        {"control": "Kimenő e-mail biztonsági zár", "status": "Tiltva" if EMAIL_DELIVERY_ENABLED is False else "Ellenőrizendő", "ok": EMAIL_DELIVERY_ENABLED is False},
        {"control": "Aktuális szerepkör", "status": str(role or "ismeretlen"), "ok": role == "admin"},
    ]


def _rpc_row(response: Any) -> dict[str, Any]:
    data = getattr(response, "data", None)
    if isinstance(data, dict):
        return data
    if isinstance(data, list) and data and isinstance(data[0], dict):
        return data[0]
    raise RuntimeError("The audit verification RPC returned an unexpected response.")


def load_audit_chain_status(db: Any) -> dict[str, Any]:
    """Verify the append-only audit chain without reading or mutating audit rows."""
    if db is None or not callable(getattr(db, "rpc", None)):
        raise ValueError("An authenticated database client is required.")
    response = db.rpc("verify_logs_audit_chain", {}).execute()
    return _rpc_row(response)


def render_security_reliability_page(
    db: Any,
    *,
    auth_enabled: bool,
    role: str | None,
) -> None:
    render_page_header(
        "Security & Reliability Center",
        "Központi, csak olvasási biztonsági áttekintés: hozzáférési szerepkör, kritikus konfigurációs kapuk, auditlánc és worker-állapot.",
        "GOVERNANCE / SECURITY & RELIABILITY",
        streamlit_api=st,
    )
    if not auth_enabled or not has_permission(role, "system.diagnostics"):
        st.error("A Security & Reliability Center kizárólag ellenőrzött adminisztrátori Supabase Auth munkamenettel érhető el.")
        return

    config_rows = build_security_configuration(auth_enabled, role)
    try:
        worker = load_worker_control_state(db)
        worker_ok = isinstance(worker.get("paused"), bool) and bool(worker.get("updated_at"))
        alerts = _build_ops_alerts(worker) if worker_ok else [{
            "severity": "error",
            "message": "A worker állapota hiányos; a felügyeleti állapot nem tekinthető egészségesnek.",
        }]
    except Exception as exc:
        worker = {}
        worker_ok = False
        alerts = [{"severity": "error", "message": f"A worker állapota nem olvasható ({type(exc).__name__})."}]

    try:
        automation = load_automation_controls_state(db)
        automation_keys = (
            "company_research_schedule",
            "email_inbox_monitor",
            "daily_briefing",
            "proactive_monitor",
            "global_lead_research",
        )
        automation_ok = all(
            isinstance(automation.get(key), dict)
            and isinstance(automation[key].get("enabled"), bool)
            for key in automation_keys
        )
        automation_count = sum(
            bool(automation[key]["enabled"])
            for key in automation_keys
            if isinstance(automation.get(key), dict)
            and isinstance(automation[key].get("enabled"), bool)
        )
    except Exception:
        automation_ok = False
        automation_count = 0

    try:
        audit = load_audit_chain_status(db)
        audit_ok = audit.get("ok") is True
        audit_detail = (
            f"{audit.get('total_entries', 0)} bejegyzés · "
            f"{audit.get('invalid_hashes', 0)} hibás hash · "
            f"{audit.get('missing_predecessors', 0)} hiányzó előd · "
            f"{audit.get('forks', 0)} elágazás"
        )
    except Exception as exc:
        audit_ok = False
        audit_detail = f"Az auditlánc nem ellenőrizhető ({type(exc).__name__}); ellenőrizd az auditmigrációt és az RPC-jogosultságot."

    checks = config_rows + [
        {"control": "Worker állapot", "status": "Olvasható" if worker_ok else "Hiba / hiányos", "ok": worker_ok},
        {"control": "Automatizmus-kapcsolók", "status": "Olvashatók" if automation_ok else "Hiányos / nem elérhető", "ok": automation_ok},
        {"control": "Audit hash-lánc", "status": "Érvényes" if audit_ok else "Ellenőrzendő", "ok": audit_ok},
    ]
    passed = sum(bool(row["ok"]) for row in checks)
    render_summary_metrics(
        [
            ("Sikeres kontroll", f"{passed}/{len(checks)}"),
            ("Aktív automatizmusok", automation_count if automation_ok else "—"),
            ("Worker hibajelzések", len(alerts)),
            ("Auditbejegyzések", audit.get("total_entries", "—") if "audit" in locals() else "—"),
        ],
        streamlit_api=st,
        min_card_width=165,
    )

    controls_tab, worker_tab, access_tab = st.tabs(
        ["Biztonsági kontrollok", "Megbízhatóság", "Jogosultságok"]
    )
    with controls_tab:
        st.dataframe(pd.DataFrame(checks), width="stretch", hide_index=True)
        if audit_ok:
            st.success(f"Az audit hash-lánc ellenőrzése sikeres. {audit_detail}")
        else:
            st.error(f"Az audit hash-lánc ellenőrzése nem igazolt. {audit_detail}")
        st.caption("A konfigurációs ellenőrzés kizárólag a titkok jelenlétét jelzi; értékeket, tokeneket és kulcsokat nem jelenít meg.")
    with worker_tab:
        if worker_ok:
            if worker.get("paused"):
                st.warning("A cégkutatási worker szünetel.")
            else:
                st.success("A cégkutatási worker engedélyezett állapotban van.")
            for alert in alerts:
                if alert["severity"] == "error":
                    st.error(alert["message"])
                else:
                    st.warning(alert["message"])
            if not alerts:
                st.success("Nincs aktív worker-költség-, lease- vagy hibazsák-riasztás.")
            st.caption(f"Utolsó worker-vezérlési módosítás: {worker.get('updated_at')}")
        else:
            st.error("A worker megbízhatósági állapota nem igazolható.")
        if not automation_ok:
            st.warning("Az automatizmusok állapota nem olvasható teljesen; a vezérlést a Rendszervezérlő fail-closed módon kezeli.")
    with access_tab:
        role_rows = [
            {"szerepkör": role_name, "jogosultságok": ", ".join(sorted(permissions))}
            for role_name, permissions in ROLE_PERMISSIONS.items()
        ]
        st.dataframe(pd.DataFrame(role_rows), width="stretch", hide_index=True)
        st.info("A szerepkörök forrása a szerveroldali, megbízható app_metadata RBAC. Ismeretlen vagy hiányzó szerepkör esetén a hozzáférés tiltott.")
        st.caption("Az Audit napló külön admin hitelesítést használ. Ez az oldal nem módosít jogosultságot, konfigurációt, automatizmust vagy üzleti adatot.")

    st.caption("Csak olvasási felügyelet · nincs workerindítás, nincs adatbázis-írás, nincs e-mailküldés és nincs éles konfigurációmódosítás.")
