from copy import deepcopy

import pytest

from crm_outcome_learning import build_crm_outcome_learning_report


def _lead(lead_id, industry="Manufacturing", confidence="high"):
    return {
        "id": lead_id,
        "company_name": f"{lead_id} Kft.",
        "notes": (
            "Leadkutatás; tényleges ország: Hungary; iparág: "
            f"{industry}. AI üzleti illeszkedési becslés: 80/100; "
            f"bizonyosság: {confidence}; alátámasztó jelek: termékoldal; "
            "esettanulmány; javasolt kutatási lépés: validálás"
        ),
    }


def _task(lead_id, outcome, *, status="done", task_id="task-1"):
    return {
        "id": task_id,
        "lead_id": lead_id,
        "status": status,
        "completed_at": "2026-12-01T10:00:00Z",
        "notes": (
            "[JARVIS_STAGE:outcome_measurement] "
            f"Eredmény: {outcome}"
        ),
    }


def test_customer_stage_is_positive_and_research_features_are_preserved():
    report = build_crm_outcome_learning_report(
        [_lead("lead-1")], [], [{"lead_id": "lead-1", "stage": "customer"}], []
    )
    row = report["leads"][0]
    assert row["learning_label"] == "positive"
    assert row["research_confidence"] == "high"
    assert row["research_evidence_count"] == 2
    assert row["research_priority_score"] is not None
    assert report["counts"]["positive"] == 1


def test_explicit_task_outcome_counts_only_after_completed_measurement():
    report = build_crm_outcome_learning_report(
        [_lead("lead-1")], [_task("lead-1", "pozitív: pilot elfogadva", status="open")], [], []
    )
    assert report["leads"][0]["learning_label"] == "unknown"
    report = build_crm_outcome_learning_report(
        [_lead("lead-1")], [_task("lead-1", "pozitív: pilot elfogadva")], [], []
    )
    assert report["leads"][0]["learning_label"] == "positive"


def test_no_response_is_neutral_not_negative():
    report = build_crm_outcome_learning_report(
        [_lead("lead-1")], [_task("lead-1", "nincs válasz: nem reagáltak")], [], []
    )
    assert report["leads"][0]["learning_label"] == "no_response"
    assert report["counts"]["negative"] == 0
    assert report["counts"]["no_response"] == 1


def test_lost_crm_stage_is_negative():
    report = build_crm_outcome_learning_report(
        [_lead("lead-1")], [], [{"lead_id": "lead-1", "stage": "lost"}], []
    )
    assert report["leads"][0]["learning_label"] == "negative"


def test_conflicting_crm_and_task_signals_are_excluded_from_learning():
    report = build_crm_outcome_learning_report(
        [_lead("lead-1")], [_task("lead-1", "negatív: nem megfelelő")],
        [{"lead_id": "lead-1", "stage": "customer"}], []
    )
    row = report["leads"][0]
    assert row["learning_label"] == "conflict"
    assert row["conflicting_signals"] is True
    assert report["counts"]["conflict"] == 1
    assert row["eligible_for_cohort_learning"] is False


def test_latest_crm_stage_event_wins_when_current_state_missing():
    events = [
        {"lead_id": "lead-1", "event_type": "stage_changed", "to_stage": "lost", "created_at": "2026-11-30T10:00:00Z"},
        {"lead_id": "lead-1", "event_type": "stage_changed", "to_stage": "pilot", "created_at": "2026-12-01T10:00:00Z"},
    ]
    report = build_crm_outcome_learning_report([_lead("lead-1")], [], [], events)
    assert report["leads"][0]["crm_stage"] == "pilot"
    assert report["leads"][0]["learning_label"] == "positive"


def test_cohort_learning_requires_minimum_decision_sample():
    leads = [_lead(f"lead-{i}") for i in range(3)]
    states = [{"lead_id": f"lead-{i}", "stage": "customer"} for i in range(3)]
    report = build_crm_outcome_learning_report(leads, [], states, [], min_cohort_size=3)
    industry = next(row for row in report["segments"] if row["dimension"] == "industry")
    assert industry["decision_sample_count"] == 3
    assert industry["eligible_for_learning"] is True
    assert industry["positive_rate"] == 1.0


def test_small_cohort_is_reported_but_not_used_for_learning():
    leads = [_lead("lead-1"), _lead("lead-2")]
    states = [{"lead_id": f"lead-{i}", "stage": "customer"} for i in (1, 2)]
    report = build_crm_outcome_learning_report(leads, [], states, [], min_cohort_size=3)
    industry = next(row for row in report["segments"] if row["dimension"] == "industry")
    assert industry["decision_sample_count"] == 2
    assert industry["eligible_for_learning"] is False
    assert industry["positive_rate"] == 1.0


def test_report_is_read_only_and_does_not_mutate_source_records():
    leads = [_lead("lead-1")]
    tasks = [_task("lead-1", "pozitív: pilot elfogadva")]
    states = [{"lead_id": "lead-1", "stage": "pilot"}]
    before = deepcopy((leads, tasks, states))
    report = build_crm_outcome_learning_report(leads, tasks, states, [])
    assert (leads, tasks, states) == before
    assert report["read_only"] is True
    assert report["automatic_score_updates"] is False
    assert report["outreach_triggered"] is False


def test_invalid_minimum_sample_is_rejected():
    with pytest.raises(ValueError, match="min_cohort_size"):
        build_crm_outcome_learning_report([], [], [], [], min_cohort_size=1)


def test_unknown_free_text_is_not_guessed_as_positive_or_negative():
    report = build_crm_outcome_learning_report(
        [_lead("lead-1")],
        [_task("lead-1", "szerintem ígéretesnek tűnik")],
        [], []
    )
    assert report["leads"][0]["learning_label"] == "unknown"


def test_outcome_is_attributed_to_the_upstream_recommendation_not_measurement_task():
    tasks = [
        {
            "id": "task-follow-up",
            "lead_id": "lead-1",
            "status": "done",
            "completed_at": "2026-11-29T10:00:00Z",
            "notes": "[JARVIS_STAGE:follow_up_review] Korábbi belső javaslat",
        },
        _task("lead-1", "pozitív: pilot elfogadva", task_id="task-outcome"),
    ]
    report = build_crm_outcome_learning_report(
        [_lead("lead-1")], tasks, [{"lead_id": "lead-1", "stage": "pilot"}], []
    )
    assert report["leads"][0]["learning_label"] == "positive"
    assert report["leads"][0]["recommendation_stage"] == "follow_up_review"


@pytest.mark.parametrize(
    ("task_result", "expected"),
    [
        ("pozitív: pilot elfogadva", "positive"),
        ("negatív: nem megfelelő az illeszkedés", "negative"),
    ],
)
def test_explicit_measurement_refines_earlier_responded_stage(task_result, expected):
    report = build_crm_outcome_learning_report(
        [_lead("lead-1")],
        [_task("lead-1", task_result)],
        [{"lead_id": "lead-1", "stage": "responded"}],
        [],
    )
    assert report["leads"][0]["learning_label"] == expected
    assert report["counts"]["engagement"] == 0


def test_terminal_outcome_timestamp_is_recorded_for_point_in_time_benchmark():
    event = {
        "lead_id": "lead-1", "event_type": "stage_changed",
        "to_stage": "customer", "created_at": "2026-12-01T11:00:00Z",
    }
    report = build_crm_outcome_learning_report(
        [_lead("lead-1")], [], [], [event]
    )
    assert report["leads"][0]["learning_label"] == "positive"
    assert report["leads"][0]["outcome_at"] == "2026-12-01T11:00:00Z"


def test_completed_outcome_measurement_timestamp_is_recorded():
    task = _task("lead-1", "pozitív: pilot elfogadva")
    report = build_crm_outcome_learning_report([_lead("lead-1")], [task], [], [])
    assert report["leads"][0]["outcome_at"] == task["completed_at"]


def test_current_terminal_lifecycle_state_supplies_outcome_timestamp():
    report = build_crm_outcome_learning_report(
        [_lead("lead-1")], [],
        [{"lead_id": "lead-1", "stage": "customer", "updated_at": "2026-12-01T12:00:00Z"}],
        [],
    )
    assert report["leads"][0]["learning_label"] == "positive"
    assert report["leads"][0]["outcome_at"] == "2026-12-01T12:00:00Z"
