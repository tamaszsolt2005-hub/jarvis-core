"""Deterministic CI integration for discovery snapshot -> deep research -> evidence persistence.

This test uses a provider and repository fakes: it never calls Gemini, Supabase,
a scheduler, or outbound communications.
"""
from datetime import datetime, timezone
from uuid import uuid4

from company_dossier import stamp_company_dossier
from company_research_refresh_queue import enqueue_company_research_refreshes
from company_research_store import make_company_research_snapshot_persister, save_company_research_snapshot
from company_research_execution import make_company_research_handler
from company_research_worker import run_one_company_research_job


class Response:
    def __init__(self, data):
        self.data = data


class MemoryQuery:
    def __init__(self, db, table):
        self.db = db
        self.table_name = table
        self.filters = {}
        self.insert_rows = None
        self.limit_value = None

    def select(self, *_args, **_kwargs):
        return self

    def eq(self, key, value):
        self.filters[key] = value
        return self

    def order(self, *_args, **_kwargs):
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
                if self.table_name in {"business_pain_hypotheses", "market_problem_patterns", "saas_opportunities"}:
                    row.setdefault("id", str(uuid4()))
                if self.table_name == "market_pattern_pains" and any(
                    existing.get("market_pattern_id") == row.get("market_pattern_id")
                    and existing.get("company_pain_id") == row.get("company_pain_id")
                    for existing in rows
                ):
                    continue
                rows.append(row)
                inserted.append(row)
            return Response(inserted)
        selected = [
            row for row in rows
            if all(row.get(key) == value for key, value in self.filters.items())
        ]
        if self.limit_value is not None:
            selected = selected[:self.limit_value]
        return Response(selected)


class MemoryDB:
    def __init__(self):
        self.tables = {"company_research_snapshots": []}

    def table(self, name):
        return MemoryQuery(self, name)


class FakeProvider:
    def research_company(self, *, prompt, heartbeat):
        assert "Example Manufacturing" in prompt
        return {
            "research": {
                "company_facts": [{
                    "category": "operational_process",
                    "fact": "The company processes supplier invoices manually.",
                    "source_url": "https://example.com/operations",
                }],
                "decision_maker": {},
                "pain_hypotheses": [{
                    "statement": "Manual invoice reconciliation may delay month-end closing",
                    "category": "finance",
                    "confidence": 0.62,
                    "source_url": "https://example.com/finance",
                    "excerpt": "Invoices are reconciled manually over several days.",
                }],
                "lead_fit_assessment": {
                    "assessment_version": "1.0",
                    "fit_score": 78,
                    "confidence": 0.72,
                    "rationale": "Grounded evidence indicates a repeatable finance workflow.",
                    "fit_signals": ["Manual invoice processing"],
                    "risk_signals": ["No confirmed buying intent"],
                    "recommended_next_step": "Validate the workflow with a human reviewer.",
                    "evidence": [{
                        "source_url": "https://example.com/operations",
                        "claim": "The company processes supplier invoices manually.",
                        "evidence_type": "fact",
                    }],
                },
            },
            "grounded_sources": [
                {"source_url": "https://example.com/operations", "title": "Operations", "snippet": "Manual supplier invoice processing"},
                {"source_url": "https://example.com/finance", "title": "Finance", "snippet": "Invoices are reconciled over several days"},
            ],
        }


class FakeJobRepository:
    def __init__(self):
        self.job = None
        self.completed = None

    def create(self, *, operation_id, lead_id, payload, **_kwargs):
        if self.job is None:
            self.job = {
                "operation_id": operation_id,
                "lead_id": lead_id,
                "payload": payload,
                "status": "queued",
                "attempt_count": 1,
            }
        return self.job

    def claim(self, *, worker_id, lease_seconds=60, max_concurrent_jobs=3):
        if not self.job or self.job.get("status") != "queued":
            return None
        self.job["status"] = "running"
        self.job["lease_owner"] = worker_id
        return dict(self.job)

    def heartbeat(self, *, operation_id, worker_id, lease_seconds=60):
        return {"operation_id": operation_id, "lease_owner": worker_id}

    def complete(self, *, operation_id, worker_id, result=None, actual_cost_microusd=None):
        self.completed = dict(result or {})
        self.job["status"] = "succeeded"
        return {"operation_id": operation_id, "status": "succeeded", "result": self.completed}

    def fail(self, **_kwargs):
        self.job["status"] = "dead_letter"
        return {"status": "dead_letter"}


def test_initial_discovery_snapshot_is_deep_researched_and_pain_evidence_persisted():
    lead_id = str(uuid4())
    db = MemoryDB()

    # This is the immutable, source-grounded starter dossier produced by global discovery.
    initial_dossier = stamp_company_dossier({
        "facts": [{
            "category": "business_model",
            "fact": "Example Manufacturing supplies industrial components.",
            "source_url": "https://example.com/about",
        }],
        "decision_maker": {},
    })
    save_company_research_snapshot(
        db, lead_id=lead_id, company_domain="example.com", dossier=initial_dossier
    )

    # A second company's independently sourced pain is required before the
    # cross-company pattern engine may create a generic draft SaaS candidate.
    db.tables["business_pain_hypotheses"] = [{
        "id": "existing-company-pain",
        "lead_id": str(uuid4()),
        "statement": "Manual invoice reconciliation may delay month-end closing",
        "category": "finance",
        "confidence": 0.58,
        "status": "hypothesis",
        "evidence": [{
            "source_url": "https://other.example.com/finance",
            "excerpt": "Invoices are reconciled manually and take several days.",
            "evidence_type": "supporting",
        }],
    }]

    leads = [{
        "id": lead_id,
        "company_name": "Example Manufacturing",
        "website": "https://example.com",
        "status": "research",
    }]
    repository = FakeJobRepository()
    queued = enqueue_company_research_refreshes(
        repository,
        leads,
        {lead_id: initial_dossier},
        limits={
            "max_jobs_per_hour": 10,
            "max_jobs_per_domain_per_day": 10,
            "max_concurrent_jobs": 2,
            "max_daily_cost_microusd": 1_000_000,
        },
        input_price_microusd_per_million_tokens=1_000_000,
        output_price_microusd_per_million_tokens=1_000_000,
        now=datetime(2026, 12, 1, tzinfo=timezone.utc),
    )
    assert len(queued) == 1
    assert queued[0]["payload"]["reason"] == "deep_research_required"

    outcome = run_one_company_research_job(
        repository,
        worker_id="ci-company-intelligence",
        handler=make_company_research_handler(FakeProvider()),
        result_persister=make_company_research_snapshot_persister(db),
    )

    assert outcome["status"] == "succeeded"
    assert repository.job["status"] == "succeeded"
    assert len(db.tables["company_research_snapshots"]) == 2
    latest = repository.completed["company_dossier"]
    assert latest["lead_fit_assessment"]["status"] == "assessed"
    assert latest["lead_fit_assessment"]["assessment_version"] == "1.0"
    assert len(latest["pain_hypotheses"]) == 1
    assert len(db.tables["business_pain_hypotheses"]) == 2
    assert repository.completed["snapshot_persisted"] is True
    assert repository.completed["pain_hypotheses_created"] == 1
    assert repository.completed["market_pattern_discovery"]["patterns_created"] == 1
    assert repository.completed["market_pattern_discovery"]["saas_candidates_created"] == 1
    assert db.tables["saas_opportunities"][0]["status"] == "draft"
