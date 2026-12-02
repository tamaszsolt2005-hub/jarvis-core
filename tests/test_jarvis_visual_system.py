"""Regression tests for the unified JARVIS UI system."""
from pathlib import Path
import re


ROOT = Path(__file__).resolve().parents[1]


def _visual_css() -> str:
    source = (ROOT / "jarvis_visual_system.py").read_text(encoding="utf-8")
    match = re.search(r'_CSS = r"""([\\s\\S]*?)"""', source)
    assert match, "The shared CSS block must be a valid Python string."
    return match.group(1)


def test_all_home_and_analytics_components_have_real_css_rules():
    css = _visual_css()
    for component in (
        "jarvis-home-stage-copy",
        "jarvis-home-activity-main",
        "jarvis-home-activity-mark",
        "jarvis-evidence-label",
        "jarvis-kpi-top",
        "jarvis-kpi-icon",
        "jarvis-kpi-spark",
        "jarvis-panel-title",
    ):
        assert f".{component}" in css


def test_visual_system_keeps_mobile_and_reduced_motion_support():
    css = _visual_css()
    assert "@media(max-width:760px)" in css
    assert "@media(prefers-reduced-motion:reduce)" in css


def test_sidebar_navigation_is_grouped_without_removing_existing_routes():
    source = (ROOT / "dashboard.py").read_text(encoding="utf-8")
    for group in ("MUNKATERÜLET", "ÜGYFÉLKEZELÉS", "FELÜGYELET ÉS ELEMZÉS", "ADMINISZTRÁCIÓ"):
        assert f'render_nav_label("{group}")' in source
    for route_key in (
        "jarvis_nav_chat", "jarvis_nav_leads", "jarvis_nav_email_center",
        "jarvis_nav_customers", "jarvis_nav_tasks", "jarvis_nav_analytics",
        "jarvis_nav_research", "jarvis_nav_research_ops",
        "jarvis_nav_system_control", "jarvis_nav_opportunities",
        "jarvis_nav_audit", "jarvis_nav_settings",
    ):
        assert route_key in source


def test_non_chat_pages_use_one_shared_chat_composer_helper():
    source = (ROOT / "dashboard.py").read_text(encoding="utf-8")
    assert '<style>[data-testid="stBottom"]' not in source
    assert source.count("hide_chat_composer()") == 11


def test_secondary_pages_share_the_standard_page_header():
    for path in (
        "company_research_ops_dashboard.py",
        "system_control_dashboard.py",
        "lead_customer_dashboard.py",
        "lead_email_dashboard.py",
        "lead_review_dashboard.py",
        "data_quality_guardian.py",
        "jarvis_analytics.py",
    ):
        source = (ROOT / path).read_text(encoding="utf-8")
        assert "render_page_header(" in source, path
