from types import SimpleNamespace

import pytest

import lead_research_actions as actions


class Result:
    def __init__(self, data):
        self.data = data


class Query:
    def __init__(self, rows):
        self.rows = rows

    def select(self, *_args, **_kwargs):
        return self

    def eq(self, *_args, **_kwargs):
        return self

    def limit(self, *_args, **_kwargs):
        return self

    def order(self, *_args, **_kwargs):
        return self

    def execute(self):
        return Result(self.rows)


class DB:
    def __init__(self, *, leads=None, jobs=None, snapshots=None):
        self.responses = {
            "leads": [] if leads is None else leads,
            "company_research_jobs": [] if jobs is None else jobs,
            "company_research_snapshots": [] if snapshots is None else snapshots,
        }
        self.queried = []

    def table(self, name):
        self.queried.append(name)
        return Query(self.responses[name])


def _call(db, *, auth=True, factory_calls=None):
    calls = factory_calls if factory_calls is not None else []
    result = actions.enqueue_single_lead_research(
        " lead-1 ",
        auth_session={"access_token": "session-token"},
        authorize_user=lambda session: {"user_id": "user-1"} if auth and session else None,
        service_client_factory=lambda: calls.append("created") or db,
    )
    return result, calls


def test_invalid_lead_id_is_rejected_before_authorization_or_service_client():
    calls = []
    with pytest.raises(actions.LeadResearchRequestError, match="invalid_lead_id"):
        actions.enqueue_single_lead_research(
            " " * 2,
            auth_session=None,
            authorize_user=lambda _session: pytest.fail("must not authorize invalid id"),
            service_client_factory=lambda: calls.append("created"),
        )
    with pytest.raises(actions.LeadResearchRequestError, match="invalid_lead_id"):
        actions.enqueue_single_lead_research(
            "x" * 65,
            auth_session=None,
            authorize_user=lambda _session: pytest.fail("must not authorize invalid id"),
            service_client_factory=lambda: calls.append("created"),
        )
    assert calls == []


@pytest.mark.parametrize("authorization", [None, False, {}])
def test_missing_or_empty_authorization_is_denied_before_privileged_client_creation(authorization):
    calls = []
    with pytest.raises(PermissionError, match="research_manage_permission_required"):
        actions.enqueue_single_lead_research(
            "lead-1",
            auth_session={"access_token": "session-token"},
            authorize_user=lambda _session: authorization,
            service_client_factory=lambda: calls.append("created"),
        )
    assert calls == []


@pytest.mark.parametrize(
    ("leads", "message"),
    [
        ([], "lead_not_found_or_unavailable"),
        ([{"id": "lead-1", "company_name": " "}], "lead_company_name_missing"),
    ],
)
def test_invalid_or_unavailable_lead_is_rejected(leads, message):
    db = DB(leads=leads)
    with pytest.raises(actions.LeadResearchRequestError, match=message):
        _call(db)
    assert db.queried == ["leads"]


def test_existing_active_job_is_returned_without_loading_config_or_snapshot(monkeypatch):
    db = DB(
        leads=[{"id": "lead-1", "company_name": "Example Ltd"}],
        jobs=[{
            "operation_id": "123e4567-e89b-12d3-a456-426614174000",
            "status": "running",
            "created_at": "2026-11-30T12:00:00Z",
            "job_id": "job-1",
        }],
    )
    monkeypatch.setattr(
        actions.CompanyResearchRuntimeConfig,
        "from_env",
        classmethod(lambda cls: pytest.fail("active job must not need runtime config")),
    )

    result, calls = _call(db)

    assert result == {
        "status": "running",
        "lead_id": "lead-1",
        "operation_id": "123e4567-e89b-12d3-a456-426614174000",
        "created_at": "2026-11-30T12:00:00Z",
        "reason": "existing_research_job",
    }
    assert calls == ["created"]
    assert db.queried == ["leads", "company_research_jobs"]


@pytest.mark.parametrize(
    ("jobs", "message"),
    [
        (None, "latest_job_state_unavailable"),
        ([None], "latest_job_state_invalid"),
        ([{"operation_id": None, "status": "queued"}], "latest_job_state_invalid"),
        ([{"operation_id": "op-1", "status": "unknown"}], "latest_job_state_invalid"),
    ],
)
def test_malformed_latest_job_state_fails_closed(jobs, message):
    db = DB(leads=[{"id": "lead-1", "company_name": "Example Ltd"}], jobs=jobs)
    if jobs is None:
        db.responses["company_research_jobs"] = None
    with pytest.raises(actions.LeadResearchRequestError, match=message):
        _call(db)


def test_snapshot_query_failure_fails_closed(monkeypatch):
    db = DB(
        leads=[{"id": "lead-1", "company_name": "Example Ltd"}],
        jobs=[],
    )
    db.responses["company_research_snapshots"] = None
    monkeypatch.setattr(
        actions.CompanyResearchRuntimeConfig,
        "from_env",
        classmethod(lambda cls: SimpleNamespace()),
    )
    with pytest.raises(actions.LeadResearchRequestError, match="latest_snapshot_unavailable"):
        _call(db)


def test_dead_letter_replay_ignores_existing_snapshot_and_reuses_operation_nonce(monkeypatch):
    db = DB(
        leads=[{"id": "lead-1", "company_name": "Example Ltd"}],
        jobs=[{
            "operation_id": "123e4567-e89b-12d3-a456-426614174001",
            "status": "dead_letter",
            "created_at": "2026-11-29T12:00:00Z",
            "job_id": "job-dead",
        }],
        snapshots=[{
            "lead_id": "lead-1",
            "snapshot_id": "snapshot-old",
            "researched_at": "2026-11-29T12:00:00Z",
            "dossier": {"summary": "old result"},
        }],
    )
    config = SimpleNamespace(
        limits={},
        input_price_microusd_per_million_tokens=1,
        output_price_microusd_per_million_tokens=2,
        search_price_microusd_per_thousand_queries=3,
        max_search_queries_per_attempt=4,
        max_input_tokens_per_attempt=5,
        max_output_tokens_per_attempt=6,
        max_attempts=2,
        max_age_days=30,
    )
    monkeypatch.setattr(
        actions.CompanyResearchRuntimeConfig,
        "from_env",
        classmethod(lambda cls: config),
    )
    monkeypatch.setattr(actions, "SupabaseCompanyResearchJobRepository", lambda _db: "repository")
    captured = {}

    def enqueue(_repository, leads, dossiers, **kwargs):
        captured.update({"leads": leads, "dossiers": dossiers, **kwargs})
        return [{
            "status": "queued",
            "operation_id": "op-new",
            "created_at": "2026-11-30T12:00:00Z",
            "payload": {"reason": "explicit_retry"},
        }]

    monkeypatch.setattr(actions, "enqueue_company_research_refreshes", enqueue)

    result, _calls = _call(db)

    assert result["status"] == "queued"
    assert result["operation_id"] == "op-new"
    assert captured["dossiers"] == {}
    assert captured["operation_nonce_by_lead"] == {"lead-1": "123e4567-e89b-12d3-a456-426614174001"}
    assert captured["limit"] == 1


def test_noneligible_lead_returns_safe_reason_without_worker_side_effect(monkeypatch):
    db = DB(
        leads=[{"id": "lead-1", "company_name": "Example Ltd"}],
        jobs=[],
        snapshots=[],
    )
    config = SimpleNamespace(
        limits={},
        input_price_microusd_per_million_tokens=1,
        output_price_microusd_per_million_tokens=2,
        search_price_microusd_per_thousand_queries=3,
        max_search_queries_per_attempt=4,
        max_input_tokens_per_attempt=5,
        max_output_tokens_per_attempt=6,
        max_attempts=2,
        max_age_days=30,
    )
    monkeypatch.setattr(
        actions.CompanyResearchRuntimeConfig,
        "from_env",
        classmethod(lambda cls: config),
    )
    monkeypatch.setattr(actions, "SupabaseCompanyResearchJobRepository", lambda _db: "repository")
    monkeypatch.setattr(actions, "enqueue_company_research_refreshes", lambda *_args, **_kwargs: [])

    result, _calls = _call(db)

    assert result == {
        "status": "not_eligible",
        "lead_id": "lead-1",
        "reason": "lead_is_not_eligible_or_dossier_is_fresh_or_website_is_invalid",
    }
