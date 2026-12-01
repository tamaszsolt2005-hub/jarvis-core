"""GitHub Actions entry point for the daily proactive monitor and its technical snapshot."""
from __future__ import annotations

from automation_control import is_automation_enabled
from jarvis_common import get_service_supabase
from proactive_monitor import run_proactive_monitor


def main() -> None:
    """Run the monitor and print its report; failures remain non-zero for CI."""
    db = get_service_supabase()
    if not is_automation_enabled(db, "proactive_monitor"):
        print("Proaktív monitor kihagyva: az adatbázis-kapcsoló ki van kapcsolva.")
        return
    report = run_proactive_monitor(db)
    print(report, end="")


if __name__ == "__main__":
    main()
