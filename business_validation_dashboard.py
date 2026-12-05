"""Authenticated shared-workspace UI for first-party business validation."""
from __future__ import annotations

from datetime import date
from typing import Any

import pandas as pd
import streamlit as st

from business_validation_engine import build_business_validation_plan
from opportunity_customer_validation import (
    CustomerValidationError,
    validate_commercial_signal,
    validate_customer_interview,
    evaluate_pilot_gate,
)


def _rows(db: Any, table: str, columns: str, limit: int) -> list[dict[str, Any]]:
    response = db.table(table).select(columns).limit(limit).execute()
    data = getattr(response, "data", None)
    if not isinstance(data, list):
        raise RuntimeError(f"{table}_read_failed")
    return [dict(item) for item in data if isinstance(item, dict)]


def _insert(db: Any, table: str, payload: dict[str, Any]) -> None:
    response = db.table(table).insert(payload).execute()
    if getattr(response, "data", None) is None:
        raise RuntimeError(f"{table}_insert_failed")


def _company_options(lead_names: dict[str, str]) -> tuple[list[str], dict[str, str]]:
    ids = sorted(lead_names)
    return ids, {key: f"{lead_names[key]} · {key[:8]}" for key in ids}


def render_business_validation_tab(
    db: Any,
    *,
    opportunities: list[dict[str, Any]],
    patterns: list[dict[str, Any]],
    pains: list[dict[str, Any]],
    lead_names: dict[str, str],
) -> None:
    st.subheader("Ügyfélvalidáció · interjúk, WTP és pilot")
    st.caption(
        "A desk research önmagában nem ügyfélbizonyíték. Itt csak első kézből származó, "
        "anonimizált összefoglalót rögzíts. Nincs automatikus kapcsolatfelvétel vagy e-mailküldés."
    )

    try:
        cycles = _rows(
            db, "opportunity_validation_cycles",
            "id,opportunity_id,market_pattern_id,target_segment,hypothesis,status,minimum_interviews,minimum_distinct_companies,created_at",
            200,
        )
        interviews = _rows(
            db, "opportunity_customer_interviews",
            "id,validation_cycle_id,company_id,occurred_on,participant_role,problem_summary,recent_example,frequency,impact_summary,workaround,contradicting_evidence,consent_status,recording_stored,created_at",
            500,
        )
        commercial = _rows(
            db, "opportunity_commercial_signals",
            "id,validation_cycle_id,company_id,offer_description,wtp_tier,budget_status,evidence_summary,amount,currency,billing_period,price_reaction,written_evidence_ref,payment_reference,procurement_step,created_at",
            500,
        )
        pilots = _rows(
            db, "opportunity_pilot_proposals",
            "id,validation_cycle_id,company_id,status,scope,exclusions,customer_owner_role,stop_conditions,starts_on,ends_on,commercial_type,amount,currency,kpis,internal_approved,customer_approved,created_at",
            200,
        )
    except Exception as exc:
        st.warning(
            "A validációs adattáblák nem olvashatók. A migrációkat helyi, izolált Supabase-en "
            "kell ellenőrizni, mielőtt az adatfelvitel aktiválható. "
            f"Technikai részlet: {type(exc).__name__}"
        )
        return

    render_metrics = [
        ("Ciklus", len(cycles)), ("Interjú", len(interviews)),
        ("WTP-jel", len(commercial)), ("Pilot", len(pilots)),
    ]
    st.metric("Validációs rekordok", sum(value for _, value in render_metrics))
    st.dataframe(pd.DataFrame([{"Típus": name, "Darab": value} for name, value in render_metrics]),
                 width="stretch", hide_index=True)

    pattern_by_id = {str(item.get("id")): item for item in patterns if item.get("id")}
    opportunity_by_id = {str(item.get("id")): item for item in opportunities if item.get("id")}
    company_ids, company_labels = _company_options(lead_names)

    with st.expander("Új validációs ciklus", expanded=not cycles):
        eligible_opps = [
            item for item in opportunities
            if item.get("id") and item.get("market_pattern_id")
            and str(item.get("market_pattern_id")) in pattern_by_id
        ]
        if not eligible_opps:
            st.info("Előbb hozz létre olyan SaaS-lehetőséget, amely meglévő piaci mintázathoz kapcsolódik.")
        else:
            labels = {
                str(item["id"]): f"{item.get('name') or 'Névtelen lehetőség'} · {str(item['id'])[:8]}"
                for item in eligible_opps
            }
            with st.form("business_validation_cycle_form"):
                opp_id = st.selectbox("SaaS-lehetőség", list(labels), format_func=lambda value: labels[value])
                target = st.text_input("Célvevői szegmens")
                hypothesis = st.text_area("Validálandó hipotézis", max_chars=2000)
                min_interviews = st.number_input("Minimum érvényes interjú", min_value=1, max_value=100, value=5)
                min_companies = st.number_input("Minimum különböző cég", min_value=1, max_value=100, value=3)
                create_cycle = st.form_submit_button("Validációs ciklus létrehozása")
            if create_cycle:
                opportunity = opportunity_by_id[opp_id]
                pattern_id = str(opportunity["market_pattern_id"])
                if not hypothesis.strip():
                    st.error("A hipotézis kötelező.")
                else:
                    try:
                        _insert(db, "opportunity_validation_cycles", {
                            "opportunity_id": opp_id,
                            "market_pattern_id": pattern_id,
                            "target_segment": target.strip(),
                            "hypothesis": hypothesis.strip(),
                            "minimum_interviews": int(min_interviews),
                            "minimum_distinct_companies": int(min_companies),
                            "status": "not_started",
                        })
                        st.success("A validációs ciklus létrejött.")
                        st.rerun()
                    except Exception as exc:
                        st.error(f"A ciklus mentése nem sikerült ({type(exc).__name__}).")

    cycle_by_id = {str(item.get("id")): item for item in cycles if item.get("id")}
    if not cycle_by_id:
        st.info("Rögzíts egy validációs ciklust, mielőtt interjút vagy WTP-jelet adsz hozzá.")
        return
    cycle_ids = list(cycle_by_id)
    cycle_labels = {
        key: f"{opportunity_by_id.get(str(cycle_by_id[key].get('opportunity_id')), {}).get('name') or 'Lehetőség'} · {key[:8]}"
        for key in cycle_ids
    }

    with st.expander("Új problémainterjú rögzítése"):
        if not company_ids:
            st.info("Interjúhoz előbb legyen legalább egy cég a CRM-ben.")
        else:
            with st.form("business_validation_interview_form"):
                cycle_id = st.selectbox("Validációs ciklus", cycle_ids, format_func=lambda value: cycle_labels[value], key="bvi_cycle")
                company_id = st.selectbox("Cég", company_ids, format_func=lambda value: company_labels[value], key="bvi_company")
                occurred = st.date_input("Interjú dátuma", value=date.today())
                role = st.text_input("Résztvevő munkaköre")
                problem = st.text_area("Milyen problémát mondott el?")
                example = st.text_area("Legutóbbi konkrét példa")
                frequency = st.text_input("Előfordulás gyakorisága")
                impact = st.text_area("Üzleti hatás")
                workaround = st.text_area("Jelenlegi kerülőmegoldás")
                contradiction = st.text_area("Ellentmondó bizonyíték (ha volt)")
                consent = st.selectbox("Jegyzetelési hozzájárulás", ["notes_only", "not_required", "explicit_recording"])
                save_interview = st.form_submit_button("Interjú mentése")
            if save_interview:
                payload = {
                    "validation_cycle_id": cycle_id, "company_id": company_id,
                    "occurred_on": occurred.isoformat(), "participant_role": role,
                    "problem_summary": problem, "recent_example": example,
                    "frequency": frequency, "impact_summary": impact,
                    "workaround": workaround, "contradicting_evidence": contradiction,
                    "consent_status": consent, "recording_stored": False,
                }
                try:
                    normalized = validate_customer_interview(payload)
                    _insert(db, "opportunity_customer_interviews", normalized)
                    st.success("Az interjú bizonyítékként rögzítve.")
                    st.rerun()
                except (CustomerValidationError, Exception) as exc:
                    st.error(f"Az interjú nem menthető: {str(exc)[:180]}")

    with st.expander("Új fizetési hajlandósági jel (WTP)"):
        if not company_ids:
            st.info("WTP-jelhez előbb legyen legalább egy cég a CRM-ben.")
        else:
            with st.form("business_validation_wtp_form"):
                cycle_id = st.selectbox("Validációs ciklus", cycle_ids, format_func=lambda value: cycle_labels[value], key="bvw_cycle")
                company_id = st.selectbox("Cég", company_ids, format_func=lambda value: company_labels[value], key="bvw_company")
                tier = st.selectbox("Bizonyítéki szint", ["W0", "W1", "W2", "W3", "W4", "W5"])
                offer = st.text_input("Ajánlat rövid leírása")
                evidence = st.text_area("Mi támasztja alá ezt a szintet?")
                budget = st.selectbox("Költségkeret", ["unknown", "none", "planned", "approved"])
                amount = st.number_input("Összeg (W2–W5)", min_value=0.01, value=99.0)
                currency = st.text_input("Pénznem", value="EUR", max_chars=3)
                period = st.selectbox("Számlázási időszak", ["monthly", "one_time", "quarterly", "annual"])
                reaction = st.selectbox("Árreakció (W2)", ["positive", "negative", "conditional"])
                procurement = st.text_input("Beszerzési következő lépés (W3)")
                written_ref = st.text_input("Írásos szándék / megrendelés hivatkozása (W4–W5)")
                payment_ref = st.text_input("Fizetési bizonylat hivatkozása (W5)")
                save_signal = st.form_submit_button("WTP-jel mentése")
            if save_signal:
                payload = {
                    "validation_cycle_id": cycle_id, "company_id": company_id,
                    "wtp_tier": tier, "offer_description": offer,
                    "evidence_summary": evidence, "budget_status": budget,
                    "amount": amount, "currency": currency, "billing_period": period,
                    "price_reaction": reaction, "procurement_step": procurement,
                    "written_evidence_ref": written_ref, "payment_reference": payment_ref,
                }
                try:
                    normalized = validate_commercial_signal(payload)
                    _insert(db, "opportunity_commercial_signals", normalized)
                    st.success("A WTP-jel rögzítve.")
                    st.rerun()
                except Exception as exc:
                    st.error(f"A WTP-jel nem menthető: {str(exc)[:180]}")

    with st.expander("Pilot-ajánlat rögzítése"):
        if not company_ids:
            st.info("Pilothoz előbb legyen legalább egy cég a CRM-ben.")
        else:
            with st.form("business_validation_pilot_form"):
                cycle_id = st.selectbox("Validációs ciklus", cycle_ids, format_func=lambda value: cycle_labels[value], key="bvp_cycle")
                company_id = st.selectbox("Cég", company_ids, format_func=lambda value: company_labels[value], key="bvp_company")
                scope = st.text_area("Pilot hatóköre")
                exclusions = st.text_area("Kizárások")
                owner_role = st.text_input("Ügyféloldali felelős munkaköre")
                stop_conditions = st.text_area("Leállítási feltételek")
                starts = st.date_input("Kezdés", value=date.today(), key="bvp_start")
                ends = st.date_input("Befejezés", value=date.today(), key="bvp_end")
                commercial_type = st.selectbox("Pilot típusa", ["free", "paid"])
                pilot_amount = st.number_input("Díj (fizetős pilot)", min_value=0.01, value=99.0)
                pilot_currency = st.text_input("Díj pénzneme", value="EUR", max_chars=3)
                kpi_name = st.text_input("KPI neve")
                kpi_baseline = st.text_input("KPI kiinduló értéke")
                kpi_target = st.text_input("KPI célértéke")
                kpi_method = st.text_input("KPI mérési módja")
                internal_ok = st.checkbox("Belső jóváhagyás már megtörtént")
                customer_ok = st.checkbox("Ügyfél írásos jóváhagyása már megérkezett")
                save_pilot = st.form_submit_button("Pilot-ajánlat mentése")
            if save_pilot:
                payload = {
                    "validation_cycle_id": cycle_id, "company_id": company_id,
                    "scope": scope, "exclusions": exclusions, "customer_owner_role": owner_role,
                    "stop_conditions": stop_conditions, "starts_on": starts.isoformat(),
                    "ends_on": ends.isoformat(), "commercial_type": commercial_type,
                    "amount": pilot_amount, "currency": pilot_currency,
                    "kpis": [{"name": kpi_name, "baseline": kpi_baseline, "target": kpi_target, "measurement_method": kpi_method}],
                    "internal_approved": bool(internal_ok), "customer_approved": bool(customer_ok),
                }
                gate = evaluate_pilot_gate(payload)
                if gate["blockers"]:
                    st.error("A pilot nem felel meg a rögzítési kapunak: " + ", ".join(gate["blockers"]))
                else:
                    try:
                        _insert(db, "opportunity_pilot_proposals", {
                            **payload, "status": "approved",
                        })
                        st.success("A mindkét fél által jóváhagyott pilot rögzítve.")
                        st.rerun()
                    except Exception as exc:
                        st.error(f"A pilot nem menthető: {type(exc).__name__}")

    # Re-read after potential inserts so the report is always based on persisted rows.
    try:
        cycles = _rows(db, "opportunity_validation_cycles",
                       "id,opportunity_id,market_pattern_id,target_segment,hypothesis,status,minimum_interviews,minimum_distinct_companies,created_at", 200)
        interviews = _rows(db, "opportunity_customer_interviews",
                           "id,validation_cycle_id,company_id,occurred_on,participant_role,problem_summary,recent_example,frequency,impact_summary,workaround,contradicting_evidence,consent_status,recording_stored,created_at", 500)
        commercial = _rows(db, "opportunity_commercial_signals",
                            "id,validation_cycle_id,company_id,offer_description,wtp_tier,budget_status,evidence_summary,amount,currency,billing_period,price_reaction,written_evidence_ref,payment_reference,procurement_step,created_at", 500)
        pilots = _rows(db, "opportunity_pilot_proposals",
                       "id,validation_cycle_id,company_id,status,scope,exclusions,customer_owner_role,stop_conditions,starts_on,ends_on,commercial_type,amount,currency,kpis,internal_approved,customer_approved,created_at", 200)
    except Exception as exc:
        st.warning(f"A validációs jelentés frissítése nem sikerült ({type(exc).__name__}).")
        return

    cycle_by_id = {str(item["id"]): item for item in cycles if item.get("id")}
    interviews_by_cycle: dict[str, list[dict[str, Any]]] = {}
    commercial_by_cycle: dict[str, list[dict[str, Any]]] = {}
    pilots_by_cycle: dict[str, list[dict[str, Any]]] = {}
    for item in interviews:
        interviews_by_cycle.setdefault(str(item.get("validation_cycle_id")), []).append(item)
    for item in commercial:
        commercial_by_cycle.setdefault(str(item.get("validation_cycle_id")), []).append(item)
    for item in pilots:
        pilots_by_cycle.setdefault(str(item.get("validation_cycle_id")), []).append(item)

    pain_by_id = {str(item.get("id")): item for item in pains if item.get("id")}
    for cycle_id, cycle in cycle_by_id.items():
        opp = opportunity_by_id.get(str(cycle.get("opportunity_id")))
        pattern = pattern_by_id.get(str(cycle.get("market_pattern_id")))
        if not opp or not pattern:
            st.warning(f"A(z) {cycle_id[:8]} ciklus kapcsolata hiányos; a jelentés nem számítható.")
            continue
        linked_pain_ids = [
            str(item.get("company_pain_id")) for item in _rows(
                db, "market_pattern_pains", "market_pattern_id,company_pain_id", 1500
            ) if str(item.get("market_pattern_id")) == str(pattern["id"])
        ]
        linked_pains = [pain_by_id[key] for key in linked_pain_ids if key in pain_by_id]
        try:
            report = build_business_validation_plan(
                opportunity=opp,
                market_pattern=pattern,
                company_pains=linked_pains,
                interviews=interviews_by_cycle.get(cycle_id, []),
                commercial_signals=commercial_by_cycle.get(cycle_id, []),
                pilot_records=pilots_by_cycle.get(cycle_id, []),
                minimum_interviews=int(cycle.get("minimum_interviews") or 5),
                minimum_distinct_companies=int(cycle.get("minimum_distinct_companies") or 3),
            )
        except Exception as exc:
            st.warning(f"A(z) {cycle_id[:8]} ciklus jelentése nem számítható ({type(exc).__name__}).")
            continue
        with st.container(border=True):
            st.markdown(f"**{opp.get('name') or 'Üzleti lehetőség'}** · {cycle.get('target_segment') or 'Célcsoport nincs megadva'}")
            st.caption(str(cycle.get("hypothesis") or ""))
            st.metric("Validáció állapota", report["status"])
            counts = report["counts"]
            st.write(
                f"Interjú: {counts['valid_interviews']} / {cycle.get('minimum_interviews', 5)} · "
                f"interjúzott cégek: {counts['interviewed_companies']} · kapcsolt, forrásolt cégek: {counts['linked_companies']} · "
                f"legerősebb WTP: {counts['strongest_wtp_tier']} · fizetési jelek: {counts['paid_signals']}"
            )
            if report["blockers"]:
                st.warning("Nyitott akadályok: " + ", ".join(report["blockers"]))
            else:
                st.success("A rögzített bizonyítékok teljesítik a validációs kapukat.")
            st.dataframe(pd.DataFrame([
                {"Szakasz": step["title"], "Következő lépés": step["action"], "Indok": step["reason"], "Állapot": step["status"]}
                for step in report["next_steps"]
            ]), width="stretch", hide_index=True)
            st.caption(report["interpretation"])
