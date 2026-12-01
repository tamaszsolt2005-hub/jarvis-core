from copy import deepcopy

import pytest

from human_decision_benchmark import (
    attach_lead_review_predictions_to_outcomes,
    build_human_decision_benchmark,
)

def _event(event_id, decision, score, *, captured="2026-11-01T10:00:00Z", reviewed="2026-11-02T10:00:00Z"):
    return {
        "id": event_id,
        "source": "lead_review",
        "event_type": decision,
        "reviewed_at": reviewed,
        "prediction_snapshot": {
            "score": score * 100,
            "score_scale": "0_to_100",
            "score_kind": "business_fit_score",
            "probability": score,
            "captured_at": captured,
        },
    }


def test_human_decision_metrics_confusion_and_calibration():
    events = [
        _event("1", "approved", 0.9),
        _event("2", "approved", 0.8),
        _event("3", "rejected", 0.2),
        _event("4", "rejected", 0.1),
    ]
    report = build_human_decision_benchmark(events, min_sample_size=4)
    metrics = report["human_decision_by_source"]["lead_review:business_fit_score"]
    assert metrics["sample_count"] == 4
    assert metrics["roc_auc"] == 1.0
    assert metrics["confusion_matrix"] == {"tp": 2, "fp": 0, "tn": 2, "fn": 0}
    assert metrics["precision"] == metrics["recall"] == metrics["specificity"] == metrics["f1"] == 1.0
    assert metrics["brier_score"] == pytest.approx(0.025)
    assert metrics["calibration_eligible_for_interpretation"] is True


def test_current_scores_are_never_used_without_explicit_predecision_snapshot():
    events = [{
        "id": "review-1", "event_type": "approved",
        "reviewed_at": "2026-11-02T10:00:00Z", "current_score": 99,
    }]
    report = build_human_decision_benchmark(events)
    assert report["human_decision"]["sample_count"] == 0
    assert report["excluded"]["missing_prediction_snapshot"] == 1


def test_prediction_created_after_decision_is_excluded():
    report = build_human_decision_benchmark([
        _event("late", "approved", 0.99, captured="2026-11-03T10:00:00Z")
    ])
    assert report["human_decision"]["sample_count"] == 0
    assert report["excluded"]["prediction_not_predecision"] == 1


def test_naive_or_missing_timestamps_are_excluded():
    report = build_human_decision_benchmark([
        _event("naive", "approved", 0.9, captured="2026-11-01T10:00:00"),
        _event("missing", "rejected", 0.1, captured=""),
    ])
    assert report["human_decision"]["sample_count"] == 0
    assert report["excluded"]["prediction_not_predecision"] == 2


def test_later_outcomes_skip_no_response_unknown_and_conflicting_rows():
    outcomes = [
        {"lead_id": "positive", "learning_label": "positive",
         "outcome_at": "2026-11-02T10:00:00Z",
         "prediction_snapshot": {"score": 90, "score_scale": "0_to_100",
                                 "probability": 0.9, "captured_at": "2026-11-01T10:00:00Z"}},
        {"lead_id": "negative", "learning_label": "negative",
         "outcome_at": "2026-11-02T10:00:00Z",
         "prediction_snapshot": {"score": 10, "score_scale": "0_to_100",
                                 "probability": 0.1, "captured_at": "2026-11-01T10:00:00Z"}},
        {"lead_id": "no-response", "learning_label": "no_response"},
        {"lead_id": "conflict", "learning_label": "conflict", "conflicting_signals": True},
        {"lead_id": "unknown", "learning_label": "unknown"},
    ]
    report = build_human_decision_benchmark([], outcomes, min_sample_size=2)
    assert report["later_business_outcome"]["sample_count"] == 2
    assert report["later_business_outcome"]["ranking_eligible_for_interpretation"] is True
    assert report["excluded"]["no_response"] == 1
    assert report["excluded"]["conflicting_outcome"] == 1
    assert report["excluded"]["unknown_outcome"] == 1


def test_duplicate_review_event_is_not_double_counted():
    event = _event("same", "approved", 0.9)
    report = build_human_decision_benchmark([event, deepcopy(event)])
    assert report["human_decision"]["sample_count"] == 1
    assert report["excluded"]["duplicate_event"] == 1


def test_small_or_single_class_samples_are_not_eligible_for_interpretation():
    events = [_event("1", "approved", 0.9), _event("2", "approved", 0.8)]
    report = build_human_decision_benchmark(events, min_sample_size=2)
    assert report["human_decision"]["sample_count"] == 2
    assert report["human_decision_by_source"]["lead_review:business_fit_score"]["ranking_eligible_for_interpretation"] is False
    assert report["human_decision_by_source"]["lead_review:business_fit_score"]["limitations"]


def test_report_is_read_only_and_validates_parameters():
    events = [_event("1", "approved", 0.9)]
    before = deepcopy(events)
    report = build_human_decision_benchmark(events)
    assert events == before
    assert report["read_only"] is True
    assert report["automatic_model_training"] is False
    assert report["automatic_score_updates"] is False
    with pytest.raises(ValueError, match="min_sample_size"):
        build_human_decision_benchmark([], min_sample_size=1)
    with pytest.raises(ValueError, match="threshold"):
        build_human_decision_benchmark([], threshold=1)


def test_uncalibrated_model_score_is_ranking_only_not_probability():
    events = [
        {"id": "prob", "source": "lead_review", "event_type": "approved", "reviewed_at": "2026-11-02T10:00:00Z",
         "prediction_snapshot": {"score": 80, "score_scale": "0_to_100", "score_kind": "business_fit_score",
                                 "probability": 0.8, "captured_at": "2026-11-01T10:00:00Z"}},
        {"id": "score", "source": "lead_review", "event_type": "rejected", "reviewed_at": "2026-11-02T10:00:00Z",
         "prediction_snapshot": {"score": 20, "score_scale": "0_to_100",
                                 "score_kind": "business_fit_score", "captured_at": "2026-11-01T10:00:00Z"}},
    ]
    report = build_human_decision_benchmark(events)
    metrics = report["human_decision_by_source"]["lead_review:business_fit_score"]
    assert metrics["sample_count"] == 2
    assert metrics["roc_auc"] == 1.0
    assert metrics["probability_sample_count"] == 1
    assert metrics["confusion_matrix"] == {"tp": 1, "fp": 0, "tn": 0, "fn": 0}
    assert metrics["brier_score"] == pytest.approx(0.04)
    assert metrics["calibration_eligible_for_interpretation"] is False


def test_later_crm_outcome_uses_latest_lead_snapshot_before_outcome():
    reviews = [
        {"source": "lead_review", "lead_id": "lead-1", "event_type": "approved",
         "prediction_snapshot": {"score": 65, "score_scale": "0_to_100",
                                 "captured_at": "2026-11-01T10:00:00Z"}},
        {"source": "lead_review", "lead_id": "lead-1", "event_type": "approved",
         "prediction_snapshot": {"score": 90, "score_scale": "0_to_100",
                                 "captured_at": "2026-11-03T10:00:00Z"}},
        {"source": "lead_review", "lead_id": "lead-1", "event_type": "approved",
         "prediction_snapshot": {"score": 99, "score_scale": "0_to_100",
                                 "captured_at": "2026-11-06T10:00:00Z"}},
    ]
    outcomes = [{"lead_id": "lead-1", "learning_label": "positive",
                 "outcome_at": "2026-11-04T10:00:00Z"}]
    enriched = attach_lead_review_predictions_to_outcomes(outcomes, reviews)
    assert enriched[0]["prediction_snapshot"]["score"] == 90
    report = build_human_decision_benchmark([], enriched)
    assert report["later_business_outcome"]["sample_count"] == 1
    assert report["later_business_outcome"]["mean_positive_score"] == 0.9


def test_later_crm_outcome_never_uses_snapshot_captured_after_outcome():
    reviews = [
        {"source": "lead_review", "lead_id": "lead-1", "event_type": "approved",
         "prediction_snapshot": {"score": 95, "score_scale": "0_to_100",
                                 "captured_at": "2026-11-06T10:00:00Z"}},
    ]
    outcomes = [{"lead_id": "lead-1", "learning_label": "negative",
                 "outcome_at": "2026-11-04T10:00:00Z"}]
    enriched = attach_lead_review_predictions_to_outcomes(outcomes, reviews)
    assert "prediction_snapshot" not in enriched[0]
    report = build_human_decision_benchmark([], enriched)
    assert report["later_business_outcome"]["sample_count"] == 0
    assert report["excluded"]["missing_prediction_snapshot"] == 1


def test_different_review_score_families_are_not_pooled():
    events = [
        _event("lead", "approved", 0.9),
        {**_event("pattern", "validated", 0.1), "source": "market_pattern_review", "prediction_snapshot": {**_event("pattern", "validated", 0.1)["prediction_snapshot"], "score_kind": "pattern_confidence"}},
    ]
    report = build_human_decision_benchmark(events)
    assert report["human_decision"]["metrics_pooled"] is False
    assert set(report["human_decision_by_source"]) == {"lead_review:business_fit_score", "market_pattern_review:pattern_confidence"}
