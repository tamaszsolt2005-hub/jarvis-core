from datetime import date

from daily_briefing import build_daily_briefing


class Result:
    def __init__(self, data):
        self.data = data


class Query:
    def __init__(self, db, table):
        self.db, self.table = db, table

    def select(self, _columns):
        return self

    def order(self, *_args, **_kwargs):
        return self

    def limit(self, _limit):
        return self

    def neq(self, key, value):
        self.exclude = (key, value)
        return self

    def execute(self):
        rows = self.db.rows.get(self.table, [])
        if hasattr(self, "exclude"):
            key, value = self.exclude
            rows = [row for row in rows if row.get(key) != value]
        return Result(rows)


class FakeDB:
    def __init__(self):
        self.rows = {
            "leads": [{
                "id": "123e4567-e89b-42d3-a456-426614174000",
                "company_name": "Példa Kft.", "website": "https://example.com",
                "status": "research", "source": "gemini_google_search_grounding:example.com",
                "created_at": "2026-11-15T06:00:00Z",
                "notes": "Leadkutatás; tényleges ország: Hungary; iparág: Manufacturing. "
                         "AI üzleti illeszkedési becslés: 80/100; bizonyosság: high; "
                         "alátámasztó jelek: nyilvános termékoldal; esettanulmány; "
                         "javasolt kutatási lépés: ellenőrzés",
            }],
            "tasks": [{"title": "Ajánlat ellenőrzése", "status": "open", "priority": "high",
                       "due_at": "2026-11-14T10:00:00Z"}],
        }

    def table(self, name):
        return Query(self, name)


def test_daily_briefing_contains_priority_and_overdue_task():
    report = build_daily_briefing(FakeDB(), today=date(2026, 11, 15))
    assert "Példa Kft." in report
    assert "Ajánlat ellenőrzése" in report
    assert "Lejárt feladatok: 1" in report
    assert "Kiemelt nyitott feladatok" in report
    assert "nem vásárlási szándék" in report


def test_daily_briefing_builds_action_plan_from_overdue_task_and_top_lead():
    report = build_daily_briefing(FakeDB(), today=date(2026, 11, 15))
    assert "Javasolt napi akcióterv" in report
    assert "Rendezd a lejárt feladatot" in report
    assert "Ellenőrizd a legmagasabb kutatási prioritású céget" in report

def test_daily_briefing_adds_evidence_based_lead_task_proposal_without_writing():
    db = FakeDB()
    report = build_daily_briefing(db, today=date(2026, 11, 15))
    assert "Következő belső feladatjavaslatok" in report
    assert "Üzleti igény és szolgáltatási illeszkedés ellenőrzése – Példa Kft." in report
    assert "123e4567-e89b-42d3-a456-426614174000" in report
    assert "kapcsolatfelvételi engedély" in report
    assert "Hozz létre javasolt feladat: 123e4567-e89b-42d3-a456-426614174000" in report
    assert db.rows["leads"][0]["status"] == "research"
    assert db.rows["tasks"][0]["title"] == "Ajánlat ellenőrzése"


def test_daily_briefing_does_not_repeat_task_proposal_for_linked_lead():
    db = FakeDB()
    db.rows["tasks"].append({
        "id": "task-linked", "lead_id": "123e4567-e89b-42d3-a456-426614174000",
        "title": "Kutatás ellenőrzése", "status": "open", "priority": "normal",
    })
    report = build_daily_briefing(db, today=date(2026, 11, 15))
    assert "Nincs olyan strukturált kutatási lead, amelyhez még ne tartozna feladat." in report
    assert "Üzleti igény és szolgáltatási illeszkedés ellenőrzése – Példa Kft." not in report


def test_daily_briefing_prioritizes_urgent_overdue_tasks():
    db = FakeDB()
    db.rows["tasks"].append({"title": "Sürgős szerződés", "status": "open", "priority": "urgent",
                             "due_at": "2026-11-13T10:00:00Z"})
    report = build_daily_briefing(db, today=date(2026, 11, 15))
    action_section = report.split("## Javasolt napi akcióterv", 1)[1]
    assert action_section.index("Sürgős szerződés") < action_section.index("Ajánlat ellenőrzése")


def test_daily_briefing_only_flags_overdue_followups_with_explicit_approval():
    db = FakeDB()
    db.rows["leads"].extend([
        {"company_name": "Engedélyezett Kft.", "status": "sent", "email": "ok@example.test",
         "consent_basis": "consent", "consent_confirmed_at": "2026-11-13T09:00:00Z",
         "approved_to_contact": True, "opted_out": False, "reply_category": None,
         "last_inbound_message_id": None, "follow_up_count": 0,
         "next_follow_up_at": "2026-11-14T09:00:00Z"},
        {"company_name": "Nem engedélyezett Kft.", "status": "sent", "email": "no@example.test",
         "consent_basis": "consent", "consent_confirmed_at": "2026-11-13T09:00:00Z",
         "approved_to_contact": False, "opted_out": False, "reply_category": None,
         "last_inbound_message_id": None, "follow_up_count": 0,
         "next_follow_up_at": "2026-11-13T09:00:00Z"},
        {"company_name": "Leiratkozott Kft.", "status": "sent", "email": "out@example.test",
         "consent_basis": "consent", "consent_confirmed_at": "2026-11-13T09:00:00Z",
         "approved_to_contact": True, "opted_out": True, "reply_category": None,
         "last_inbound_message_id": None, "follow_up_count": 0,
         "next_follow_up_at": "2026-11-12T09:00:00Z"},
        {"company_name": "Válaszolt Kft.", "status": "sent", "email": "reply@example.test",
         "consent_basis": "consent", "consent_confirmed_at": "2026-11-13T09:00:00Z",
         "approved_to_contact": True, "opted_out": False, "reply_category": "reply",
         "last_inbound_message_id": "<reply>", "follow_up_count": 0,
         "next_follow_up_at": "2026-11-12T09:00:00Z"},
        {"company_name": "Hozzájárulás nélküli Kft.", "status": "sent", "email": "none@example.test",
         "consent_basis": None, "consent_confirmed_at": None,
         "approved_to_contact": True, "opted_out": False, "reply_category": None,
         "last_inbound_message_id": None, "follow_up_count": 0,
         "next_follow_up_at": "2026-11-12T09:00:00Z"},
        {"company_name": "Jövőbeli hozzájárulású Kft.", "status": "sent", "email": "future@example.test",
         "consent_basis": "consent", "consent_confirmed_at": "2026-11-24T09:00:00Z",
         "approved_to_contact": True, "opted_out": False, "reply_category": None,
         "last_inbound_message_id": None, "follow_up_count": 0,
         "next_follow_up_at": "2026-11-12T09:00:00Z"},
        {"company_name": "Már utánkövetett Kft.", "status": "sent", "email": "done@example.test",
         "consent_basis": "consent", "consent_confirmed_at": "2026-11-13T09:00:00Z",
         "approved_to_contact": True, "opted_out": False, "reply_category": None,
         "last_inbound_message_id": None, "follow_up_count": 1,
         "next_follow_up_at": "2026-11-12T09:00:00Z"},
        {"company_name": "Új lead", "status": "new", "email": "new@example.test",
         "consent_basis": "consent", "consent_confirmed_at": "2026-11-13T09:00:00Z",
         "approved_to_contact": True, "opted_out": False, "reply_category": None,
         "last_inbound_message_id": None, "follow_up_count": 0,
         "next_follow_up_at": "2026-11-12T09:00:00Z"},
        {"company_name": "Hibás e-mail", "status": "sent", "email": "bad-address",
         "consent_basis": "consent", "consent_confirmed_at": "2026-11-13T09:00:00Z",
         "approved_to_contact": True, "opted_out": False, "reply_category": None,
         "last_inbound_message_id": None, "follow_up_count": 0,
         "next_follow_up_at": "2026-11-12T09:00:00Z"},
    ])
    report = build_daily_briefing(db, today=date(2026, 11, 15))
    assert "Lejárt, jóváhagyott utánkövetések: 1" in report
    assert "Engedélyezett Kft." in report
    assert "Nem engedélyezett Kft." not in report
    assert "Leiratkozott Kft." not in report
    assert "Válaszolt Kft." not in report
    assert "Hozzájárulás nélküli Kft." not in report
    assert "Jövőbeli hozzájárulású Kft." not in report
    assert "Már utánkövetett Kft." not in report
    assert "Új lead" not in report
    assert "Hibás e-mail" not in report


def test_deadlines_are_compared_using_budapest_local_date():
    db = FakeDB()
    db.rows["tasks"].append({"title": "Éjféli határidő", "status": "open", "priority": "normal",
                             "due_at": "2026-11-14T23:00:00Z"})
    report = build_daily_briefing(db, today=date(2026, 11, 15))
    assert "Lejárt feladatok: 1" in report
    assert "Ma esedékes feladatok: 1" in report
    assert "Éjféli határidő" in report



def test_daily_briefing_includes_high_priority_task_without_deadline_in_action_plan():
    db = FakeDB()
    db.rows["tasks"].append({
        "title": "Piaci ajánlat kidolgozása",
        "status": "open",
        "priority": "high",
        "due_at": None,
    })
    report = build_daily_briefing(db, today=date(2026, 11, 15))
    assert "Haladj a magas prioritású feladattal" in report
    assert "Piaci ajánlat kidolgozása" in report
    assert "## Vezetői fókusz" in report


def test_daily_briefing_uses_budapest_date_for_new_companies():
    db = FakeDB()
    db.rows["leads"].append({
        "company_name": "Éjfél után létrejött Kft.",
        "created_at": "2026-11-14T23:30:00Z",
        "status": "research",
    })
    report = build_daily_briefing(db, today=date(2026, 11, 15))
    assert "Éjfél után létrejött Kft." in report



def test_daily_briefing_falls_back_when_legacy_schema_lacks_website_column():
    class MissingWebsiteQuery(Query):
        def select(self, columns):
            if "website" in columns:
                raise RuntimeError("column leads.website does not exist")
            return self

    class MissingWebsiteDB(FakeDB):
        def table(self, name):
            if name == "leads":
                return MissingWebsiteQuery(self, name)
            return super().table(name)

    report = build_daily_briefing(MissingWebsiteDB(), today=date(2026, 11, 15))
    assert "JARVIS – napi vezetői jelentés" in report
    assert "Adatbázis-séma figyelmeztetés" in report
    assert "website" in report


def test_local_date_handles_missing_invalid_naive_and_utc_values():
    from daily_briefing import _local_date

    assert _local_date(None) is None
    assert _local_date("not-a-date") is None
    assert _local_date("2026-11-15T01:00:00") == date(2026, 11, 15)
    assert _local_date("2026-11-14T23:30:00Z") == date(2026, 11, 15)


def test_daily_briefing_empty_data_uses_truthful_empty_states():
    class EmptyDB:
        def table(self, _name):
            class EmptyQuery(Query):
                def execute(self):
                    return Result([])
            return EmptyQuery(self, _name)

    report = build_daily_briefing(EmptyDB(), today=date(2026, 11, 15))

    assert "Vizsgált cégek (legfeljebb 1500): 0" in report
    assert "Még nincs elegendő strukturált kutatási adat" in report
    assert "Nincs sürgős vagy magas prioritású" in report
    assert "Nincs rögzített lejárt" in report
    assert "Nincs mára határidőzött" in report
    assert "Ma még nem került új cég" in report
    assert "Nincs sürgős, határidős feladat" in report


def test_daily_briefing_propagates_non_schema_database_errors():
    class BrokenQuery(Query):
        def execute(self):
            raise RuntimeError("mock database outage")

    class BrokenDB:
        def table(self, name):
            return BrokenQuery(self, name)

    import pytest
    with pytest.raises(RuntimeError, match="mock database outage"):
        build_daily_briefing(BrokenDB(), today=date(2026, 11, 15))


def test_daily_briefing_main_writes_only_briefing_and_uses_its_own_switch(monkeypatch, tmp_path, capsys):
    import jarvis_common
    import daily_briefing
    import automation_control

    monkeypatch.chdir(tmp_path)
    checked = []
    monkeypatch.setattr(
        automation_control, "is_automation_enabled",
        lambda _db, key: checked.append(key) or key == "daily_briefing",
    )
    monkeypatch.setattr(jarvis_common, "get_service_supabase", lambda: FakeDB())
    monkeypatch.setattr(daily_briefing, "build_daily_briefing", lambda _db: "# Daily report")

    daily_briefing.main()

    output = (tmp_path / "daily_briefing.md").read_text(encoding="utf-8")
    assert output == "# Daily report"
    assert output in capsys.readouterr().out
    assert checked == ["daily_briefing"]


def test_daily_briefing_disabled_switch_skips_report_generation(monkeypatch, tmp_path):
    import jarvis_common
    import daily_briefing
    import automation_control

    monkeypatch.chdir(tmp_path)
    monkeypatch.setattr(automation_control, "is_automation_enabled", lambda _db, _key: False)
    monkeypatch.setattr(jarvis_common, "get_service_supabase", lambda: FakeDB())
    monkeypatch.setattr(
        daily_briefing, "build_daily_briefing",
        lambda _db: (_ for _ in ()).throw(AssertionError("briefing must not run when disabled")),
    )

    daily_briefing.main()

    assert not (tmp_path / "daily_briefing.md").exists()


def test_daily_briefing_main_reports_and_reraises_build_failure(monkeypatch, tmp_path):
    import jarvis_common
    import daily_briefing
    import pytest

    failure = RuntimeError("mock report build failure")
    reports = []
    import automation_control
    monkeypatch.chdir(tmp_path)
    monkeypatch.setattr(automation_control, "is_automation_enabled", lambda _db, key: key in {"daily_briefing", "proactive_monitor"})
    monkeypatch.setattr(jarvis_common, "get_service_supabase", lambda: FakeDB())
    monkeypatch.setattr(
        daily_briefing, "build_daily_briefing",
        lambda _db: (_ for _ in ()).throw(failure),
    )
    monkeypatch.setattr(
        daily_briefing, "report_error",
        lambda error, **kwargs: reports.append((error, kwargs)),
    )

    with pytest.raises(RuntimeError) as caught:
        daily_briefing.main()

    assert caught.value is failure
    assert reports[0][1]["module"] == "daily_briefing"
    assert reports[0][1]["operation"] == "build_report"
    assert not (tmp_path / "daily_briefing.md").exists()


def test_follow_up_queue_only_returns_due_consent_valid_unanswered_leads():
    from daily_briefing import build_follow_up_queue

    today = date(2026, 11, 15)
    eligible = {
        "id": "lead-eligible", "company_name": "Engedélyezett Kft.",
        "status": "sent", "email": "ok@example.test",
        "consent_basis": "consent", "consent_confirmed_at": "2026-11-13T09:00:00Z",
        "approved_to_contact": True, "opted_out": False,
        "reply_category": None, "last_inbound_message_id": None,
        "follow_up_count": 0, "next_follow_up_at": "2026-11-18T09:00:00Z",
    }
    rejected = [
        {**eligible, "id": "opted-out", "opted_out": True},
        {**eligible, "id": "no-consent", "consent_basis": None},
        {**eligible, "id": "replied", "reply_category": "reply"},
        {**eligible, "id": "already-followed-up", "follow_up_count": 1},
        {**eligible, "id": "future-consent", "consent_confirmed_at": "2026-11-24T09:00:00Z"},
        {**eligible, "id": "too-late", "next_follow_up_at": "2026-12-20T09:00:00Z"},
    ]

    queue = build_follow_up_queue([eligible, *rejected], today=today, days_ahead=7)

    assert queue == [{
        "lead_id": "lead-eligible",
        "company_name": "Engedélyezett Kft.",
        "due": "2026-11-18",
        "overdue": False,
    }]


def test_follow_up_queue_marks_overdue_items_without_contacting_them():
    from daily_briefing import build_follow_up_queue

    lead = {
        "id": "lead-overdue", "company_name": "Lejárt Kft.",
        "status": "follow_up_sent", "email": "ok@example.test",
        "consent_basis": "consent", "consent_confirmed_at": "2026-11-10T09:00:00Z",
        "approved_to_contact": True, "opted_out": False,
        "reply_category": None, "last_inbound_message_id": None,
        "follow_up_count": 0, "next_follow_up_at": "2026-11-12T09:00:00Z",
    }

    queue = build_follow_up_queue([lead], today=date(2026, 11, 15))

    assert len(queue) == 1
    assert queue[0]["overdue"] is True
    assert queue[0]["lead_id"] == "lead-overdue"


def test_daily_briefing_surfaces_crm_outcomes_and_only_learns_from_minimum_sample():
    db = FakeDB()
    db.rows["leads"].extend([
        {
            "id": "223e4567-e89b-42d3-a456-426614174001",
            "company_name": "Második Kft.", "source": "manual",
            "notes": "Leadkutatás; tényleges ország: Hungary; iparág: Manufacturing. "
                     "AI üzleti illeszkedési becslés: 75/100; bizonyosság: high; "
                     "alátámasztó jelek: termékoldal; esettanulmány; javasolt kutatási lépés: validálás",
        },
        {
            "id": "323e4567-e89b-42d3-a456-426614174002",
            "company_name": "Harmadik Kft.", "source": "manual",
            "notes": "Leadkutatás; tényleges ország: Hungary; iparág: Manufacturing. "
                     "AI üzleti illeszkedési becslés: 70/100; bizonyosság: medium; "
                     "alátámasztó jelek: termékoldal; javasolt kutatási lépés: validálás",
        },
        {
            "id": "423e4567-e89b-42d3-a456-426614174003",
            "company_name": "Negyedik Kft.", "source": "manual",
            "notes": "Leadkutatás; tényleges ország: Hungary; iparág: Manufacturing. "
                     "AI üzleti illeszkedési becslés: 65/100; bizonyosság: medium; "
                     "alátámasztó jelek: termékoldal; javasolt kutatási lépés: validálás",
        },
    ])
    db.rows["lead_customer_lifecycle"] = [
        {"lead_id": "123e4567-e89b-42d3-a456-426614174000", "stage": "customer"},
        {"lead_id": "223e4567-e89b-42d3-a456-426614174001", "stage": "lost"},
        {"lead_id": "323e4567-e89b-42d3-a456-426614174002", "stage": "pilot"},
    ]
    db.rows["lead_customer_lifecycle_events"] = []
    db.rows["tasks"].append({
        "id": "task-no-response",
        "lead_id": "423e4567-e89b-42d3-a456-426614174003",
        "title": "Outcome measurement",
        "status": "done",
        "completed_at": "2026-11-15T10:00:00Z",
        "notes": "[JARVIS_STAGE:outcome_measurement] Eredmény: nincs válasz: nem érkezett reakció",
    })

    report = build_daily_briefing(db, today=date(2026, 11, 15))

    assert "## CRM outcome visszacsatolás" in report
    assert "Értékes üzleti előrelépés: 2" in report
    assert "Negatív üzleti eredmény / elvesztett lead: 1" in report
    assert "Válasz nélkül: 1 (nem minősítjük automatikusan negatívnak)" in report
    assert "pozitív arány 67%" in report
    assert "nem indít kapcsolatfelvételt" in report


def test_daily_briefing_does_not_treat_missing_crm_tables_as_zero_outcomes():
    class MissingCrmDB(FakeDB):
        def table(self, name):
            if name in {"lead_customer_lifecycle", "lead_customer_lifecycle_events"}:
                raise RuntimeError("CRM schema not available")
            return super().table(name)

    report = build_daily_briefing(MissingCrmDB(), today=date(2026, 11, 15))
    assert "A CRM outcome-adatok most nem olvashatók" in report
    assert "Értékes üzleti előrelépés: 0" not in report


def test_daily_briefing_includes_read_only_evidence_quality_and_calibration():
    db = FakeDB()
    report = build_daily_briefing(db, today=date(2026, 11, 15))
    assert "## Evidence Quality & Confidence Calibration" in report
    assert "Még nincs indexelt, strukturált forrásbizonyíték" in report
    assert "nem módosít forrásreputációt, confidence-ot vagy leadpontszámot" in report


def test_daily_briefing_includes_opportunity_evidence_chain_and_gaps_read_only():
    db = FakeDB()
    db.rows.update({
        "saas_opportunities": [{
            "id": "opp-1", "market_pattern_id": "pattern-1",
            "name": "Ajánlatkezelési automatizálás", "summary": "Ajánlatkezelés",
            "status": "shortlisted", "score_evidence": {},
        }],
        "market_problem_patterns": [{
            "id": "pattern-1", "title": "Lassú ajánlatkezelés",
            "status": "validated", "confidence": 0.8,
        }],
        "market_pattern_pains": [
            {"market_pattern_id": "pattern-1", "company_pain_id": "pain-1"},
            {"market_pattern_id": "pattern-1", "company_pain_id": "pain-2"},
        ],
        "business_pain_hypotheses": [
            {"id": "pain-1", "lead_id": "company-1", "statement": "Kézi ajánlatkészítés",
             "status": "supported", "evidence": [{
                 "source_url": "https://one.example/case", "excerpt": "A cég manuálisan készít ajánlatokat.",
                 "observed_at": "2026-11-20T00:00:00Z", "evidence_type": "supporting",
             }]},
            {"id": "pain-2", "lead_id": "company-2", "statement": "Hosszú átfutási idő",
             "status": "supported", "evidence": [{
                 "source_url": "https://two.example/report", "excerpt": "Az ajánlatok több napot vesznek igénybe.",
                 "observed_at": "2026-11-21T00:00:00Z", "evidence_type": "supporting",
             }]},
        ],
        "opportunity_assessments": [],
    })
    report = build_daily_briefing(db, today=date(2026, 11, 15))
    assert "## Evidence Quality & Confidence Calibration" in report
    assert "## Opportunity Evidence Audit – teljes bizonyítéklánc" in report
    assert "Ajánlatkezelési automatizálás" in report
    assert "Lassú ajánlatkezelés" in report
    assert "Kézi ajánlatkészítés" in report
    assert "https://one.example/case" in report
    assert "HIÁNYZÓ INFORMÁCIÓ" in report
    assert "Fizetési hajlandóság" in report
    assert "nem módosít opportunity-t vagy pontszámot" in report


def test_daily_briefing_integrates_human_decision_benchmark_without_score_snapshot_leakage():
    db = FakeDB()
    db.rows["lead_review_events"] = [
        {"id": "review-1", "lead_id": db.rows["leads"][0]["id"],
         "event_type": "approved", "created_at": "2026-11-20T10:00:00Z",
         "note": "Megfelelő üzleti illeszkedés"}
    ]
    db.rows["market_pattern_review_events"] = [
        {"id": "pattern-review-1", "market_pattern_id": "pattern-1",
         "decision": "validated", "reviewed_at": "2026-11-21T10:00:00Z",
         "note": "Két vállalatból származó bizonyíték"}
    ]
    db.rows["saas_opportunity_review_events"] = [
        {"id": "opportunity-review-1", "opportunity_id": "opportunity-1",
         "decision": "rejected", "reviewed_at": "2026-11-22T10:00:00Z",
         "note": "Nem igazolt fizetési hajlandóság"}
    ]
    report = build_daily_briefing(db, today=date(2026, 11, 23))
    assert "## Human Decision Benchmark – emberi döntések és későbbi eredmények" in report
    assert "Rögzített emberi review esemény: 3" in report
    assert "előzetes, időbélyegzett score-pillanatképpel értékelhető: 0" in report
    assert "Még nincs emberi döntéshez kapcsolható, időbélyegzett score-pillanatkép" in report
    assert "nem tanít modellt" in report
    # The previously implemented intelligence reports remain in the same briefing.
    assert "## CRM outcome visszacsatolás" in report
    assert "## Evidence Quality & Confidence Calibration" in report
    assert "## Opportunity Evidence Audit – teljes bizonyítéklánc" in report


def test_daily_briefing_includes_external_market_signal_and_internal_pain_match():
    db = FakeDB()
    db.rows["business_pain_hypotheses"] = [{
        "id": "pain-1",
        "lead_id": "company-1",
        "category": "finance",
        "statement": "Manual invoice processing creates delays for finance teams",
        "status": "hypothesis",
        "created_at": "2026-12-01T10:00:00Z",
        "evidence": [{
            "source_url": "https://publisher.example/source",
            "excerpt": "Evidence about manual invoice processing.",
            "evidence_type": "supporting",
        }],
    }]
    db.rows["market_intelligence_signals"] = [{
        "id": "signal-1",
        "source_name": "Publisher Daily",
        "source_kind": "technology",
        "title": "AI automation improves invoice processing workflow",
        "summary": "Finance teams use software to reduce manual invoice work.",
        "source_url": "https://publisher.example/market-story",
        "topic_tags": ["ai_technology", "finance"],
        "published_at": "2026-12-04T10:00:00Z",
        "captured_at": "2026-12-04T10:05:00Z",
        "status": "new",
    }]

    report = build_daily_briefing(db, today=date(2026, 12, 5))

    assert "Külső piaci, technológiai és szabályozási figyelés" in report
    assert "AI automation improves invoice processing workflow" in report
    assert "Publisher Daily" in report
    assert "kulcsszó-egyezésen alapuló kutatási támpont" in report
    assert "https://publisher.example/market-story" in report
