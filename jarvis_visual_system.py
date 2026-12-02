"""Shared visual system for the JARVIS Streamlit workspace.

This module is presentation-only: it does not read data, call providers, or mutate state.
"""
from __future__ import annotations

from html import escape

import streamlit as st


def inject_jarvis_visual_system() -> None:
    """Apply one responsive, accessible visual language across every dashboard page."""
    st.markdown(
        r"""
        <style>
        :root {
          --j-bg:#07111f;
          --j-bg-raised:#0b192a;
          --j-surface:#0d1d30;
          --j-surface-2:#12263d;
          --j-surface-3:#172e49;
          --j-border:rgba(143,177,215,.18);
          --j-border-strong:rgba(75,166,255,.42);
          --j-text:#f2f6fc;
          --j-muted:#9aadc5;
          --j-muted-2:#7188a5;
          --j-blue:#55aaff;
          --j-cyan:#63d7e8;
          --j-teal:#55d5b0;
          --j-amber:#f0c078;
          --j-red:#f17f91;
          --j-radius:18px;
          color-scheme:dark;
        }

        html, body, [data-testid="stAppViewContainer"], [data-testid="stApp"],
        [data-testid="stMain"], [data-testid="stMainBlockContainer"] {
          background:var(--j-bg) !important;
          color:var(--j-text) !important;
          font-family:Inter, ui-sans-serif, system-ui, -apple-system, BlinkMacSystemFont, "Segoe UI", sans-serif !important;
          font-feature-settings:"ss01" on;
        }
        [data-testid="stAppViewContainer"] {
          background:
            radial-gradient(ellipse at 82% -8%,rgba(34,112,180,.20),transparent 34%),
            radial-gradient(ellipse at 0% 40%,rgba(13,71,112,.13),transparent 36%),
            linear-gradient(180deg,#07111f 0%,#081522 100%) !important;
        }
        [data-testid="stHeader"] { background:rgba(7,17,31,.82) !important; }
        [data-testid="stMainBlockContainer"] { max-width:1680px !important; }
        .block-container {
          max-width:1680px !important;
          padding:2rem clamp(20px,3.2vw,54px) 6.5rem !important;
        }
        [data-testid="stVerticalBlock"] { gap:.9rem; }
        [data-testid="stHorizontalBlock"] { gap:1rem; }
        [data-testid="stMarkdownContainer"] { color:var(--j-text); }
        [data-testid="stMarkdownContainer"] p,
        [data-testid="stMarkdownContainer"] li {
          color:#d5e0ee;
          line-height:1.68;
        }
        [data-testid="stCaptionContainer"] p {
          color:var(--j-muted) !important;
          font-size:.82rem !important;
          line-height:1.55 !important;
        }
        [data-testid="stHeading"] h1,
        [data-testid="stMarkdownContainer"] h1 {
          color:var(--j-text) !important;
          font-size:clamp(1.8rem,2.7vw,2.45rem) !important;
          font-weight:760 !important;
          letter-spacing:-.045em !important;
          line-height:1.12 !important;
        }
        [data-testid="stHeading"] h2,
        [data-testid="stMarkdownContainer"] h2 {
          color:#eaf2fc !important;
          font-size:clamp(1.3rem,2vw,1.7rem) !important;
          font-weight:720 !important;
          letter-spacing:-.03em !important;
        }
        [data-testid="stHeading"] h3,
        [data-testid="stMarkdownContainer"] h3 {
          color:#e5effb !important;
          font-size:1.1rem !important;
          font-weight:700 !important;
          letter-spacing:-.015em !important;
        }
        hr { border-color:var(--j-border) !important; }

        /* The sidebar remains the existing navigation surface. */
        [data-testid="stSidebar"] {
          background:linear-gradient(180deg,#0a192a 0%,#071321 100%) !important;
          border-right:1px solid rgba(126,165,207,.16) !important;
        }
        [data-testid="stSidebar"] > div:first-child {
          background:transparent !important;
        }

        .jarvis-live {
          color:#8edcff !important;
          font-size:.78rem !important;
          font-weight:820 !important;
          letter-spacing:.16em !important;
        }
        .jarvis-profile {
          color:#d9f5ff !important;
          background:radial-gradient(circle at 30% 20%,#235f8d,#0c2947 72%) !important;
          border:1px solid rgba(98,194,242,.5) !important;
          box-shadow:0 0 18px rgba(37,130,194,.18),inset 0 1px rgba(255,255,255,.09) !important;
        }

        /* KPI surfaces: consistent height, contrast and numeric alignment. */
        [data-testid="stMetric"] {
          min-height:116px;
          padding:17px 18px !important;
          border:1px solid var(--j-border) !important;
          border-radius:17px !important;
          background:linear-gradient(145deg,rgba(20,42,66,.94),rgba(10,26,44,.96)) !important;
          box-shadow:0 12px 28px rgba(0,0,0,.17),inset 0 1px rgba(255,255,255,.025) !important;
          position:relative;
          overflow:hidden;
        }
        [data-testid="stMetric"]:before {
          content:"";
          position:absolute;
          left:0; right:0; top:0; height:2px;
          background:linear-gradient(90deg,rgba(85,170,255,.7),rgba(99,215,232,.16),transparent 80%);
        }
        [data-testid="stMetricLabel"] p {
          color:#aabed5 !important;
          font-size:.82rem !important;
          font-weight:650 !important;
          letter-spacing:.015em;
        }
        [data-testid="stMetricValue"] {
          color:#f5f8fd !important;
          font-size:clamp(1.55rem,2.2vw,2.05rem) !important;
          font-weight:780 !important;
          letter-spacing:-.045em !important;
          font-variant-numeric:tabular-nums;
        }
        [data-testid="stMetricDelta"] { font-size:.78rem !important; }

        /* Containers, data surfaces and expanders. */
        [data-testid="stVerticalBlockBorderWrapper"] {
          border:1px solid var(--j-border) !important;
          border-radius:var(--j-radius) !important;
          background:linear-gradient(145deg,rgba(17,36,58,.84),rgba(9,24,41,.9)) !important;
          box-shadow:0 10px 28px rgba(0,0,0,.13) !important;
        }
        [data-testid="stExpander"] {
          border:1px solid var(--j-border) !important;
          border-radius:15px !important;
          background:rgba(12,28,47,.72) !important;
          overflow:hidden;
        }
        [data-testid="stExpander"] summary {
          padding:.9rem 1rem !important;
          color:#e5eef9 !important;
          font-weight:670 !important;
        }
        [data-testid="stExpander"] summary:hover { background:rgba(67,145,218,.08) !important; }
        [data-testid="stDataFrame"], [data-testid="stTable"] {
          border:1px solid var(--j-border) !important;
          border-radius:14px !important;
          overflow:hidden !important;
          background:rgba(9,22,38,.68) !important;
        }
        [data-testid="stPlotlyChart"] {
          border:1px solid var(--j-border);
          border-radius:16px;
          overflow:hidden;
          background:rgba(11,26,44,.52);
          padding:7px;
        }
        [data-testid="stAlert"] {
          border:1px solid var(--j-border) !important;
          border-radius:14px !important;
          background:rgba(17,38,61,.64) !important;
        }

        /* Native tabs are used throughout the product; style them once. */
        [data-testid="stTabs"] [role="tablist"] {
          gap:6px;
          border-bottom:1px solid var(--j-border) !important;
          padding:0 2px;
        }
        [data-testid="stTabs"] button[role="tab"] {
          min-height:45px;
          padding:.55rem .95rem !important;
          border-radius:11px 11px 0 0 !important;
          color:#aebfd3 !important;
          font-weight:660 !important;
          white-space:nowrap;
          transition:color .16s ease,background .16s ease,border-color .16s ease;
        }
        [data-testid="stTabs"] button[role="tab"]:hover {
          color:#eaf4ff !important;
          background:rgba(69,147,219,.09) !important;
        }
        [data-testid="stTabs"] button[role="tab"][aria-selected="true"] {
          color:#f4f9ff !important;
          background:linear-gradient(180deg,rgba(55,139,220,.19),rgba(35,100,165,.07)) !important;
          border-bottom:2px solid var(--j-blue) !important;
        }

        /* Input controls and primary / secondary actions. */
        [data-testid="stTextInput"] input,
        [data-testid="stTextArea"] textarea,
        [data-testid="stNumberInput"] input,
        [data-testid="stDateInput"] input,
        [data-testid="stTimeInput"] input,
        [data-testid="stSelectbox"] [role="combobox"],
        [data-testid="stMultiSelect"] [role="combobox"] {
          min-height:42px;
          background:#0b1a2c !important;
          border:1px solid rgba(93,151,207,.34) !important;
          border-radius:11px !important;
          color:#f2f6fc !important;
        }
        [data-testid="stTextInput"] input:focus,
        [data-testid="stTextArea"] textarea:focus,
        [data-testid="stNumberInput"] input:focus {
          border-color:var(--j-blue) !important;
          box-shadow:0 0 0 2px rgba(85,170,255,.13) !important;
        }
        [data-testid="stRadio"] label, [data-testid="stCheckbox"] label {
          color:#d6e2f0 !important;
          line-height:1.45 !important;
        }
        [data-testid="stFileUploader"] section {
          border:1px dashed rgba(85,170,255,.42) !important;
          border-radius:14px !important;
          background:rgba(14,38,62,.4) !important;
        }
        [data-testid="stForm"] {
          padding:18px !important;
          border:1px solid var(--j-border) !important;
          border-radius:16px !important;
          background:rgba(11,27,45,.76) !important;
        }
        div.stButton > button,
        div[data-testid="stFormSubmitButton"] > button,
        [data-testid="stDownloadButton"] button {
          min-height:43px !important;
          border:1px solid rgba(91,156,214,.34) !important;
          border-radius:11px !important;
          padding:.55rem 1rem !important;
          color:#eaf3fd !important;
          background:linear-gradient(180deg,rgba(24,49,76,.96),rgba(13,31,51,.98)) !important;
          font-weight:680 !important;
          transition:transform .16s ease,border-color .16s ease,box-shadow .16s ease !important;
        }
        div.stButton > button:hover,
        div[data-testid="stFormSubmitButton"] > button:hover,
        [data-testid="stDownloadButton"] button:hover {
          transform:translateY(-1px);
          border-color:var(--j-border-strong) !important;
          box-shadow:0 8px 20px rgba(0,0,0,.17) !important;
        }
        div.stButton > button[kind="primary"],
        div[data-testid="stFormSubmitButton"] > button[kind="primary"] {
          color:#fff !important;
          background:linear-gradient(115deg,#176dc0,#1288bd) !important;
          border-color:rgba(97,190,255,.58) !important;
          box-shadow:0 7px 20px rgba(16,112,193,.2) !important;
        }
        button:focus-visible, a:focus-visible, input:focus-visible, textarea:focus-visible,
        [role="combobox"]:focus-visible, [role="slider"]:focus-visible {
          outline:2px solid #78caff !important;
          outline-offset:3px !important;
        }

        /* Shared page chrome and home dashboard primitives. */
        .jarvis-page-eyebrow,.jarvis-eyebrow {
          color:#79c5ff !important;
          font-size:.73rem !important;
          font-weight:800 !important;
          letter-spacing:.14em !important;
          text-transform:uppercase;
        }
        /* Keep the established login tagline comfortably readable on small screens. */
        .jarvis-eyebrow {
          font-size:.875rem !important;
          letter-spacing:.075em !important;
        }
        .jarvis-page-subtitle {
          color:#a8bad0 !important;
          font-size:.94rem !important;
          line-height:1.65 !important;
          margin:.15rem 0 1.4rem !important;
          max-width:980px;
        }
        .jarvis-home-hero {
          position:relative;
          overflow:hidden;
          padding:clamp(22px,3vw,38px);
          margin:4px 0 22px;
          border:1px solid rgba(91,167,229,.25);
          border-radius:24px;
          background:
            radial-gradient(ellipse at 88% 12%,rgba(43,142,221,.22),transparent 34%),
            linear-gradient(122deg,rgba(16,42,69,.97),rgba(8,24,42,.98) 66%,rgba(8,28,46,.98));
          box-shadow:0 18px 48px rgba(0,0,0,.22),inset 0 1px rgba(255,255,255,.035);
        }
        .jarvis-home-hero:after {
          content:"";
          position:absolute;
          width:300px;height:300px;right:-115px;bottom:-205px;
          border:1px solid rgba(87,193,245,.14);border-radius:50%;
          box-shadow:0 0 0 28px rgba(87,193,245,.025),0 0 0 58px rgba(87,193,245,.02);
          pointer-events:none;
        }
        .jarvis-home-kicker {
          color:#75caff;font-size:.7rem;font-weight:800;letter-spacing:.18em;
          text-transform:uppercase;margin-bottom:12px;
        }
        .jarvis-welcome {
          text-align:left !important;
          padding:0 !important;
          position:relative;z-index:1;
        }
        .jarvis-welcome h1 {
          margin:0 0 7px !important;
          color:#f4f8ff !important;
          font-size:clamp(2rem,4vw,3rem) !important;
          font-weight:780 !important;
          letter-spacing:-.055em !important;
          line-height:1.04 !important;
        }
        .jarvis-welcome p {
          margin:0 !important;
          color:#bed0e5 !important;
          font-size:clamp(1rem,1.6vw,1.18rem) !important;
          line-height:1.55 !important;
        }
        .jarvis-home-hero-subline {
          max-width:780px;margin:17px 0 0;color:#91aac6;font-size:.92rem;line-height:1.65;
        }
        .jarvis-home-section-title {
          display:flex;align-items:center;gap:11px;
          color:#eaf3fd;font-size:1.12rem;font-weight:760;letter-spacing:-.015em;
          margin:1.55rem 0 .25rem;
        }
        .jarvis-home-section-title:before {
          content:"";width:4px;height:20px;border-radius:4px;
          background:linear-gradient(180deg,#66d7e6,#398ff0);
        }
        .jarvis-home-section-note { color:var(--j-muted);font-size:.82rem;line-height:1.55;margin:0 0 .9rem; }
        .jarvis-home-panel-title { color:#eaf3fd;font-size:1rem;font-weight:730;margin:0 0 3px; }
        .jarvis-home-panel-note { color:var(--j-muted);font-size:.79rem;line-height:1.5;margin:0 0 13px; }
        .jarvis-home-stage {
          display:flex;align-items:center;gap:11px;padding:12px 13px;margin:7px 0;
          border:1px solid var(--j-border);border-radius:13px;
          background:linear-gradient(120deg,rgba(20,44,69,.78),rgba(10,27,45,.75));
        }
        .jarvis-home-stage-index {
          width:30px;height:30px;flex:0 0 30px;border-radius:10px;
          display:grid;place-items:center;color:#8ddfff;font-size:.8rem;font-weight:800;
          background:rgba(55,142,209,.16);border:1px solid rgba(83,171,231,.24);
        }
        .jarvis-home-stage-copy { min-width:0;flex:1; }
        .jarvis-home-stage-label { color:#e6eff9;font-size:.86rem;font-weight:680; }
        .jarvis-home-stage-detail { color:var(--j-muted);font-size:.75rem;margin-top:3px; }
        .jarvis-home-stage-value { color:#f4f8ff;font-size:1rem;font-weight:760;font-variant-numeric:tabular-nums; }
        .jarvis-home-activity {
          display:flex;align-items:flex-start;gap:12px;padding:12px 2px;
          border-bottom:1px solid rgba(127,164,203,.13);
        }
        .jarvis-home-activity:last-child { border-bottom:0; }
        .jarvis-home-activity-mark {
          width:9px;height:9px;flex:0 0 9px;margin-top:6px;border-radius:50%;
          background:#62c5f6;box-shadow:0 0 12px rgba(72,174,238,.4);
        }
        .jarvis-home-activity-main { flex:1;min-width:0; }
        .jarvis-home-activity-title { color:#eaf3fd;font-size:.86rem;font-weight:680;overflow-wrap:anywhere; }
        .jarvis-home-activity-meta { color:var(--j-muted);font-size:.75rem;margin-top:3px; }
        .jarvis-home-status {
          display:inline-flex;align-items:center;gap:7px;
          padding:6px 10px;border:1px solid rgba(78,203,177,.25);border-radius:999px;
          background:rgba(46,156,137,.09);color:#84dec8;font-size:.74rem;font-weight:700;
        }
        .jarvis-home-status-dot { width:7px;height:7px;border-radius:50%;background:#65d5b4; }
        [data-testid="stVerticalBlockBorderWrapper"]:has(.jarvis-module-card) {
          min-height:100% !important;
          border:1px solid var(--j-border) !important;
          border-radius:18px !important;
          background:linear-gradient(145deg,rgba(19,43,68,.93),rgba(9,25,42,.97)) !important;
          box-shadow:0 13px 30px rgba(0,0,0,.16) !important;
          transition:transform .18s ease,border-color .18s ease,box-shadow .18s ease;
          padding:2px !important;
        }
        [data-testid="stVerticalBlockBorderWrapper"]:has(.jarvis-module-card):hover {
          transform:translateY(-2px);
          border-color:var(--j-border-strong) !important;
          box-shadow:0 18px 34px rgba(0,0,0,.21) !important;
        }
        .jarvis-module-card {
          min-height:132px !important;padding:15px 16px 8px !important;
          display:flex;flex-direction:column;gap:8px;
        }
        .jarvis-module-card .jarvis-module-icon { margin-bottom:2px !important; }
        .jarvis-module-card .jarvis-module-title { line-height:1.35 !important; }
        .jarvis-module-card .jarvis-module-description { line-height:1.5 !important; }
        [data-testid="stVerticalBlockBorderWrapper"]:has(.jarvis-module-card) div.stButton > button {
          margin:0 14px 14px !important;
          width:calc(100% - 28px) !important;
          min-height:42px !important;
          border-radius:11px !important;
        }
        .jarvis-module-icon {
          width:42px !important;height:42px !important;border-radius:13px !important;
          background:rgba(51,133,203,.14) !important;border-color:rgba(95,177,235,.26) !important;
          color:#8bdcff !important;
        }
        .jarvis-module-title { color:#f0f6fd !important;font-size:1rem !important;font-weight:740 !important; }
        .jarvis-module-description { color:#9fb4cb !important;font-size:.82rem !important;line-height:1.58 !important; }
        .jarvis-saas-option {
          padding:16px 17px;border:1px solid rgba(111,166,214,.22);border-radius:16px;
          background:linear-gradient(145deg,rgba(19,42,66,.88),rgba(9,26,43,.94));
          box-shadow:0 9px 22px rgba(0,0,0,.12);margin:8px 0;
        }
        .jarvis-saas-option-title { color:#f2f7fc;font-size:1rem;font-weight:760;letter-spacing:-.02em; }
        .jarvis-saas-option-meta { color:#a9bdd3;font-size:.78rem;line-height:1.5;margin-top:4px; }
        .jarvis-evidence-card {
          padding:15px 16px;border:1px solid var(--j-border);border-radius:15px;
          background:linear-gradient(145deg,rgba(17,38,60,.85),rgba(9,25,42,.93));margin:8px 0;
        }
        .jarvis-evidence-label { color:#7ecaff;font-size:.72rem;font-weight:800;letter-spacing:.1em;text-transform:uppercase;margin-bottom:6px; }
        .jarvis-evidence-text { color:#e3edf8;font-size:.9rem;line-height:1.62; }
        .jarvis-empty-state {
          padding:24px 20px;border:1px dashed rgba(103,159,209,.34);border-radius:17px;
          background:rgba(11,29,48,.56);color:#a9bdd3;text-align:center;line-height:1.65;
        }

        @media(max-width:1100px) {
          .block-container { padding-left:20px !important;padding-right:20px !important; }
          [data-testid="stHorizontalBlock"] { gap:.75rem; }
        }
        @media(max-width:760px) {
          .block-container { padding:112px 15px 6rem !important; }
          [data-testid="stMetric"] { min-height:98px;padding:13px !important; }
          [data-testid="stTabs"] [role="tablist"] { overflow-x:auto;flex-wrap:nowrap;scrollbar-width:thin; }
          [data-testid="stTabs"] button[role="tab"] { min-height:42px;padding:0 .78rem !important;font-size:.82rem !important; }
          .jarvis-home-hero { padding:22px 18px;border-radius:19px;margin-top:0; }
          .jarvis-welcome { padding:0 !important; }
          .jarvis-welcome h1 { font-size:2.05rem !important; }
          .jarvis-module-card { min-height:146px !important;padding:15px !important; }
          .jarvis-home-stage { padding:10px; }
          .jarvis-saas-option { padding:13px; }
        }
        @media(max-width:360px) {
          .block-container { padding-top:112px !important; }
          .jarvis-welcome h1 { font-size:1.82rem !important; }
        }
        @media(prefers-reduced-motion:reduce) {
          *,*::before,*::after { animation-duration:.01ms !important;transition-duration:.01ms !important;scroll-behavior:auto !important; }
          .jarvis-module-card:hover,div.stButton > button:hover { transform:none !important; }
        }
        </style>
        """,
        unsafe_allow_html=True,
    )



def render_workspace_eyebrow(label: str, streamlit_api=None) -> None:
    """Render a restrained section label using the active page's Streamlit interface."""
    ui = streamlit_api if streamlit_api is not None else st
    ui.markdown(
        f'<div class="jarvis-page-eyebrow">{escape(str(label)[:100])}</div>',
        unsafe_allow_html=True,
    )
