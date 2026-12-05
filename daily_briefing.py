"""Read-only daily executive briefing from existing JARVIS records."""
from __future__ import annotations

from datetime import date, datetime
import re
from typing import Any
from zoneinfo import ZoneInfo

from intelligent_lead_scoring import rank_researched_leads
from lead_workflow import build_lead_workflow_recommendations
from crm_outcome_learning import build_crm_outcome_learning_report
from evidence_quality_calibration import build_evidence_quality_report
from opportunity_evidence_audit import build_opportunity_evidence_audits
from market_trend_intelligence import build_market_trend_report
from market_external_intelligence import match_external_signals_to_pains
from human_decision_benchmark import (
    attach_lead_review_predictions_to_outcomes,
    build_human_decision_benchmark,
)
from jarvis_errors import report_error

LOCAL_TZ = ZoneInfo("Europe/Budapest")
_EMAIL_RE = re.compile(r"^[^\s@]+@[^\s@]+\.[^\s@]+$")


def _local_date(value: Any) -> date | None:
    if not value:
        return None
    try:
        parsed = datetime.fromisoformat(str(value).replace("Z", "+00:00"))
        if parsed.tzinfo is None:
            parsed = parsed.replace(tzinfo=LOCAL_TZ)
        return parsed.astimezone(LOCAL_TZ).date()
    except (TypeError, ValueError):
        return None


def build_follow_up_queue(
    leads: list[dict[str, Any]],
    *,
    today: date | None = None,
    days_ahead: int = 7,
) -> list[dict[str, Any]]:
    """Return a read-only follow-up review queue for explicitly eligible leads.

    This never sends messages or changes lead state. Missing/invalid consent,
    opt-out, replies, malformed email addresses and already-used follow-ups fail closed.
    """
    reference_day = today or datetime.now(LOCAL_TZ).date()
    horizon = max(0, min(int(days_ahead), 30))
    latest_due = reference_day.fromordinal(reference_day.toordinal() + horizon)
    queue: list[dict[str, Any]] = []
    for lead in leads:
        due_date = _local_date(lead.get("next_follow_up_at"))
        try:
            consent_at = datetime.fromisoformat(
                str(lead.get("consent_confirmed_at")).replace("Z", "+00:00")
            )
            follow_up_count = int(lead.get("follow_up_count") or 0)
        except (TypeError, ValueError):
            continue
        if not (
            lead.get("status") in {"sent", "follow_up_sent"}
            and lead.get("consent_basis") == "consent"
            and lead.get("approved_to_contact") is True
            and lead.get("opted_out") is False
            and not lead.get("reply_category")
            and not lead.get("last_inbound_message_id")
            and _EMAIL_RE.fullmatch(str(lead.get("email") or ""))
            and consent_at.tzinfo is not None
            and consent_at.utcoffset() is not None
            and consent_at.astimezone(LOCAL_TZ).date() <= reference_day
            and 0 <= follow_up_count < 1
            and due_date is not None
            and due_date <= latest_due
        ):
            continue
        queue.append({
            "lead_id": str(lead.get("id") or ""),
            "company_name": str(lead.get("company_name") or "Ismeretlen cég"),
            "due": due_date.isoformat(),
            "overdue": due_date < reference_day,
        })
    queue.sort(key=lambda item: (item["due"], item["company_name"].casefold()))
    return queue


def build_daily_briefing(db: Any, today: date | None = None) -> str:
    """Build a concise daily report; this function never writes to Supabase."""
    today = today or datetime.now(LOCAL_TZ).date()
    website_column_missing = False
    try:
        leads = db.table("leads").select(
            "id,company_name,website,status,email,consent_basis,consent_confirmed_at,approved_to_contact,opted_out,reply_category,last_inbound_message_id,follow_up_count,next_follow_up_at,created_at,notes,source"
        ).order("created_at", desc=True).limit(1500).execute().data or []
    except Exception as exc:
        error_text = str(exc).casefold()
        missing_website = "website" in error_text and any(
            marker in error_text for marker in ("does not exist", "schema cache", "could not find")
        )
        if not missing_website:
            raise
        # Keep the daily report available on older Supabase schemas while the
        # idempotent website migration is pending. Website-based ranking input
        # is simply unavailable until the migration has been applied.
        website_column_missing = True
        leads = db.table("leads").select(
            "id,company_name,status,email,consent_basis,consent_confirmed_at,approved_to_contact,opted_out,reply_category,last_inbound_message_id,follow_up_count,next_follow_up_at,created_at,notes,source"
        ).order("created_at", desc=True).limit(1500).execute().data or []
    tasks = db.table("tasks").select(
        "id,title,notes,status,priority,due_at,completed_at,created_at,lead_id"
    ).limit(1000).execute().data or []

    outcome_learning_available = True
    outcome_learning_report: dict[str, Any] = {}
    try:
        lifecycle_states = db.table("lead_customer_lifecycle").select(
            "lead_id,stage,updated_at"
        ).limit(1500).execute().data or []
        lifecycle_events = db.table("lead_customer_lifecycle_events").select(
            "id,lead_id,event_type,to_stage,summary,created_at"
        ).order("created_at", desc=True).limit(3000).execute().data or []
        outcome_learning_report = build_crm_outcome_learning_report(
            leads, tasks, lifecycle_states, lifecycle_events, min_cohort_size=3
        )
    except Exception as exc:
        # Keep the briefing useful on older/partially migrated schemas, but do
        # not silently present missing CRM history as zero outcomes.
        outcome_learning_available = False
        report_error(exc, module="daily_briefing", operation="crm_outcome_learning")

    human_benchmark_available = True
    human_benchmark_report: dict[str, Any] = {}
    try:
        review_events = []
        review_sources = (
            ("lead_review_events", "lead_review", "created_at"),
            ("market_pattern_review_events", "market_pattern_review", "reviewed_at"),
            ("saas_opportunity_review_events", "opportunity_review", "reviewed_at"),
        )
        available_review_sources = []
        for table_name, source_name, timestamp_field in review_sources:
            try:
                rows = db.table(table_name).select("*").order(timestamp_field, desc=True).limit(3000).execute().data or []
                available_review_sources.append(source_name)
                for event in rows:
                    review_events.append({
                        **event,
                        "source": source_name,
                        "entity_id": event.get("id"),
                        "reviewed_at": event.get(timestamp_field),
                    })
            except Exception as exc:
                report_error(exc, module="daily_briefing", operation=f"human_decision_benchmark:{table_name}")
        if not available_review_sources:
            raise RuntimeError("no_human_review_event_sources_available")
        outcome_rows = outcome_learning_report.get("leads", []) if outcome_learning_available else []
        outcome_rows = attach_lead_review_predictions_to_outcomes(outcome_rows, review_events)
        human_benchmark_report = build_human_decision_benchmark(
            review_events,
            outcome_rows,
            min_sample_size=10,
        )
        human_benchmark_report["available_review_sources"] = available_review_sources
    except Exception as exc:
        human_benchmark_available = False
        report_error(exc, module="daily_briefing", operation="human_decision_benchmark")

    evidence_quality_available = True
    evidence_quality_report: dict[str, Any] = {}
    try:
        evidence_rows = db.table("intelligence_evidence").select(
            "evidence_id,source_url,source_kind,entity_type,entity_id,lead_id,snapshot_id,excerpt,evidence_type,observed_at,captured_at"
        ).order("created_at", desc=True).limit(5000).execute().data or []
        evidence_quality_report = build_evidence_quality_report(
            evidence_rows, outcome_learning_report if outcome_learning_available else None,
            min_decision_samples=3,
        )
    except Exception as exc:
        evidence_quality_available = False
        report_error(exc, module="daily_briefing", operation="evidence_quality_calibration")

    opportunity_audit_available = True
    opportunity_audits: list[dict[str, Any]] = []
    try:
        opportunities = db.table("saas_opportunities").select(
            "id,market_pattern_id,name,summary,status,scoring_status,score_evidence,weighted_score"
        ).order("created_at", desc=True).limit(250).execute().data or []
        if opportunities:
            patterns = db.table("market_problem_patterns").select(
                "id,title,description,status,confidence"
            ).limit(500).execute().data or []
            pattern_links = db.table("market_pattern_pains").select(
                "market_pattern_id,company_pain_id"
            ).limit(2000).execute().data or []
            pains = db.table("business_pain_hypotheses").select(
                "id,lead_id,snapshot_id,statement,status,confidence,evidence"
            ).limit(2000).execute().data or []
            assessments = db.table("opportunity_assessments").select(
                "id,opportunity_id,market_pattern_id,approval_status,score_evidence,approved_at,created_at"
            ).order("approved_at", desc=True).limit(1000).execute().data or []
            snapshots = db.table("company_research_snapshots").select(
                "snapshot_id,lead_id,created_at"
            ).limit(2000).execute().data or []
            opportunity_audits = build_opportunity_evidence_audits(
                opportunities, patterns, pattern_links, pains, assessments,
                companies=leads, snapshots=snapshots,
            )
    except Exception as exc:
        opportunity_audit_available = False
        report_error(exc, module="daily_briefing", operation="opportunity_evidence_audit")

    market_trend_available = True
    market_trend_report: dict[str, Any] = {}
    pain_rows: list[dict[str, Any]] = []
    try:
        pain_rows = db.table("business_pain_hypotheses").select(
            "id,lead_id,category,status,evidence,created_at"
        ).order("created_at", desc=True).limit(3000).execute().data or []
        market_trend_report = build_market_trend_report(
            pain_rows, now=datetime.now(LOCAL_TZ), window_days=30,
            min_signals=3, min_companies=2,
        )
    except Exception as exc:
        market_trend_available = False
        report_error(exc, module="daily_briefing", operation="market_trend_intelligence")

    external_market_available = True
    external_market_signals: list[dict[str, Any]] = []
    external_market_matches: list[dict[str, Any]] = []
    company_contexts: list[dict[str, Any]] = []
    try:
        external_market_signals = db.table("market_intelligence_signals").select(
            "id,source_name,source_kind,title,summary,source_url,topic_tags,published_at,captured_at,status"
        ).neq("status", "ignored").order("captured_at", desc=True).limit(50).execute().data or []
        try:
            snapshot_rows = db.table("company_research_snapshots").select(
                "lead_id,dossier,researched_at"
            ).order("researched_at", desc=True).limit(1000).execute().data or []
            company_names = {
                str(row.get("id")): str(row.get("company_name") or row.get("id"))
                for row in leads if row.get("id")
            }
            seen_company_ids: set[str] = set()
            for snapshot in snapshot_rows:
                company_id = str(snapshot.get("lead_id") or "")
                dossier = snapshot.get("dossier") if isinstance(snapshot.get("dossier"), dict) else {}
                if not company_id or company_id in seen_company_ids or not dossier:
                    continue
                seen_company_ids.add(company_id)
                company_contexts.append({
                    "company_id": company_id,
                    "company_name": company_names.get(company_id, company_id),
                    "dossier": dossier,
                })
        except Exception as exc:
            report_error(exc, module="daily_briefing", operation="external_market_company_context")
        external_market_matches = match_external_signals_to_pains(
            external_market_signals, pain_rows,
            company_contexts=company_contexts, min_shared_terms=2,
        )
    except Exception as exc:
        external_market_available = False
        report_error(exc, module="daily_briefing", operation="external_market_intelligence")

    research_leads = []
    for row in leads:
        source = str(row.get("source") or "")
        note = str(row.get("notes") or "")
        if source.startswith("gemini_google_search_grounding:") and note.startswith("Leadkutatás;"):
            research_leads.append({
                "id": row.get("id"),
                "company_name": row.get("company_name"),
                "website": row.get("website"),
                "status": row.get("status"),
                "research_intelligence": note,
            })
    ranked = rank_researched_leads(research_leads, limit=10)
    workflow_recommendations = build_lead_workflow_recommendations(
        research_leads, tasks, limit=5
    )

    overdue, due_today, open_tasks = [], [], []
    for task in tasks:
        if str(task.get("status") or "open").casefold() != "open":
            continue
        open_tasks.append(task)
        due_date = _local_date(task.get("due_at"))
        due = due_date.isoformat() if due_date else ""
        item = {"title": str(task.get("title") or "Névtelen feladat"),
                "priority": task.get("priority") or "normal", "due": due}
        if due_date and due_date < today:
            overdue.append(item)
        elif due_date == today:
            due_today.append(item)

    follow_up_queue = build_follow_up_queue(leads, today=today, days_ahead=0)
    overdue_followups = [
        {"company_name": item["company_name"], "due": item["due"]}
        for item in follow_up_queue if item["overdue"]
    ]


    priority_tasks = [x for x in open_tasks if str(x.get("priority") or "normal").casefold() in {"urgent", "high"}]
    priority_tasks.sort(key=lambda x: (0 if str(x.get("priority")).casefold() == "urgent" else 1,
                                       str(x.get("due_at") or "9999")))
    overdue.sort(key=lambda x: (0 if str(x.get("priority")).casefold() == "urgent" else 1, x["due"]))
    due_today.sort(key=lambda x: (0 if str(x.get("priority")).casefold() == "urgent" else 1, x["title"]))
    fresh_today = [
        str(lead.get("company_name") or "Ismeretlen cég") for lead in leads
        if _local_date(lead.get("created_at")) == today
    ]

    lines = [
        f"# JARVIS – napi vezetői jelentés ({today.isoformat()})", "",
        "## Vezetői összkép",
        f"- Vizsgált cégek (legfeljebb 1500): {len(leads)}",
        f"- Strukturált, saját leadkutatásból származó cégek: {len(research_leads)}",
        f"- Nyitott feladatok a vizsgált körben (legfeljebb 1000): {len(open_tasks)}",
        f"- Lejárt feladatok: {len(overdue)}",
        f"- Ma esedékes feladatok: {len(due_today)}",
        f"- Ma rögzített cégek: {len(fresh_today)}",
        f"- Lejárt, jóváhagyott utánkövetések: {len(overdue_followups)}", "",
        "## Elsőként kezelendő kutatási lehetőségek",
    ]
    if website_column_missing:
        lines += ["", "## Adatbázis-séma figyelmeztetés",
                  "- A `leads.website` oszlop hiányzik; a jelentés a többi mezőből elkészült, de a weboldal-alapú kutatási adatok korlátozottak. Futtasd a `supabase/migrations/20261117_add_leads_website.sql` migrációt."]

    if ranked:
        for item in ranked[:5]:
            lines.append(
                f"- **{item['company_name']}** – prioritás {item['priority_score']}/100 "
                f"(üzleti illeszkedés {item['business_fit_score']}/100; "
                f"bizonyosság: {item['research_confidence']}; bizonyítékok: {item['evidence_count']}). "
                f"{item['reason']}"
            )
    else:
        lines.append("- Még nincs elegendő strukturált kutatási adat a rangsoroláshoz.")

    lines += ["", "## Következő belső feladatjavaslatok"]
    if workflow_recommendations:
        for item in workflow_recommendations:
            lines.append(
                f"- **{item['task_title']}** – prioritás: {item['task_priority']}; "
                f"kutatási prioritás: {item['priority_score']}/100; "
                f"üzleti illeszkedés: {item['business_fit_score']}/100; "
                f"bizonyosság: {item['research_confidence']}; "
                f"bizonyítékok: {item['evidence_count']}. {item['rationale']} "
                f"Ez belső ellenőrzési javaslat, nem kapcsolatfelvételi engedély. "
                f"Előkészítés: Hozz létre javasolt feladat: {item['lead_id']}"
            )
    else:
        lines.append("- Nincs olyan strukturált kutatási lead, amelyhez még ne tartozna feladat.")

    lines += ["", "## CRM outcome visszacsatolás"]
    if not outcome_learning_available:
        lines.append("- A CRM outcome-adatok most nem olvashatók; a hiányzó adatot nem tekintjük nulla eredménynek.")
    elif not outcome_learning_report.get("total_leads"):
        lines.append("- Nincs vizsgálható lead az outcome-elemzéshez.")
    else:
        counts = outcome_learning_report["counts"]
        lines += [
            f"- Értékes üzleti előrelépés: {counts['positive']}",
            f"- Negatív üzleti eredmény / elvesztett lead: {counts['negative']}",
            f"- Válasz / érdeklődés (még nem konverzió): {counts['engagement']}",
            f"- Válasz nélkül: {counts['no_response']} (nem minősítjük automatikusan negatívnak)",
            f"- Ellentmondó CRM/task jelzés: {counts['conflict']} (kizárva a tanulásból)",
            f"- Még nem besorolható: {counts['unknown']}",
        ]
        eligible_segments = [
            item for item in outcome_learning_report["segments"]
            if item["eligible_for_learning"]
        ]
        if eligible_segments:
            for item in sorted(
                eligible_segments,
                key=lambda row: (row["positive_rate"] if row["positive_rate"] is not None else -1,
                                 row["decision_sample_count"]),
                reverse=True,
            )[:5]:
                lines.append(
                    f"- Tanulási minta – {item['dimension']}={item['value']}: "
                    f"{item['decision_sample_count']} döntési eset, "
                    f"pozitív arány {item['positive_rate']:.0%} "
                    f"({item['positive_count']} pozitív / {item['negative_count']} negatív)."
                )
        else:
            lines.append("- Még nincs legalább 3 pozitív/negatív döntési esetet tartalmazó összehasonlítható csoport; a rendszer nem tanul kis mintából.")
        lines.append("- Az elemzés read-only; nem írja át a leadpontszámokat és nem indít kapcsolatfelvételt.")

    lines += ["", "## Human Decision Benchmark – emberi döntések és későbbi eredmények"]
    if not human_benchmark_available:
        lines.append("- A benchmark review-adatok most nem olvashatók; a hiányzó adatot nem tekintjük nulla döntésnek.")
    else:
        hb = human_benchmark_report
        decision_metrics = hb["human_decision"]
        outcome_metrics = hb["later_business_outcome"]
        lines += [
            f"- Elérhető review adatforrások: {', '.join(hb.get('available_review_sources', []))}.",
            f"- Rögzített emberi review esemény: {hb['review_event_count']}; "
            f"előzetes, időbélyegzett score-pillanatképpel értékelhető: {hb['scorable_review_count']}.",
            f"- Későbbi CRM kimeneti jelöltek: {hb['outcome_candidate_count']}; "
            f"korábbi lead-score pillanatképpel értékelhető: {hb['scorable_outcome_count']}.",
        ]
        for source, metrics in hb["human_decision_by_source"].items():
            lines.append(
                f"- Emberi döntés – {source}: n={metrics['sample_count']}; "
                f"ROC AUC={metrics['roc_auc']}; average precision={metrics['average_precision']}; "
                f"pozitív átlagpont={metrics['mean_positive_score']}; "
                f"negatív átlagpont={metrics['mean_negative_score']}."
            )
            if metrics["probability_sample_count"]:
                lines.append(
                    f"  Kalibrált valószínűség alminta: n={metrics['probability_sample_count']}; "
                    f"Brier={metrics['brier_score']}; ECE={metrics['expected_calibration_error']}."
                )
            if not metrics["ranking_eligible_for_interpretation"]:
                lines.append("  A minimum 10 minta és mindkét osztály feltétele még nem teljesül.")
        if not hb["human_decision_by_source"]:
            lines.append("- Még nincs emberi döntéshez kapcsolható, időbélyegzett score-pillanatkép.")
        if outcome_metrics["sample_count"]:
            lines.append(
                f"- Későbbi üzleti eredmény (lead research score): n={outcome_metrics['sample_count']}; "
                f"ROC AUC={outcome_metrics['roc_auc']}; average precision={outcome_metrics['average_precision']}; "
                f"pozitív átlagpont={outcome_metrics['mean_positive_score']}; "
                f"negatív átlagpont={outcome_metrics['mean_negative_score']}."
            )
            if not outcome_metrics["ranking_eligible_for_interpretation"]:
                lines.append("- A CRM outcome minta még nem éri el a minimum 10 esetet és a két osztályt.")
        else:
            lines.append("- A CRM outcome-okhoz még nincs az eredmény előtt rögzített lead-score pillanatkép.")
        lines.append(
            f"- Kizárások: hiányzó score-pillanatkép={hb['excluded']['missing_prediction_snapshot']}; "
            f"érvénytelen score={hb['excluded']['invalid_prediction_score']}; "
            f"nem döntés előtti időbélyeg={hb['excluded']['prediction_not_predecision']}; "
            f"ellentmondó outcome={hb['excluded']['conflicting_outcome']}; "
            f"válasz nélkül={hb['excluded']['no_response']}."
        )
        lines.append("- Csak offline, read-only értékelés; nem tanít modellt, nem módosít pontszámot és nem automatizál emberi döntést.")

    lines += ["", "## Evidence Quality & Confidence Calibration"]
    if not evidence_quality_available:
        lines.append("- A bizonyítékminőségi adatok most nem olvashatók; a hiányzó adatot nem tekintjük nulla bizonyítéknak.")
    else:
        eq = evidence_quality_report
        if not eq.get("evidence_count"):
            lines.append("- Még nincs indexelt, strukturált forrásbizonyíték a minőség és frissesség értékeléséhez.")
        else:
            avg = eq.get("average_metadata_quality_score")
            lines += [
                f"- Vizsgált forrásbizonyítékok: {eq['evidence_count']}; forrástartományok: {eq['domain_count']}.",
                f"- Átlagos metaadat-minőség: {avg}/100 (frissesség, eredet/proveniencia és kivonat teljessége; nem igazságérték).",
                f"- Dátum nélküli vagy nem értékelhető korú bizonyíték: {eq['undated_count']}.",
            ]
            eligible_sources = [item for item in eq["source_outcomes"] if item["eligible_for_outcome_analysis"]]
            if eligible_sources:
                for item in sorted(eligible_sources, key=lambda row: row["positive_rate"] or 0, reverse=True)[:5]:
                    lines.append(
                        f"- Megfigyelt CRM-kimenet – {item['domain']}: {item['decision_sample_count']} döntés, "
                        f"{item['positive_rate']:.0%} pozitív; ez kapcsolt lead-eredmény, nem forrásigazság."
                    )
            else:
                lines.append("- Nincs olyan forrástartomány, amelyhez legalább 3 pozitív/negatív CRM-döntés kapcsolható.")
        eligible_buckets = [item for item in eq.get("confidence_calibration", []) if item["eligible_for_calibration"]]
        if eligible_buckets:
            for item in eligible_buckets:
                lines.append(
                    f"- Confidence={item['confidence_bucket']}: {item['decision_sample_count']} döntés, "
                    f"megfigyelt pozitív arány {item['observed_positive_rate']:.0%}."
                )
        else:
            lines.append("- A high/medium/low bizonyossági kategóriák kalibrálásához még nincs elegendő pozitív/negatív CRM-minta.")
        lines.append("- Csak read-only elemzés; nem módosít forrásreputációt, confidence-ot vagy leadpontszámot.")

    lines += ["", "## Opportunity Evidence Audit – teljes bizonyítéklánc"]
    if not opportunity_audit_available:
        lines.append("- Az opportunity audit táblái vagy adatai most nem olvashatók; a lánc állapotát nem tekintjük üresnek.")
    elif not opportunity_audits:
        lines.append("- Nincs jelenleg rögzített SaaS üzleti lehetőség.")
    else:
        for audit in opportunity_audits:
            lines.append(
                f"- **{audit['opportunity_name']}** – állapot: {audit['opportunity_status']}; "
                f"vállalatok: {audit['company_count']}; bizonyítékok: {audit['evidence_count']} "
                f"(támogató {audit['supporting_count']}, ellen {audit['contradicting_count']}, "
                f"kontekstus {audit['context_count']})."
            )
            for stage in audit["chain"]:
                label = stage.get("label") or stage.get("id") or "Ismeretlen"
                status = stage.get("status") or "nincs státusz"
                lines.append(f"  - Láncszem [{stage['stage']}]: {label} – {status}.")
            for item in audit["evidence"]:
                lines.append(
                    f"  - Bizonyíték [{item['evidence_type']}]: {item['source_url'] or 'forrás URL hiányzik'}; "
                    f"dátum: {item['observed_at']}; {item['excerpt'][:240]}"
                )
            for item in audit["contradictions"]:
                lines.append(
                    f"  - **ELLENTMONDÁS / ellenbizonyíték:** {item.get('detail') or item.get('excerpt') or item.get('type')}; "
                    f"forrás: {item.get('source_url') or 'nincs megadva'}."
                )
            for item in audit["missing_information"]:
                lines.append(f"  - **HIÁNYZÓ INFORMÁCIÓ:** {item}")
            lines.append(
                "  - Pontozási lefedettség: " + ", ".join(
                    f"{key}={value}" for key, value in audit["score_dimension_coverage"].items()
                ) + "."
            )
        lines.append("- Az audit csak explicit módon rögzített bizonyítékot és ellentmondást mutat; nem állítja, hogy a fel nem jegyzett ellentmondás nem létezik. Csak olvas, nem módosít opportunity-t vagy pontszámot.")

    lines += ["", "## Piaci trendfigyelés – forrásolt cégprobléma-jelzések"]
    if not market_trend_available:
        lines.append("- A piaci trendadatok most nem olvashatók; ez nem jelent nulla piaci jelzést.")
    elif not market_trend_report.get("trends"):
        lines.append("- Még nincs elegendő időbélyegzett, forrásolt cégprobléma a trendfigyeléshez.")
    else:
        trend_labels = {
            "rising": "erősödő jelzés",
            "new_signal": "új jelzés",
            "stable": "stabil",
            "declining": "gyengülő jelzés",
            "insufficient_data": "kevés adat",
        }
        interpreted = [
            item for item in market_trend_report["trends"]
            if item["eligible_for_interpretation"]
        ]
        for item in interpreted[:8]:
            lines.append(
                f"- {item['category']}: {trend_labels[item['direction']]}; "
                f"új jelzés {item['current_signal_count']} / előző időablak "
                f"{item['previous_signal_count']} cégprobléma, "
                f"jelenleg {item['current_company_count']} különböző cégtől."
            )
        if not interpreted:
            lines.append("- A vizsgált kategóriákban még nincs legalább 3 jelzés és 2 különböző cég az értelmezéshez.")
        lines.append(
            "- A trend a JARVIS-ba újonnan bekerült, forrásolt cégprobléma-jelzéseket méri; "
            "nem reprezentatív teljes piaci statisztika, és nem validál automatikusan üzleti lehetőséget."
        )

    lines += ["", "## Külső piaci, technológiai és szabályozási figyelés"]
    if not external_market_available:
        lines.append("- A külső piaci jelzések most nem olvashatók; ez nem jelent nulla új fejleményt.")
    elif not external_market_signals:
        lines.append("- Még nincs begyűjtött külső piaci jelzés. Az RSS-figyelés adatbázis-kapcsolója és ütemezése külön engedélyezendő.")
    else:
        lines.append(f"- Az utolsó 50 releváns jelzésből {len(external_market_matches)} kapcsolódik kulcsszó alapján meglévő cégdossziéhoz vagy cégprobléma-hipotézishez.")
        for signal in external_market_signals[:8]:
            lines.append(
                f"- [{signal.get('source_kind') or 'külső jelzés'}] "
                f"{str(signal.get('title') or 'Névtelen jelzés')[:180]} "
                f"({signal.get('source_name') or 'forrás ismeretlen'}; "
                f"közzétéve: {signal.get('published_at') or 'ismeretlen'}). "
                f"Forrás: {signal.get('source_url') or 'nincs URL'}"
            )
        if external_market_matches:
            lines.append(
                "- A kapcsolatok kulcsszó-egyezésen alapuló kutatási támpontok; "
                "nem bizonyítanak ok-okozati kapcsolatot vagy fizetési hajlandóságot."
            )
    lines.append(
        "- A figyelés nyilvános RSS-híreket és kutatási feedeket használ; "
        "nem végez célzott versenytárskutatást, automatikus megkeresést vagy opportunity-átpontozást."
    )

    lines += ["", "## Kiemelt nyitott feladatok"]
    lines += [f"- {x.get('title') or 'Névtelen feladat'} (prioritás: {x.get('priority')})" for x in priority_tasks[:10]]
    if not priority_tasks:
        lines.append("- Nincs sürgős vagy magas prioritású nyitott feladat.")

    lines += ["", "## Lejárt feladatok"]
    lines += [f"- **{x['title']}** – határidő: {x['due']} (prioritás: {x['priority']})" for x in overdue[:10]]
    if not overdue:
        lines.append("- Nincs rögzített lejárt, nyitott feladat.")

    lines += ["", "## Lejárt, jóváhagyott utánkövetések"]
    lines += [f"- **{x['company_name']}** – esedékes: {x['due']}" for x in overdue_followups[:10]]
    if not overdue_followups:
        lines.append("- Nincs lejárt, engedélyezett utánkövetés.")

    lines += ["", "## Mai teendők"]
    lines += [f"- {x['title']} (prioritás: {x['priority']})" for x in due_today[:10]]
    if not due_today:
        lines.append("- Nincs mára határidőzött nyitott feladat.")

    lines += ["", "## Új cégek ma"]
    lines += [f"- {name}" for name in fresh_today[:15]]
    if not fresh_today:
        lines.append("- Ma még nem került új cég a nyilvántartásba.")

    lines += ["", "## Javasolt napi akcióterv"]
    action_items = []
    for task in overdue[:3]:
        action_items.append(
            f"{len(action_items) + 1}. Rendezd a lejárt feladatot vagy ütemezd újra: "
            f"**{task['title']}** (határidő: {task['due']}, prioritás: {task['priority']})."
        )
    for followup in overdue_followups[:2]:
        action_items.append(
            f"{len(action_items) + 1}. Vizsgáld felül a jóváhagyott utánkövetést: "
            f"**{followup['company_name']}** (esedékes: {followup['due']}); küldés előtt ellenőrizd az aktuális engedélyt."
        )
    for task in due_today[:2]:
        action_items.append(
            f"{len(action_items) + 1}. Végezd el vagy delegáld a mai feladatot: "
            f"**{task['title']}** (prioritás: {task['priority']})."
        )
    scheduled_titles = {x["title"] for x in overdue} | {x["title"] for x in due_today}
    for task in priority_tasks:
        title = str(task.get("title") or "Névtelen feladat")
        if title in scheduled_titles:
            continue
        action_items.append(
            f"{len(action_items) + 1}. Haladj a magas prioritású feladattal: "
            f"**{title}** (prioritás: {task.get('priority')}; határidő nélkül vagy későbbi határidővel)."
        )
        if len(action_items) >= 4:
            break
    if ranked:
        lead = ranked[0]
        action_items.append(
            f"{len(action_items) + 1}. Ellenőrizd a legmagasabb kutatási prioritású céget: "
            f"**{lead['company_name']}** ({lead['priority_score']}/100); nézd át a forrásokat, "
            "mielőtt bármilyen kapcsolatfelvételi döntés születik."
        )
    if not action_items:
        action_items.append("Nincs sürgős, határidős feladat vagy rangsorolt kutatási lehetőség; frissítsd a következő üzleti célt.")
    lines += action_items[:5]
    lines += [
        "", "## Vezetői fókusz",
        f"- A mai terv {min(len(action_items), 5)} konkrét, rangsorolt lépést tartalmaz.",
        f"- Kiemelt feladatok: {len(priority_tasks)}; lejárt, jóváhagyott utánkövetések: {len(overdue_followups)}.",
        "- A magas prioritású, határidő nélküli feladatok is bekerülnek a napi akciótervbe.",
        "", "## Következő javasolt lépések",
        "- Ellenőrizd a magas kutatási prioritású cégek nyilvános bizonyítékait.",
        "- Először a lejárt és sürgős feladatokat rendezd.",
        "- Kapcsolatfelvétel előtt külön ellenőrizd a jogalapot és az explicit engedélyt.", "",
        "> A jelentés legfeljebb 1500 leadet és 1000 feladatot vizsgál; a darabszámok erre a mintára vonatkoznak. "
        "> A prioritási érték kutatási becslés, nem vásárlási szándék, fizetőképesség vagy konverziós valószínűség. "
        "A jelentés csak meglévő adatokat olvas; a napi monitor kizárólag a külön technikai pillanatképet frissíti. "
        "Leadet vagy feladatot nem módosít, és nem küld e-mailt.",
    ]
    return "\n".join(lines) + "\n"


def main() -> None:
    from jarvis_common import get_service_supabase
    from pathlib import Path
    from automation_control import is_automation_enabled

    db = get_service_supabase()
    if not is_automation_enabled(db, "daily_briefing"):
        print("Napi briefing kihagyva: az adatbázis-kapcsoló ki van kapcsolva.")
        return
    try:
        report = build_daily_briefing(db)
    except Exception as exc:
        report_error(exc, module="daily_briefing", operation="build_report", severity="critical", db=db)
        raise
    Path("daily_briefing.md").write_text(report, encoding="utf-8")
    print(report)


if __name__ == "__main__":
    main()
