"""Composed Opportunity Discovery -> shortlist gate -> evaluator preview test.

Database RPC state transitions are exercised separately in the isolated
PostgreSQL pgTAP E2E test. This test composes the actual Python discovery and
evaluator services with a deterministic in-memory Supabase-compatible fake.
"""
from __future__ import annotations

from uuid import uuid4

import pytest

from market_pattern_discovery import discover_market_patterns
from opportunity_evaluator import OpportunityEvaluationError, evaluate_opportunity_candidate


class _Response:
    def __init__(self, data):
        self.data = data


class _Query:
    def __init__(self, db, table_name):
        self.db = db
        self.table_name = table_name
        self.filters = {}
        self.insert_rows = None
        self.limit_value = None

    def select(self, _columns):
        return self

    def eq(self, key, value):
        self.filters[key] = value
        return self

    def order(self, _column, desc=False):
        return self

    def limit(self, value):
        self.limit_value = value
        return self

    def insert(self, rows):
        self.insert_rows = rows if isinstance(rows, list) else [rows]
        return self

    def execute(self):
        rows = self.db.tables.setdefault(self.table_name, [])
        if self.insert_rows is not None:
            inserted = []
            for item in self.insert_rows:
                row = dict(item)
                if self.table_name in {"market_problem_patterns", "saas_opportunities"}:
                    row["id"] = str(uuid4())
                if self.table_name == "market_pattern_pains" and any(
                    existing.get("market_pattern_id") == row.get("market_pattern_id")
                    and existing.get("company_pain_id") == row.get("company_pain_id")
                    for existing in rows
                ):
                    continue
                rows.append(row)
                inserted.append(row)
            return _Response(inserted)
        selected = [
            row for row in rows
            if all(row.get(key) == value for key, value in self.filters.items())
        ]
        if self.limit_value is not None:
            selected = selected[: self.limit_value]
        return _Response(selected)


class _DB:
    def __init__(self, pains):
        self.tables = {"business_pain_hypotheses": [dict(item) for item in pains]}

    def table(self, name):
        return _Query(self, name)


def _source_backed_pain(pain_id, lead_id, statement, excerpt):
    return {
        "id": pain_id,
        "lead_id": lead_id,
        "statement": statement,
        "category": "finance",
        "confidence": 0.7,
        "status": "supported",
        "created_at": "2026-11-29T10:00:00Z",
        "evidence": [{
            "source_url": f"https://{lead_id}.example.invalid/finance-process",
            "excerpt": excerpt,
            "observed_at": "2026-11-29T09:30:00Z",
            "evidence_type": "supporting",
        }],
    }


def _provider_response(pains):
    dimensions = (
        "problem_evidence", "business_value", "willingness_to_pay",
        "feasibility", "reusability", "risk",
    )
    score_evidence = {}
    for dimension in dimensions:
        score_evidence[dimension] = [
            {
                "pain_hypothesis_id": pain["id"],
                **pain["evidence"][0],
            }
            for pain in pains
        ]
    return {
        "status": "scored",
        "scores": {
            "problem_evidence": 80,
            "business_value": 70,
            "willingness_to_pay": 60,
            "feasibility": 90,
            "reusability": 80,
            "risk": 20,
        },
        "assessment_confidence": 0.82,
        "score_rationale": {key: f"Evidence review for {key}" for key in dimensions},
        "score_evidence": score_evidence,
    }


def test_discovery_to_human_shortlist_to_non_persisted_evaluator_preview():
    pains = [
        _source_backed_pain(
            "pain-company-one", "company-one",
            "Manual invoice reconciliation requires repeated weekly work",
            "Finance staff manually reconcile invoices every week.",
        ),
        _source_backed_pain(
            "pain-company-two", "company-two",
            "Manual invoice reconciliation consumes several hours each week",
            "The team repeats manual invoice reconciliation each week.",
        ),
    ]
    db = _DB(pains)

    first = discover_market_patterns(db)
    replay = discover_market_patterns(db)

    assert first["patterns_created"] == 1
    assert first["evidence_links_created"] == 2
    assert first["saas_candidates_created"] == 1
    assert replay["patterns_created"] == 0
    assert replay["evidence_links_created"] == 0
    assert replay["saas_candidates_created"] == 0

    pattern_row = db.tables["market_problem_patterns"][0]
    candidate_row = db.tables["saas_opportunities"][0]
    pattern_row["status"] = "validated"  # State produced by the authenticated review RPC.
    candidate_row["status"] = "draft"

    linked_ids = [
        link["company_pain_id"]
        for link in db.tables["market_pattern_pains"]
        if link["market_pattern_id"] == pattern_row["id"]
    ]
    pattern = {
        "id": pattern_row["id"],
        "title": pattern_row["title"],
        "company_pain_ids": linked_ids,
        "confidence": pattern_row["confidence"],
        "status": pattern_row["status"],
    }
    candidate = {
        "id": candidate_row["id"],
        "market_pattern_id": candidate_row["market_pattern_id"],
        "name": candidate_row["name"],
        "summary": candidate_row["summary"],
        "status": candidate_row["status"],
    }

    provider_calls = []
    response = _provider_response(pains)
    with pytest.raises(OpportunityEvaluationError, match="must_be_shortlisted"):
        evaluate_opportunity_candidate(
            market_pattern=pattern,
            candidate=candidate,
            company_pains=pains,
            provider=lambda prompt: provider_calls.append(prompt) or response,
        )
    assert provider_calls == []

    candidate["status"] = "shortlisted"  # State produced by the explicit human shortlist RPC.
    preview = evaluate_opportunity_candidate(
        market_pattern=pattern,
        candidate=candidate,
        company_pains=pains,
        provider=lambda prompt: provider_calls.append(prompt) or response,
    )

    assert preview["status"] == "scored"
    assert preview["weighted_score"] == 76.5
    assert preview["requires_human_approval"] is True
    assert preview["persisted"] is False
    assert len(provider_calls) == 1
    assert "untrusted data" in provider_calls[0]
    assert db.tables["saas_opportunities"][0]["status"] == "draft"
    assert "opportunity_assessments" not in db.tables
