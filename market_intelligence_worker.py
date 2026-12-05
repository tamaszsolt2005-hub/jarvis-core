"""Fail-closed scheduled entrypoint for public RSS market intelligence."""
from __future__ import annotations

import json
import os


def run_once() -> dict[str, object]:
    from automation_control import is_automation_enabled
    from jarvis_common import get_service_supabase
    from market_external_intelligence import run_market_intelligence_cycle

    if not os.environ.get("SUPABASE_SERVICE_ROLE_KEY", "").strip():
        raise RuntimeError("SUPABASE_SERVICE_ROLE_KEY is required; refusing a public-key fallback.")
    db = get_service_supabase()
    if not is_automation_enabled(db, "market_intelligence_watch"):
        return {"status": "disabled", "reason": "database_automation_switch_off"}
    return run_market_intelligence_cycle(db)


def main() -> int:
    try:
        result = run_once()
    except Exception as exc:
        # Keep URLs, payloads, and credentials out of operational logs.
        print(json.dumps({"status": "error", "error_type": type(exc).__name__}, ensure_ascii=False))
        return 1
    print(json.dumps(result, ensure_ascii=False))
    return 0 if result.get("status") in {"succeeded", "partial", "disabled"} else 1


if __name__ == "__main__":
    raise SystemExit(main())
