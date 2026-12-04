"""Regression tests for the unified JARVIS UI system."""
from pathlib import Path
import re


ROOT = Path(__file__).resolve().parents[1]


def _visual_css() -> str:
    source = (ROOT / "jarvis_visual_system.py").read_text(encoding="utf-8")
    match = re.search(r'_CSS = r"""([\s\S]*?)"""', source)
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
    assert '[data-testid="stToolbar"]{visibility:visible!important;height:auto!important;display:flex!important;}' in css
    assert '[data-testid="stAppDeployButton"]{display:none!important}' in css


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



def test_shared_page_helpers_support_streamlit_doubles():
    from jarvis_visual_system import (
        hide_chat_composer,
        render_empty_state,
        render_page_header,
        render_workspace_eyebrow,
        status_pill,
    )

    class FakeStreamlit:
        def __init__(self):
            self.markdowns = []
            self.titles = []
            self.captions = []

        def markdown(self, value, **_kwargs):
            self.markdowns.append(value)

        def title(self, value):
            self.titles.append(value)

        def caption(self, value):
            self.captions.append(value)

    ui = FakeStreamlit()
    render_workspace_eyebrow("Business intelligence", ui)
    render_workspace_eyebrow("COMPANY INTELLIGENCE / RESEARCH", ui)
    render_page_header("Kutatás", "Forrásolt céges áttekintés", "CRM", ui)
    render_empty_state("Nincs adat", "Még nem készült mentés.", ui)
    hide_chat_composer(ui)

    assert "Business intelligence" in ui.markdowns[0]
    assert "Company Intelligence / Research" in ui.markdowns[1]
    assert ui.titles == ["Kutatás"]
    assert ui.captions == ["Forrásolt céges áttekintés"]
    assert "Nincs adat" in ui.markdowns[3]
    assert "stBottom" in ui.markdowns[4]


def test_shared_page_header_falls_back_when_streamlit_double_has_no_title_or_caption():
    from jarvis_visual_system import render_page_header

    class MinimalStreamlit:
        def __init__(self):
            self.markdowns = []

        def markdown(self, value, **_kwargs):
            self.markdowns.append(value)

    ui = MinimalStreamlit()
    render_page_header("Áttekintés", "Rövid leírás", streamlit_api=ui)

    assert ui.markdowns == ["### Áttekintés", "Rövid leírás"]


def test_status_pill_restricts_tones_and_escapes_untrusted_text():
    from jarvis_visual_system import status_pill

    pill = status_pill("<script>alert(1)</script>", tone="unexpected")
    assert 'class="jarvis-pill info"' in pill
    assert "<script>" not in pill
    assert "&lt;script&gt;" in pill

def test_analytics_kpi_cards_use_a_responsive_minimum_width_grid():
    css = _visual_css()
    analytics = (ROOT / "jarvis_analytics.py").read_text(encoding="utf-8")
    assert ".jarvis-kpi-grid" in css
    assert "repeat(auto-fit,minmax(min(100%,180px),1fr))" in css
    assert '<div class="jarvis-kpi-grid">' in analytics
    assert "st.columns(5)" not in analytics

def test_summary_metric_cards_are_responsive_and_escape_untrusted_values():
    from jarvis_visual_system import render_summary_metrics

    class FakeStreamlit:
        def __init__(self):
            self.markdowns = []

        def markdown(self, value, **_kwargs):
            self.markdowns.append(value)

    ui = FakeStreamlit()
    render_summary_metrics([
        ("Várakozik", 12),
        ("Ügyfél", "<script>alert(1)</script>"),
    ], streamlit_api=ui)

    assert len(ui.markdowns) == 1
    assert ui.markdowns[0].count('class="jarvis-summary-metric"') == 2
    assert "<script>" not in ui.markdowns[0]
    assert "&lt;script&gt;" in ui.markdowns[0]
    assert "grid" in ui.markdowns[0]


def test_five_metric_workspaces_use_the_shared_responsive_summary_grid():
    for path in (
        "dashboard.py",
        "jarvis_home_dashboard.py",
        "company_research_ops_dashboard.py",
        "system_control_dashboard.py",
        "lead_review_dashboard.py",
        "lead_customer_dashboard.py",
        "lead_email_dashboard.py",
        "data_quality_guardian.py",
    ):
        source = (ROOT / path).read_text(encoding="utf-8")
        assert "render_summary_metrics(" in source, path
        assert "st.columns(5)" not in source, path

    css = _visual_css()
    assert ".jarvis-summary-grid" in css
    assert "repeat(auto-fit,minmax(min(100%,180px),1fr))" in css

def test_home_dashboard_uses_breakpoint_aware_process_grid_and_two_column_module_cards():
    home = (ROOT / "jarvis_home_dashboard.py").read_text(encoding="utf-8")
    css = _visual_css()
    assert "column_count = 2" in home
    assert '<div class="jarvis-home-stage-grid">' in home
    assert ".jarvis-home-stage-grid{display:grid" in css
    assert "@media(max-width:1100px){.jarvis-home-stage-grid{grid-template-columns:repeat(2,minmax(0,1fr))}}" in css
    assert "@media(max-width:480px){.jarvis-home-stage-grid{grid-template-columns:minmax(0,1fr)}}" in css
    assert "min_card_width=165" in home
    assert ".jarvis-summary-grid-compact" in css

def test_all_ui_html_classes_have_a_shared_css_rule():
    ui_files = (
        "dashboard.py",
        "jarvis_home_dashboard.py",
        "company_research_ops_dashboard.py",
        "system_control_dashboard.py",
        "lead_review_dashboard.py",
        "lead_customer_dashboard.py",
        "lead_email_dashboard.py",
        "data_quality_guardian.py",
        "jarvis_analytics.py",
    )
    css_classes = set(re.findall(r"\.([a-zA-Z_][\w-]*)", _visual_css()))
    missing = {}
    for path in ui_files:
        source = (ROOT / path).read_text(encoding="utf-8")
        classes = {
            token
            for raw in re.findall(r'class=["\']([^"\']+)["\']', source)
            for token in raw.split()
            if re.fullmatch(r"[a-zA-Z_][\w-]*", token)
        }
        absent = sorted(classes - css_classes)
        if absent:
            missing[path] = absent
    assert not missing, f"UI classes missing from shared CSS: {missing}"



def test_theme_injection_supports_light_and_dark_session_preferences(monkeypatch):
    import jarvis_visual_system
    from jarvis_visual_system import inject_jarvis_visual_system

    class FakeStreamlit:
        def __init__(self, theme):
            self.session_state = {"jarvis_theme": theme}
            self.markdowns = []

        def markdown(self, value, **_kwargs):
            self.markdowns.append(value)

    dark = FakeStreamlit("dark")
    monkeypatch.setattr(jarvis_visual_system, "st", dark)
    inject_jarvis_visual_system()
    assert "--j-fact:#5bb8ff" in dark.markdowns[0]

    light = FakeStreamlit("light")
    monkeypatch.setattr(jarvis_visual_system, "st", light)
    inject_jarvis_visual_system()
    assert "color-scheme:light" in light.markdowns[0]
    assert "--j-bg:#f5f7fa" in light.markdowns[0]


def test_evidence_visual_language_distinguishes_fact_hypothesis_and_ai():
    css = _visual_css()
    for evidence_kind in ("fact", "hypothesis", "ai"):
        assert f'data-evidence-kind="{evidence_kind}"' in css
    assert "border-left:3px dashed var(--j-hypothesis)" in css
