"""Database-backed switches shared by the JARVIS UI and GitHub Actions."""
from __future__ import annotations

import argparse
import os
from typing import Any

from jarvis_common import get_service_supabase

AUTOMATION_KEYS = frozenset({
    "company_research_schedule",
    "email_inbox_monitor",
    "daily_briefing",
    "proactive_monitor",
    "global_lead_research",
    "market_intelligence_watch",
})


def load_automation_controls_state(db: Any) -> dict[str, Any]:
    """Read switch state through the authenticated user RPC."""
    if db is None or not callable(getattr(db, "rpc", None)):
        raise ValueError("An authenticated Supabase client is required.")
    response = db.rpc("jarvis_automation_controls_state", {}).execute()
    data = getattr(response, "data", None)
    if isinstance(data, dict) and isinstance(data.get("automations"), dict):
        return {**data["automations"], "recent_events": data.get("recent_events", [])}
    if isinstance(data, list) and len(data) == 1 and isinstance(data[0], dict):
        payload = data[0]
        controls = payload.get("automations")
        if isinstance(controls, dict):
            return {**controls, "recent_events": payload.get("recent_events", [])}
    raise RuntimeError("Automation control RPC returned an unexpected response shape.")


def set_automation_controls(
    db: Any, controls: dict[str, bool], *, note: str
) -> dict[str, Any]:
    """Atomically update one or more allow-listed switches with an audit reason."""
    if db is None or not callable(getattr(db, "rpc", None)):
        raise ValueError("An authenticated Supabase client is required.")
    if not isinstance(controls, dict) or not controls:
        raise ValueError("At least one automation switch must be supplied.")
    if len(controls) > len(AUTOMATION_KEYS):
        raise ValueError("Too many automation switches supplied.")
    for key, enabled in controls.items():
        if key not in AUTOMATION_KEYS or not isinstance(enabled, bool):
            raise ValueError("Unknown automation switch or invalid boolean value.")
    normalized_note = str(note or "").strip()
    if not 5 <= len(normalized_note) <= 500:
        raise ValueError("A 5–500 character audit reason is required.")
    response = db.rpc(
        "jarvis_automation_controls_set",
        {"p_controls": controls, "p_note": normalized_note},
    ).execute()
    data = getattr(response, "data", None)
    if isinstance(data, dict) and isinstance(data.get("automations"), dict):
        return data["automations"]
    if isinstance(data, list) and len(data) == 1 and isinstance(data[0], dict):
        result = data[0].get("automations")
        if isinstance(result, dict):
            return result
    raise RuntimeError("Automation control update returned an unexpected response shape.")


def is_automation_enabled(db: Any, automation_key: str) -> bool:
    """Read one switch with service_role; missing/malformed rows fail closed."""
    if automation_key not in AUTOMATION_KEYS:
        raise ValueError("Unknown JARVIS automation key.")
    response = (
        db.table("jarvis_automation_controls")
        .select("enabled")
        .eq("automation_key", automation_key)
        .limit(1)
        .execute()
    )
    rows = getattr(response, "data", None)
    if not isinstance(rows, list) or len(rows) != 1 or not isinstance(rows[0], dict):
        return False
    return rows[0].get("enabled") is True


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Check a database-backed JARVIS automation switch.")
    parser.add_argument("automation_key", choices=sorted(AUTOMATION_KEYS))
    args = parser.parse_args(argv)

    # Database/authentication errors intentionally fail the workflow step. A
    # disabled or missing row is a clean skip; a failed DB read never runs work.
    if not os.environ.get("SUPABASE_SERVICE_ROLE_KEY", "").strip():
        raise RuntimeError("SUPABASE_SERVICE_ROLE_KEY is required for the automation gate; refusing a public-key fallback.")
    db = get_service_supabase()
    enabled = is_automation_enabled(db, args.automation_key)
    output = f"enabled={'true' if enabled else 'false'}"
    output_path = os.environ.get("GITHUB_OUTPUT")
    if output_path:
        with open(output_path, "a", encoding="utf-8") as handle:
            handle.write(output + "\n")
    else:
        print(output)
    if not enabled:
        print(f"::notice::JARVIS automation '{args.automation_key}' is disabled in the database; skipping.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
