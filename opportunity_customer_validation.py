"""Validation domain rules for first-party Opportunity customer evidence.

This module is deliberately independent of Supabase and external providers.
Persistence and authorization remain enforced by the database layer.
"""
from __future__ import annotations

from datetime import date
from decimal import Decimal, InvalidOperation
from typing import Any, Mapping

WTP_TIERS = {"W0", "W1", "W2", "W3", "W4", "W5"}
BUDGET_STATUSES = {"unknown", "none", "planned", "approved"}
BILLING_PERIODS = {"one_time", "monthly", "quarterly", "annual"}
CONSENT_STATUSES = {"notes_only", "explicit_recording", "not_required"}
PILOT_COMMERCIAL_TYPES = {"free", "paid"}


class CustomerValidationError(ValueError):
    """Raised when a customer-validation record is incomplete or inconsistent."""


def _required_text(payload: Mapping[str, Any], key: str, *, maximum: int = 4000) -> str:
    value = payload.get(key)
    if not isinstance(value, str):
        raise CustomerValidationError(f"{key}_required")
    normalized = value.strip()
    if not normalized:
        raise CustomerValidationError(f"{key}_required")
    if len(normalized) > maximum:
        raise CustomerValidationError(f"{key}_too_long")
    return normalized


def _optional_text(payload: Mapping[str, Any], key: str, *, maximum: int = 4000) -> str:
    value = payload.get(key)
    if value is None:
        return ""
    if not isinstance(value, str):
        raise CustomerValidationError(f"{key}_must_be_text")
    normalized = value.strip()
    if len(normalized) > maximum:
        raise CustomerValidationError(f"{key}_too_long")
    return normalized


def _iso_date(payload: Mapping[str, Any], key: str) -> date:
    raw = _required_text(payload, key, maximum=32)
    try:
        parsed = date.fromisoformat(raw)
    except ValueError as exc:
        raise CustomerValidationError(f"{key}_must_be_iso_date") from exc
    if parsed.isoformat() != raw:
        raise CustomerValidationError(f"{key}_must_be_iso_date")
    return parsed


def _positive_amount(payload: Mapping[str, Any], key: str = "amount") -> Decimal:
    try:
        amount = Decimal(str(payload.get(key, "")))
    except (InvalidOperation, ValueError):
        raise CustomerValidationError(f"{key}_must_be_positive_number") from None
    if not amount.is_finite() or amount <= 0 or amount > Decimal("1000000000000"):
        raise CustomerValidationError(f"{key}_must_be_positive_number")
    rounded = amount.quantize(Decimal("0.01"))
    if rounded <= 0:
        raise CustomerValidationError(f"{key}_must_be_positive_number")
    return rounded


def validate_customer_interview(payload: Mapping[str, Any]) -> dict[str, Any]:
    """Normalize a minimal, anonymized problem-interview record."""
    normalized = {
        "validation_cycle_id": _required_text(payload, "validation_cycle_id", maximum=80),
        "company_id": _required_text(payload, "company_id", maximum=80),
        "occurred_on": _iso_date(payload, "occurred_on").isoformat(),
        "participant_role": _required_text(payload, "participant_role", maximum=120),
        "problem_summary": _required_text(payload, "problem_summary", maximum=1200),
        "recent_example": _required_text(payload, "recent_example", maximum=2400),
        "frequency": _required_text(payload, "frequency", maximum=240),
        "impact_summary": _required_text(payload, "impact_summary", maximum=1200),
        "workaround": _required_text(payload, "workaround", maximum=1200),
        "contradicting_evidence": _optional_text(payload, "contradicting_evidence", maximum=1200),
    }
    consent = str(payload.get("consent_status") or "").strip()
    if consent not in CONSENT_STATUSES:
        raise CustomerValidationError("consent_status_invalid")
    recording_stored = payload.get("recording_stored", False)
    if not isinstance(recording_stored, bool):
        raise CustomerValidationError("recording_stored_must_be_boolean")
    if recording_stored and consent != "explicit_recording":
        raise CustomerValidationError("recording_requires_explicit_consent")
    normalized["consent_status"] = consent
    normalized["recording_stored"] = recording_stored
    return normalized


def validate_commercial_signal(payload: Mapping[str, Any]) -> dict[str, Any]:
    """Validate WTP claims against the evidence required by their tier."""
    tier = str(payload.get("wtp_tier") or "").strip().upper()
    if tier not in WTP_TIERS:
        raise CustomerValidationError("wtp_tier_invalid")
    normalized: dict[str, Any] = {
        "validation_cycle_id": _required_text(payload, "validation_cycle_id", maximum=80),
        "company_id": _required_text(payload, "company_id", maximum=80),
        "offer_description": _required_text(payload, "offer_description", maximum=1200),
        "wtp_tier": tier,
        "budget_status": str(payload.get("budget_status") or "unknown").strip(),
        "evidence_summary": _required_text(payload, "evidence_summary", maximum=1600),
        "written_evidence_ref": _optional_text(payload, "written_evidence_ref", maximum=500),
        "payment_reference": _optional_text(payload, "payment_reference", maximum=500),
        "procurement_step": _optional_text(payload, "procurement_step", maximum=500),
    }
    if normalized["budget_status"] not in BUDGET_STATUSES:
        raise CustomerValidationError("budget_status_invalid")
    if tier in {"W2", "W3", "W4", "W5"}:
        normalized["amount"] = str(_positive_amount(payload))
        currency = str(payload.get("currency") or "").strip().upper()
        if len(currency) != 3 or not currency.isalpha() or not currency.isascii():
            raise CustomerValidationError("currency_must_be_iso_4217_code")
        normalized["currency"] = currency
        period = str(payload.get("billing_period") or "").strip()
        if period not in BILLING_PERIODS:
            raise CustomerValidationError("billing_period_invalid")
        normalized["billing_period"] = period
    if tier == "W2" and payload.get("price_reaction") not in {"positive", "negative", "conditional"}:
        raise CustomerValidationError("price_reaction_required")
    if tier == "W3":
        if normalized["budget_status"] not in {"planned", "approved"}:
            raise CustomerValidationError("w3_requires_budget_signal")
        if not normalized["procurement_step"]:
            raise CustomerValidationError("w3_requires_procurement_step")
    if tier == "W4" and not normalized["written_evidence_ref"]:
        raise CustomerValidationError("w4_requires_written_intent_evidence")
    if tier == "W5":
        if not normalized["payment_reference"]:
            raise CustomerValidationError("w5_requires_payment_evidence")
        if not normalized["written_evidence_ref"]:
            raise CustomerValidationError("w5_requires_order_or_contract_evidence")
    return normalized


def evaluate_pilot_gate(payload: Mapping[str, Any]) -> dict[str, Any]:
    """Return blockers; a pilot is ready only after both parties approve."""
    blockers: list[str] = []
    required = (
        "validation_cycle_id", "company_id", "scope", "exclusions",
        "customer_owner_role", "stop_conditions",
    )
    for key in required:
        try:
            _required_text(payload, key, maximum=2400)
        except CustomerValidationError:
            blockers.append(f"{key}_required")

    kpis = payload.get("kpis")
    if not isinstance(kpis, list) or not 1 <= len(kpis) <= 3:
        blockers.append("pilot_requires_one_to_three_kpis")
    else:
        for index, item in enumerate(kpis):
            if not isinstance(item, Mapping):
                blockers.append(f"kpi_{index}_invalid")
                continue
            for key in ("name", "baseline", "target", "measurement_method"):
                if not str(item.get(key) or "").strip():
                    blockers.append(f"kpi_{index}_{key}_required")

    try:
        start = _iso_date(payload, "starts_on")
        end = _iso_date(payload, "ends_on")
        if end <= start:
            blockers.append("pilot_end_must_follow_start")
    except CustomerValidationError:
        blockers.append("pilot_dates_required")

    commercial = str(payload.get("commercial_type") or "").strip()
    if commercial not in PILOT_COMMERCIAL_TYPES:
        blockers.append("commercial_type_invalid")
    elif commercial == "paid":
        try:
            _positive_amount(payload, "amount")
            currency = str(payload.get("currency") or "").strip().upper()
            if len(currency) != 3 or not currency.isascii() or not currency.isalpha():
                raise CustomerValidationError("currency_invalid")
        except CustomerValidationError:
            blockers.append("paid_pilot_requires_amount_and_currency")

    if payload.get("internal_approved") is not True:
        blockers.append("internal_approval_required")
    if payload.get("customer_approved") is not True:
        blockers.append("customer_written_approval_required")

    return {"ready": not blockers, "blockers": sorted(set(blockers))}
