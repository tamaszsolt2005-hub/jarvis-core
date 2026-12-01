from opportunity_evidence_audit import build_opportunity_evidence_audits


def _fixture():
    opportunities = [{
        "id": "opp-1", "market_pattern_id": "pattern-1",
        "name": "Automatizált ajánlatkezelés", "summary": "Ajánlatkezelési folyamat",
        "status": "shortlisted", "score_evidence": {},
    }]
    patterns = [{
        "id": "pattern-1", "title": "Lassú ajánlatkezelés",
        "status": "validated", "confidence": 0.8,
    }]
    links = [
        {"market_pattern_id": "pattern-1", "company_pain_id": "pain-1"},
        {"market_pattern_id": "pattern-1", "company_pain_id": "pain-2"},
    ]
    pains = [
        {
            "id": "pain-1", "lead_id": "company-1", "statement": "Kézi ajánlatkészítés",
            "status": "supported", "evidence": [{
                "source_url": "https://one.example/case", "excerpt": "A cég manuálisan készít ajánlatokat.",
                "observed_at": "2026-11-20T00:00:00Z", "evidence_type": "supporting",
            }],
        },
        {
            "id": "pain-2", "lead_id": "company-2", "statement": "Hosszú átfutási idő",
            "status": "supported", "evidence": [{
                "source_url": "https://two.example/report", "excerpt": "Az ajánlatok elkészítése több napot vesz igénybe.",
                "observed_at": "2026-11-21T00:00:00Z", "evidence_type": "supporting",
            }],
        },
    ]
    return opportunities, patterns, links, pains


def test_audit_builds_complete_opportunity_pattern_pain_evidence_chain():
    report = build_opportunity_evidence_audits(*_fixture())[0]
    assert [item["stage"] for item in report["chain"]] == [
        "opportunity", "market_pattern", "company_pain", "company_pain"
    ]
    assert report["company_count"] == 2
    assert report["evidence_count"] == 2
    assert report["source_domains"] == ["one.example", "two.example"]
    assert report["read_only"] is True


def test_explicit_contradicting_evidence_is_reported():
    opportunities, patterns, links, pains = _fixture()
    pains[1]["evidence"].append({
        "source_url": "https://two.example/correction",
        "excerpt": "Correction: no such delay was found.",
        "observed_at": "2026-11-22T00:00:00Z",
        "evidence_type": "contradicting",
    })
    report = build_opportunity_evidence_audits(opportunities, patterns, links, pains)[0]
    assert report["contradicting_count"] == 1
    assert any(item["type"] == "explicit_contradicting_evidence" for item in report["contradictions"])


def test_rejected_linked_pain_is_flagged_as_contradiction():
    opportunities, patterns, links, pains = _fixture()
    pains[0]["status"] = "rejected"
    report = build_opportunity_evidence_audits(opportunities, patterns, links, pains)[0]
    assert any(item["type"] == "rejected_linked_pain" for item in report["contradictions"])


def test_missing_pattern_evidence_and_assessment_are_explicit():
    opportunities, patterns, links, pains = _fixture()
    pains[0]["evidence"] = []
    report = build_opportunity_evidence_audits(opportunities, patterns, links, pains)[0]
    assert any("forráshivatkozás" in item for item in report["missing_information"])
    assert any("assessment" in item for item in report["missing_information"])
    assert any("ellenbizonyíték" in item for item in report["missing_information"])
    assert any("Fizetési hajlandóság" in item for item in report["missing_information"])


def test_missing_or_unvalidated_pattern_and_less_than_two_companies_are_flagged():
    opportunities, patterns, links, pains = _fixture()
    patterns[0]["status"] = "candidate"
    pains.pop()
    links.pop()
    report = build_opportunity_evidence_audits(opportunities, patterns, links, pains)[0]
    assert any("nincs validált" in item for item in report["missing_information"])
    assert any("két különböző vállalat" in item for item in report["missing_information"])


def test_assessment_evidence_outside_chain_and_counter_evidence_are_flagged():
    opportunities, patterns, links, pains = _fixture()
    assessments = [{
        "id": "assessment-1", "opportunity_id": "opp-1",
        "approval_status": "approved", "approved_at": "2026-11-30T00:00:00Z",
        "score_evidence": {
            "problem_evidence": [{
                "pain_hypothesis_id": "other-pain", "source_url": "https://bad.example",
                "excerpt": "Outside chain", "evidence_type": "contradicting",
            }]
        },
    }]
    report = build_opportunity_evidence_audits(
        opportunities, patterns, links, pains, assessments
    )[0]
    types = {item["type"] for item in report["contradictions"]}
    assert "assessment_dimension_counter_evidence" in types
    assert "assessment_reference_outside_pattern_chain" in types
    assert report["assessment_id"] == "assessment-1"


def test_duplicate_evidence_records_are_deduplicated_and_each_opportunity_is_returned():
    opportunities, patterns, links, pains = _fixture()
    pains[0]["evidence"].append(dict(pains[0]["evidence"][0]))
    opportunities.append({
        "id": "opp-2", "market_pattern_id": "missing-pattern",
        "name": "Másik lehetőség", "status": "draft",
    })
    reports = build_opportunity_evidence_audits(opportunities, patterns, links, pains)
    assert len(reports) == 2
    assert reports[0]["evidence_count"] == 2
    assert any("piaci mintázat rekordja hiányzik" in item for item in reports[1]["missing_information"])
