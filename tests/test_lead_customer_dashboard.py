import pytest

from datetime import date

from lead_customer_dashboard import _is_overdue, _parse_due_date


def test_crm_due_date_accepts_iso_date_and_optional_empty_value():
    assert _parse_due_date("2026-12-01") == "2026-12-01"
    assert _parse_due_date("") is None


@pytest.mark.parametrize("value", ["tomorrow", "2026-13-01", "2026-02-30", "20261201"])
def test_crm_due_date_rejects_invalid_date(value):
    with pytest.raises(ValueError, match="YYYY-MM-DD"):
        _parse_due_date(value)



def test_crm_overdue_follow_up_requires_action_and_past_due_date():
    today = date(2026, 11, 28)
    assert _is_overdue(
        {"next_action": "Call customer", "next_action_due": "2026-11-27"},
        today=today,
    )
    assert not _is_overdue(
        {"next_action": "Call customer", "next_action_due": "2026-11-28"},
        today=today,
    )
    assert not _is_overdue(
        {"next_action": "", "next_action_due": "2026-11-27"},
        today=today,
    )
    assert not _is_overdue(
        {"next_action": "Call customer", "next_action_due": "not-a-date"},
        today=today,
    )

@pytest.mark.parametrize(
    "due_value",
    ["2026-11-27garbage", "2026-11-27T00:00:00Z", "20261127", "2026-02-30"],
)
def test_crm_overdue_follow_up_rejects_noncanonical_or_invalid_dates(due_value):
    today = date(2026, 11, 28)
    assert not _is_overdue(
        {"next_action": "Call customer", "next_action_due": due_value},
        today=today,
    )



def test_crm_owner_assignment_migration_is_roleless_authenticated_and_audited():
    from pathlib import Path

    migration = Path(
        "supabase/migrations/20261203140000_remove_jarvis_application_roles.sql"
    ).read_text(encoding="utf-8")
    assert "CREATE FUNCTION public.list_crm_assignable_users()" in migration
    assert "RETURNS TABLE(user_id uuid, email text, display_name text)" in migration
    assert "crm_user_directory_requires_authenticated_user" in migration
    assert "requires_admin_or_operator" in migration
    assert "requires_authenticated_user" in migration
    assignable_rpc = migration.split("CREATE FUNCTION public.list_crm_assignable_users()", 1)[1].split("$function$;", 1)[0]
    assert "raw_app_meta_data" not in assignable_rpc
    assert "owner_assigned" in Path(
        "supabase/migrations/20261128120000_crm_owner_assignment.sql"
    ).read_text(encoding="utf-8")


@pytest.mark.parametrize(
    ("state", "selected_owner", "expected"),
    [
        ({"assigned_to": "operator-1"}, "all", True),
        ({"assigned_to": "operator-1"}, "operator-1", True),
        ({"assigned_to": "operator-1"}, "operator-2", False),
        ({}, "unassigned", True),
        ({"assigned_to": None}, "unassigned", True),
        ({"assigned_to": "operator-1"}, "unassigned", False),
    ],
)
def test_crm_owner_filter_matches_assigned_and_unassigned_records(state, selected_owner, expected):
    from lead_customer_dashboard import _matches_owner_filter

    assert _matches_owner_filter(state, selected_owner) is expected


def test_crm_inbound_reply_is_a_structured_lifecycle_event_and_advances_responded_stage():
    from pathlib import Path

    migration = Path(
        "supabase/migrations/20261128130000_crm_inbound_reply_events.sql"
    ).read_text(encoding="utf-8")
    assert "record_crm_inbound_reply" in migration
    assert "source_message_id" in migration
    assert "inbound_reply_recorded" in migration
    assert "GRANT EXECUTE ON FUNCTION public.record_crm_inbound_reply" in migration
    assert "TO service_role" in migration
    assert "TO authenticated" not in migration



def test_crm_conversion_funnel_uses_history_deduplicates_and_excludes_unapproved_leads():
    from lead_customer_dashboard import _build_crm_conversion_funnel

    approved = {"a", "b", "c", "d", "e"}
    lifecycle = [
        {"lead_id": "a", "stage": "contacted"},
        {"lead_id": "b", "stage": "responded"},
        {"lead_id": "c", "stage": "qualified"},
        {"lead_id": "d", "stage": "customer"},
        {"lead_id": "e", "stage": "lost"},
        {"lead_id": "not-approved", "stage": "customer"},
    ]
    events = [
        {"lead_id": "e", "event_type": "stage_changed", "from_stage": "pilot", "to_stage": "lost"},
        {"lead_id": "d", "event_type": "stage_changed", "from_stage": "pilot", "to_stage": "customer"},
        {"lead_id": "d", "event_type": "stage_changed", "from_stage": "pilot", "to_stage": "customer"},
        {"lead_id": "b", "event_type": "inbound_reply_recorded"},
        {"lead_id": "not-approved", "event_type": "stage_changed", "from_stage": "pilot", "to_stage": "customer"},
    ]

    rows = _build_crm_conversion_funnel(approved, lifecycle, events)
    by_stage = {row["Szakasz"]: row for row in rows}
    assert by_stage["Jóváhagyott"]["Elért leadek"] == 5
    assert by_stage["Kapcsolatfelvétel"]["Elért leadek"] == 5
    assert by_stage["Válaszolt"]["Elért leadek"] == 4
    assert by_stage["Minősített"]["Elért leadek"] == 3
    assert by_stage["Ajánlat"]["Elért leadek"] == 2
    assert by_stage["Pilot"]["Elért leadek"] == 2
    assert by_stage["Ügyfél"]["Elért leadek"] == 1
    assert by_stage["Elvesztett"]["Elért leadek"] == 1
    assert by_stage["Ügyfél"]["Konverzió az elfogadott leadekből (%)"] == 20.0


def test_crm_conversion_funnel_empty_input_is_safe():
    from lead_customer_dashboard import _build_crm_conversion_funnel

    rows = _build_crm_conversion_funnel(set(), [], [])
    assert all(row["Elért leadek"] == 0 for row in rows)
    assert all(row["Konverzió az elfogadott leadekből (%)"] == 0.0 for row in rows)
