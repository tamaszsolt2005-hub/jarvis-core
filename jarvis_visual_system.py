"""Egységes, prémium vizuális rendszer a JARVIS Streamlit felülethez.

Egyetlen globális stílusforrás. A korábbi nyilvános függvénynevek és az
alkalmazás által használt CSS-osztályok kompatibilisek maradnak.
"""
from __future__ import annotations

from html import escape

import streamlit as st

_CSS = r"""
@import url('https://fonts.googleapis.com/css2?family=Instrument+Sans:wght@400;500;600;700&display=swap');
:root{--j-bg:#090e17;--j-surface:#0f1623;--j-surface-2:#141d2d;--j-surface-3:#1a2538;--j-line:#222d42;--j-line-strong:#32415c;--j-text:#e9eef6;--j-text-2:#b4c0d4;--j-muted:#8393ad;--j-accent:#4da6ff;--j-accent-strong:#2f8bea;--j-accent-soft:rgba(77,166,255,.12);--j-ok:#3fcf9b;--j-warn:#f0b866;--j-danger:#f2788a;--j-fact:#5bb8ff;--j-hypothesis:#e8b25a;--j-ai:#a78bfa;--j-r-ctl:8px;--j-r-panel:12px;--j-r-hero:18px;--j-font:"Instrument Sans",ui-sans-serif,system-ui,-apple-system,"Segoe UI",Roboto,sans-serif;color-scheme:dark}
html,body,[data-testid="stApp"],[data-testid="stAppViewContainer"],[data-testid="stMain"],[data-testid="stMainBlockContainer"]{background:var(--j-bg)!important;color:var(--j-text)!important;font-family:var(--j-font)!important;font-size:15px;-webkit-font-smoothing:antialiased}
[data-testid="stAppViewContainer"]{background:var(--j-bg)!important}[data-testid="stHeader"]{background:transparent!important}#MainMenu,footer,[data-testid="stDecoration"]{visibility:hidden;height:0}
.block-container{max-width:1600px!important;padding:2rem clamp(18px,3vw,48px) 6.5rem!important}[data-testid="stVerticalBlock"]{gap:.85rem}[data-testid="stHorizontalBlock"]{gap:1rem}hr{border-color:var(--j-line)!important}::selection{background:rgba(77,166,255,.35)}
[data-testid="stMarkdownContainer"] p,[data-testid="stMarkdownContainer"] li{color:var(--j-text-2);line-height:1.65;font-size:.95rem}[data-testid="stMarkdownContainer"] strong{color:var(--j-text);font-weight:600}[data-testid="stMarkdownContainer"] a{color:var(--j-accent);text-underline-offset:3px}[data-testid="stMarkdownContainer"] code{background:var(--j-surface-3);color:#cfe4ff;border-radius:5px;padding:.1em .4em}
h1,[data-testid="stHeading"] h1,[data-testid="stMarkdownContainer"] h1{color:var(--j-text)!important;font-family:var(--j-font)!important;font-size:clamp(1.7rem,2.5vw,2.2rem)!important;font-weight:600!important;letter-spacing:-.025em!important;line-height:1.15!important}h2,[data-testid="stHeading"] h2,[data-testid="stMarkdownContainer"] h2{color:var(--j-text)!important;font-size:1.35rem!important;font-weight:600!important}h3,[data-testid="stHeading"] h3,[data-testid="stMarkdownContainer"] h3{color:var(--j-text)!important;font-size:1.05rem!important;font-weight:600!important}[data-testid="stCaptionContainer"] p{color:var(--j-muted)!important;font-size:.82rem!important;line-height:1.55!important}
.jarvis-page-eyebrow,.jarvis-eyebrow{color:var(--j-accent)!important;font-size:.8rem!important;font-weight:500!important;letter-spacing:.02em!important;margin:0 0 .35rem!important}.jarvis-page-subtitle{color:var(--j-text-2)!important;font-size:.95rem!important;line-height:1.6!important;max-width:880px;margin:.1rem 0 1.4rem!important}
[data-testid="stSidebar"]{background:var(--j-surface)!important;border-right:1px solid var(--j-line)!important}[data-testid="stSidebar"]>div:first-child{background:transparent!important;padding:20px 14px 24px!important}@media(min-width:761px){[data-testid="stSidebar"]{min-width:268px!important;width:268px!important}}
.jarvis-sidebar-brand{display:flex;flex-direction:column;align-items:flex-start;gap:2px;padding:6px 8px 18px;margin-bottom:12px;border-bottom:1px solid var(--j-line)}.jarvis-sidebar-logo{width:40px;height:40px;margin:0 0 12px;display:grid;place-items:center;border-radius:10px;font-size:20px;color:#d8ecff;background:var(--j-accent-soft);border:1px solid rgba(77,166,255,.45)}.jarvis-sidebar-name{color:var(--j-text);font-size:1.05rem;font-weight:600;letter-spacing:.14em}.jarvis-sidebar-subtitle{color:var(--j-muted);font-size:.78rem}
.jarvis-nav-label{color:var(--j-muted);font-size:.74rem;font-weight:500;margin:18px 10px 6px}[data-testid="stSidebar"] div.stButton>button{width:100%;min-height:42px!important;justify-content:flex-start;text-align:left;padding:0 12px!important;border-radius:var(--j-r-ctl)!important;color:var(--j-text-2)!important;background:transparent!important;border:1px solid transparent!important;box-shadow:none!important}[data-testid="stSidebar"] div.stButton>button:hover{background:var(--j-surface-2)!important;color:var(--j-text)!important}[data-testid="stSidebar"] div.stButton>button[kind="primary"]{background:var(--j-accent-soft)!important;color:#fff!important;border-color:rgba(77,166,255,.28)!important}
.jarvis-sidebar-status{position:fixed;left:14px;bottom:18px;width:240px;padding:11px 13px;border:1px solid var(--j-line);border-radius:var(--j-r-panel);background:var(--j-surface-2);color:var(--j-text-2);font-size:.84rem}.jarvis-status-dot{display:inline-block;width:8px;height:8px;margin-right:9px;border-radius:50%;background:var(--j-ok)}.jarvis-sidebar-status strong{color:var(--j-ok)}.jarvis-sidebar-version{margin:3px 0 0 17px;color:var(--j-muted);font-size:.75rem}
.jarvis-topbar{display:flex;justify-content:flex-end;align-items:center;gap:14px;width:100%;padding:2px 0 10px;color:var(--j-text-2);font-size:.88rem}.jarvis-live{color:var(--j-text)!important;font-size:.78rem!important;font-weight:600!important;letter-spacing:.14em!important}.jarvis-top-divider{height:18px;width:1px;background:var(--j-line-strong)}.jarvis-clock{color:var(--j-text-2);font-variant-numeric:tabular-nums}.jarvis-profile{display:grid;place-items:center;width:34px;height:34px;border-radius:50%;color:#d8ecff;background:var(--j-accent-soft);border:1px solid rgba(77,166,255,.4)}
[data-testid="stMetric"]{min-height:104px;padding:15px 17px!important;background:var(--j-surface)!important;border:1px solid var(--j-line)!important;border-radius:var(--j-r-panel)!important;box-shadow:none!important}[data-testid="stMetricLabel"] p{color:var(--j-muted)!important;font-size:.82rem!important}[data-testid="stMetricValue"]{color:var(--j-text)!important;font-size:clamp(1.5rem,2.1vw,1.95rem)!important;font-weight:600!important;letter-spacing:-.03em!important;font-variant-numeric:tabular-nums}
[data-testid="stVerticalBlockBorderWrapper"],[data-testid="stExpander"],[data-testid="stForm"]{background:var(--j-surface)!important;border:1px solid var(--j-line)!important;border-radius:var(--j-r-panel)!important;box-shadow:none!important}[data-testid="stExpander"] summary{padding:.8rem 1rem!important;color:var(--j-text)!important}[data-testid="stExpander"] summary:hover{background:var(--j-surface-2)!important}[data-testid="stDataFrame"],[data-testid="stTable"],[data-testid="stPlotlyChart"]{border:1px solid var(--j-line)!important;border-radius:var(--j-r-panel)!important;overflow:hidden!important}

/* Consistent data tables: quiet headers, readable rows and safe narrow-screen layout. */
[data-testid="stDataFrame"],[data-testid="stDataEditor"],[data-testid="stTable"]{
  width:100%!important;max-width:100%!important;min-width:0!important;
  border:1px solid var(--j-line)!important;
  border-radius:var(--j-r-panel)!important;
  background:var(--j-surface)!important;
  overflow:hidden!important;
}
[data-testid="stDataFrame"] [role="columnheader"],
[data-testid="stDataEditor"] [role="columnheader"]{
  background:var(--j-surface-2)!important;
  color:var(--j-text-2)!important;
  font-weight:650!important;
  border-bottom:1px solid var(--j-line-strong)!important;
}
[data-testid="stDataFrame"] [role="gridcell"],
[data-testid="stDataEditor"] [role="gridcell"]{
  color:var(--j-text-2)!important;
  border-bottom:1px solid var(--j-line)!important;
}
[data-testid="stDataFrame"] [role="row"]:hover [role="gridcell"],
[data-testid="stDataEditor"] [role="row"]:hover [role="gridcell"]{
  background:var(--j-surface-2)!important;
}
[data-testid="stTable"] table{
  width:100%!important;border-collapse:separate!important;border-spacing:0!important;
  color:var(--j-text-2)!important;
}
[data-testid="stTable"] thead th{
  color:var(--j-text)!important;background:var(--j-surface-2)!important;
  font-weight:650!important;border-bottom:1px solid var(--j-line-strong)!important;
}
[data-testid="stTable"] tbody td{
  border-bottom:1px solid var(--j-line)!important;
  vertical-align:top!important;
}
[data-testid="stTable"] tbody tr:last-child td{border-bottom:0!important}
[data-testid="stTable"] tbody tr:hover td{background:var(--j-surface-2)!important}
@media(max-width:760px){
  [data-testid="stDataFrame"],[data-testid="stDataEditor"]{
    border-radius:10px!important;
  }
  [data-testid="stTable"]{overflow-x:auto!important}
  [data-testid="stTable"] table{min-width:520px}
}
[data-testid="stAlert"]{border:1px solid var(--j-line)!important;border-radius:var(--j-r-panel)!important;background:var(--j-surface-2)!important}
[data-testid="stTabs"] [role="tablist"]{gap:4px;border-bottom:1px solid var(--j-line)!important}[data-testid="stTabs"] button[role="tab"]{min-height:42px;padding:.5rem .9rem!important;border-radius:var(--j-r-ctl) var(--j-r-ctl) 0 0!important;color:var(--j-muted)!important;font-weight:500!important;white-space:nowrap}[data-testid="stTabs"] button[role="tab"][aria-selected="true"]{color:var(--j-text)!important;border-bottom:2px solid var(--j-accent)!important}
[data-testid="stTextInput"] input,[data-testid="stTextArea"] textarea,[data-testid="stNumberInput"] input,[data-testid="stDateInput"] input,[data-testid="stTimeInput"] input,[data-testid="stSelectbox"] [data-baseweb="select"]>div,[data-testid="stMultiSelect"] [data-baseweb="select"]>div{background:var(--j-bg)!important;border:1px solid var(--j-line-strong)!important;border-radius:var(--j-r-ctl)!important;color:var(--j-text)!important;min-height:40px}[data-testid="stTextInput"] input:focus,[data-testid="stTextArea"] textarea:focus{border-color:var(--j-accent)!important;box-shadow:0 0 0 3px var(--j-accent-soft)!important}
div.stButton>button,div[data-testid="stFormSubmitButton"]>button,[data-testid="stDownloadButton"] button{min-height:40px!important;padding:.5rem 1rem!important;border-radius:var(--j-r-ctl)!important;color:var(--j-text)!important;background:var(--j-surface-2)!important;border:1px solid var(--j-line-strong)!important;font-weight:500!important;box-shadow:none!important;transition:background .15s ease,border-color .15s ease!important}div.stButton>button:hover,div[data-testid="stFormSubmitButton"]>button:hover{background:var(--j-surface-3)!important;border-color:var(--j-accent)!important}div.stButton>button[kind="primary"],div[data-testid="stFormSubmitButton"]>button[kind="primary"]{color:#fff!important;background:var(--j-accent-strong)!important;border-color:var(--j-accent-strong)!important}
button:focus-visible,a:focus-visible,input:focus-visible,textarea:focus-visible,[role="combobox"]:focus-visible{outline:2px solid var(--j-accent)!important;outline-offset:2px!important}
[data-testid="stChatMessage"]{max-width:900px;margin:0 auto 1rem!important;padding:1rem 1.15rem!important;background:var(--j-surface)!important;border:1px solid var(--j-line)!important;border-radius:var(--j-r-panel)!important;box-shadow:none!important}[data-testid="stChatMessage"] p,[data-testid="stChatMessage"] li{color:var(--j-text)!important;line-height:1.7!important}[data-testid="stChatMessage"]:has([data-testid="chatAvatarIcon-user"]){background:var(--j-accent-soft)!important;border-color:rgba(77,166,255,.3)!important}
[data-testid="stBottom"]{background:var(--j-bg)!important;border-top:0!important;padding:1rem clamp(16px,4vw,56px) 1.3rem!important}[data-testid="stChatInput"]{background:var(--j-surface-2)!important;border:1px solid var(--j-line-strong)!important;border-radius:14px!important;box-shadow:none!important}[data-testid="stChatInput"] textarea{color:var(--j-text)!important;caret-color:var(--j-accent)!important}
.jarvis-home-hero{padding:clamp(20px,2.6vw,32px);margin:2px 0 20px;background:var(--j-surface);border:1px solid var(--j-line);border-left:3px solid var(--j-accent);border-radius:var(--j-r-hero)}.jarvis-welcome{text-align:left!important;padding:0!important}.jarvis-welcome h1{margin:0 0 6px!important;font-size:clamp(1.9rem,3.4vw,2.6rem)!important;font-weight:600!important}.jarvis-welcome p{color:var(--j-text-2)!important;line-height:1.5!important}.jarvis-prompts{display:flex;flex-wrap:wrap;gap:10px;margin:20px 0 28px}.jarvis-prompt{display:inline-flex;align-items:center;gap:9px;min-height:40px;padding:0 14px;border:1px solid var(--j-line-strong);border-radius:var(--j-r-ctl);background:var(--j-surface);color:var(--j-text-2)}.jarvis-prompt:hover{border-color:var(--j-accent);background:var(--j-surface-2)}.jarvis-prompt-icon{color:var(--j-accent)}
.jarvis-home-section-title{color:var(--j-text);font-size:1.08rem;font-weight:600}.jarvis-home-section-note,.jarvis-home-panel-note,.jarvis-module-description{color:var(--j-muted);font-size:.84rem;line-height:1.55}.jarvis-home-panel-title,.jarvis-module-title{color:var(--j-text);font-weight:600}.jarvis-home-stage,.jarvis-saas-option,.jarvis-evidence-card{padding:14px 16px;margin:8px 0;background:var(--j-surface);border:1px solid var(--j-line);border-radius:var(--j-r-panel)}.jarvis-home-stage-index,.jarvis-module-icon{display:inline-grid;place-items:center;width:32px;height:32px;border-radius:var(--j-r-ctl);color:var(--j-accent);background:var(--j-accent-soft)}.jarvis-home-stage-label,.jarvis-evidence-text{color:var(--j-text)}.jarvis-home-stage-detail,.jarvis-home-activity-meta,.jarvis-saas-option-meta{color:var(--j-muted);font-size:.8rem}.jarvis-home-stage-value{color:var(--j-text);font-variant-numeric:tabular-nums}.jarvis-home-activity{display:flex;gap:12px;padding:11px 2px;border-bottom:1px solid var(--j-line)}.jarvis-home-activity-title{color:var(--j-text);font-weight:500}.jarvis-module-card{min-height:120px;padding:14px;display:flex;flex-direction:column;gap:7px}.jarvis-evidence-card{border-left:3px solid var(--j-fact)}.jarvis-evidence-card[data-evidence-kind="fact"]{border-left-color:var(--j-fact);background:color-mix(in srgb,var(--j-fact) 6%,var(--j-surface))}.jarvis-evidence-card[data-evidence-kind="hypothesis"]{border-left:3px dashed var(--j-hypothesis);background:color-mix(in srgb,var(--j-hypothesis) 7%,var(--j-surface))}.jarvis-evidence-card[data-evidence-kind="ai"]{border-left-color:var(--j-ai);background:color-mix(in srgb,var(--j-ai) 8%,var(--j-surface))}.jarvis-evidence-kind{display:inline-flex;align-items:center;gap:6px;margin-bottom:6px;font-size:.72rem;font-weight:650;letter-spacing:.045em;text-transform:uppercase}.jarvis-evidence-kind.fact{color:var(--j-fact)}.jarvis-evidence-kind.hypothesis{color:var(--j-hypothesis)}.jarvis-evidence-kind.ai{color:var(--j-ai)}.jarvis-empty-state,.jarvis-empty{padding:26px 20px;text-align:center;color:var(--j-text-2);border:1px dashed var(--j-line-strong);border-radius:var(--j-r-panel);background:var(--j-surface)}.jarvis-empty-state strong{display:block;color:var(--j-text)}

/* Consistent status chips and KPI surfaces across both color themes. */
.jarvis-pill{
  display:inline-flex;align-items:center;gap:7px;min-height:25px;
  padding:3px 10px;border-radius:999px;
  border:1px solid var(--j-line-strong);
  background:var(--j-surface-2);
  color:var(--j-text-2);font-size:.76rem;font-weight:600;
  line-height:1.25;white-space:normal;overflow-wrap:anywhere;
}
.jarvis-pill::before{
  content:"";flex:0 0 7px;width:7px;height:7px;
  border-radius:50%;background:currentColor;
}
.jarvis-pill.ok{
  color:var(--j-ok);
  border-color:color-mix(in srgb,var(--j-ok) 34%,var(--j-line));
  background:color-mix(in srgb,var(--j-ok) 10%,var(--j-surface));
}
.jarvis-pill.warn{
  color:var(--j-warn);
  border-color:color-mix(in srgb,var(--j-warn) 36%,var(--j-line));
  background:color-mix(in srgb,var(--j-warn) 11%,var(--j-surface));
}
.jarvis-pill.danger{
  color:var(--j-danger);
  border-color:color-mix(in srgb,var(--j-danger) 36%,var(--j-line));
  background:color-mix(in srgb,var(--j-danger) 10%,var(--j-surface));
}
.jarvis-pill.info{
  color:var(--j-accent);
  border-color:color-mix(in srgb,var(--j-accent) 34%,var(--j-line));
  background:color-mix(in srgb,var(--j-accent) 10%,var(--j-surface));
}
.jarvis-summary-metric{
  position:relative;overflow:hidden;
  transition:border-color .15s ease,background .15s ease;
}
.jarvis-summary-label{font-weight:550;letter-spacing:.01em}
.jarvis-summary-value{font-variant-numeric:tabular-nums;letter-spacing:-.035em}
[data-testid="stProgressBar"]>div{
  min-height:8px!important;
  background:var(--j-surface-3)!important;
  border:1px solid var(--j-line)!important;
  border-radius:999px!important;
}
[data-testid="stProgressBar"]>div>div{
  min-height:8px!important;
  background:var(--j-accent)!important;
  border-radius:999px!important;
}
@media(max-width:760px){
  .jarvis-pill{min-height:27px;padding:4px 9px;font-size:.75rem}
  .jarvis-summary-grid{grid-template-columns:repeat(auto-fit,minmax(min(100%,145px),1fr))}
}

.jarvis-analytics-head{display:flex;align-items:center;justify-content:space-between;gap:20px;padding:4px 0 18px;border-bottom:1px solid var(--j-line);margin-bottom:22px}.jarvis-analytics-title{display:flex;align-items:center;gap:15px}.jarvis-analytics-title .glyph{font-size:2rem;color:var(--j-accent)}.jarvis-analytics-title h1{font-size:1.9rem;line-height:1.1;margin:0;color:var(--j-text)}.jarvis-analytics-title p,.jarvis-analytics-status{color:var(--j-muted)}.jarvis-kpi{height:142px;position:relative;padding:17px;border-radius:var(--j-r-panel);border:1px solid var(--j-line);background:var(--j-surface)}.jarvis-kpi-value{color:var(--j-text);font-size:2rem;font-variant-numeric:tabular-nums}.jarvis-kpi-label{color:var(--j-text-2)}.jarvis-kpi-detail,.jarvis-panel-subtitle,.jarvis-recent-time{color:var(--j-muted)}.jarvis-empty{min-height:135px}.jarvis-recent{display:flex;gap:11px;padding:10px 0;border-bottom:1px solid var(--j-line)}.jarvis-recent-dot{width:9px;height:9px;border-radius:50%;background:var(--j-accent)}.jarvis-recent-dot.error{background:var(--j-danger)}.jarvis-recent-label{color:var(--j-text-2)}.jarvis-data-note{padding:12px 15px;border:1px solid var(--j-line);border-radius:var(--j-r-panel);background:var(--j-surface-2);color:var(--j-text-2)}
@media(max-width:1100px){.block-container{padding-left:18px!important;padding-right:18px!important}[data-testid="stHorizontalBlock"]{gap:.75rem}}@media(max-width:760px){[data-testid="stToolbar"]{visibility:visible!important;height:auto!important;display:flex!important;}.block-container{padding:104px 14px 6rem!important}[data-testid="stSidebar"]>div:first-child{position:relative}.jarvis-sidebar-status{position:absolute;left:14px;bottom:14px;width:220px}[data-testid="stMain"]{margin-left:0!important;width:100%!important}.jarvis-topbar{position:fixed;top:60px;left:14px;right:14px;width:auto;z-index:1000;min-height:44px;padding:7px 12px;gap:10px;border:1px solid var(--j-line);border-radius:0 0 var(--j-r-panel) var(--j-r-panel);background:rgba(9,14,23,.96);backdrop-filter:blur(10px)}[data-testid="stMetric"]{min-height:92px;padding:12px!important}[data-testid="stTabs"] [role="tablist"]{overflow-x:auto;flex-wrap:nowrap}.jarvis-home-hero{padding:18px 16px}.jarvis-welcome h1{font-size:1.85rem!important}.jarvis-analytics-head{align-items:flex-start;flex-direction:column}.jarvis-analytics-status{align-self:flex-end}[data-testid="stBottom"]{padding:.7rem 12px 1rem!important}}@media(max-width:360px){.block-container{padding-top:112px!important}.jarvis-topbar{margin-bottom:40px!important}}@media(prefers-reduced-motion:reduce){*,*::before,*::after{animation-duration:.01ms!important;transition-duration:.01ms!important;scroll-behavior:auto!important}}


[data-testid="stForm"]:has(input[placeholder="Írd be a jelszavad"]),[data-testid="stForm"]:has(input[autocomplete="current-password"]){max-width:740px;margin-left:auto!important;margin-right:auto!important}
/* Shared component refinements: consistent hierarchy, density and responsive behavior. */
[data-testid="stAppDeployButton"]{display:none!important}
.jarvis-page-eyebrow{display:block;text-transform:uppercase;letter-spacing:.075em!important;font-size:.72rem!important;font-weight:600!important;margin:0 0 .45rem!important}
.jarvis-page-subtitle{margin:.25rem 0 1.45rem!important;max-width:900px}
[data-testid="stCaptionContainer"]{max-width:960px}
[data-testid="stCaptionContainer"] p{color:var(--j-text-2)!important;font-size:.88rem!important;line-height:1.55!important}
[data-testid="stHeading"]{margin-bottom:.2rem}
[data-testid="stHeading"] h1{margin-bottom:.2rem!important}
[data-testid="stHeading"] h2{margin-top:1.35rem!important;margin-bottom:.35rem!important}
[data-testid="stHeading"] h3{margin-top:1rem!important;margin-bottom:.25rem!important}
.jarvis-nav-label{padding-top:5px;text-transform:uppercase;letter-spacing:.09em;font-size:.68rem!important;font-weight:700!important}
[data-testid="stSidebar"] [data-testid="stVerticalBlock"]{gap:.42rem}
.jarvis-sidebar-status{position:static;left:auto;bottom:auto;width:auto;margin:22px 0 4px;box-shadow:none}
.jarvis-home-section-title{margin:1.45rem 0 .25rem;font-size:1.02rem;letter-spacing:-.01em}
.jarvis-home-section-note{margin:0 0 .7rem}
.jarvis-home-stage{display:flex;align-items:center;gap:12px;min-height:84px;overflow:hidden}
.jarvis-home-stage-grid{display:grid;width:100%;grid-template-columns:repeat(4,minmax(0,1fr));gap:12px;margin-bottom:4px}
@media(max-width:1100px){.jarvis-home-stage-grid{grid-template-columns:repeat(2,minmax(0,1fr))}}
@media(max-width:480px){.jarvis-home-stage-grid{grid-template-columns:minmax(0,1fr)}}
.jarvis-home-stage-copy{min-width:0;flex:1}
.jarvis-home-stage-label{font-weight:600;line-height:1.35}
.jarvis-home-stage-detail{line-height:1.4;overflow-wrap:anywhere}
.jarvis-home-stage-value{margin-left:auto;text-align:right;font-size:1.15rem;font-weight:600;white-space:nowrap}
.jarvis-home-activity{display:flex;align-items:flex-start;gap:12px;padding:13px 2px}
.jarvis-home-activity-mark{width:7px;height:7px;flex:0 0 7px;margin-top:7px;border-radius:50%;background:var(--j-accent)}
.jarvis-home-activity-main{flex:1;min-width:0}
.jarvis-home-activity-title{line-height:1.4;overflow-wrap:anywhere}
.jarvis-home-activity-meta{line-height:1.45;overflow-wrap:anywhere}
.jarvis-module-card{min-height:142px;padding:16px;gap:9px}
.jarvis-module-title{font-size:.96rem;line-height:1.4}
.jarvis-module-description{line-height:1.55}
.jarvis-evidence-card{overflow-wrap:anywhere}
.jarvis-evidence-label{color:var(--j-accent);font-size:.76rem;font-weight:600;letter-spacing:.04em;margin-bottom:6px}
.jarvis-kpi{height:auto;min-height:146px;padding:16px 16px 48px;border-top:2px solid var(--kpi-accent,var(--j-accent));overflow:hidden}
.jarvis-kpi-top{display:flex;align-items:center;gap:13px;min-width:0}
.jarvis-kpi-icon{flex:0 0 auto;font-size:1.55rem;color:var(--kpi-accent,var(--j-accent))}
.jarvis-kpi-value{min-width:0;overflow-wrap:anywhere;font-size:clamp(1.45rem,2vw,1.9rem);font-weight:650}
.jarvis-kpi-label{margin-top:7px;font-size:.86rem;font-weight:600;line-height:1.35}
.jarvis-kpi-detail{font-size:.76rem;line-height:1.4;margin-top:3px}
.jarvis-kpi-spark{position:absolute;left:14px;right:14px;bottom:7px;height:28px;opacity:.8}
.jarvis-kpi-spark svg{display:block;width:100%;height:100%}
.jarvis-panel-title{font-size:1.02rem;font-weight:650;color:var(--j-text);margin:0 0 4px}
.jarvis-home-hero{margin:0 0 1.15rem;padding:22px 24px;border:1px solid var(--j-line);border-left:3px solid var(--j-accent);border-radius:var(--j-r-hero);background:var(--j-surface);overflow:hidden}
.jarvis-home-hero h1{margin:.15rem 0 .4rem!important;font-size:clamp(1.75rem,3vw,2.25rem)!important;font-weight:650!important;letter-spacing:-.045em!important;line-height:1.12!important}
.jarvis-home-hero p{margin:0;max-width:760px;color:var(--j-muted);font-size:.93rem;line-height:1.55}
.jarvis-home-kicker{color:var(--j-accent);font-size:.8rem;font-weight:500;margin-bottom:8px}
.jarvis-home-hero-subline{max-width:760px;margin:14px 0 0;color:var(--j-muted);font-size:.92rem;line-height:1.6}
.jarvis-home-status{display:inline-flex;align-items:center;gap:7px;padding:4px 10px;border-radius:999px;border:1px solid rgba(63,207,155,.3);background:rgba(63,207,155,.08);color:var(--j-ok);font-size:.76rem;font-weight:500}
.jarvis-home-status-dot{width:6px;height:6px;border-radius:50%;background:var(--j-ok)}
.jarvis-analytics-status{display:inline-flex;align-items:center;gap:8px;padding:7px 10px;border:1px solid var(--j-line);border-radius:999px;background:var(--j-surface);font-size:.78rem}
.jarvis-analytics-title{display:flex;align-items:center;gap:8px}
.jarvis-empty-state,.jarvis-empty{line-height:1.6}
[data-testid="stDataFrame"],[data-testid="stTable"]{max-width:100%;background:var(--j-surface)}
[data-testid="stPlotlyChart"]{background:var(--j-surface)}

/* Chart containers: consistent framing, responsive sizing and readable labels. */
[data-testid="stPlotlyChart"],
[data-testid="stVegaLiteChart"],
[data-testid="stArrowVegaLiteChart"],
[data-testid="stPyplot"],
[data-testid="stAltairChart"]{
  width:100%!important;max-width:100%!important;min-width:0!important;
  background:var(--j-surface)!important;
  border:1px solid var(--j-line)!important;
  border-radius:var(--j-r-panel)!important;
  overflow:hidden!important;
  padding:6px!important;
  box-sizing:border-box!important;
}
[data-testid="stPlotlyChart"] iframe,
[data-testid="stVegaLiteChart"] iframe,
[data-testid="stArrowVegaLiteChart"] iframe{
  max-width:100%!important;
}
[data-testid="stPlotlyChart"] .modebar{
  opacity:.72;transition:opacity .15s ease;
}
[data-testid="stPlotlyChart"]:hover .modebar{opacity:1}
[data-testid="stPlotlyChart"] .modebar-btn path{fill:var(--j-muted)!important}
[data-testid="stPlotlyChart"] .modebar-btn:hover path{fill:var(--j-accent)!important}
[data-testid="stPlotlyChart"] .main-svg,
[data-testid="stPlotlyChart"] .svg-container{
  max-width:100%!important;
}
[data-testid="stPlotlyChart"] .gtitle,
[data-testid="stPlotlyChart"] .xtitle,
[data-testid="stPlotlyChart"] .ytitle{
  font-weight:600!important;
}
[data-testid="stPlotlyChart"]+[data-testid="stCaptionContainer"],
[data-testid="stVegaLiteChart"]+[data-testid="stCaptionContainer"],
[data-testid="stPyplot"]+[data-testid="stCaptionContainer"]{
  margin-top:7px!important;color:var(--j-muted)!important;
}
@media(max-width:760px){
  [data-testid="stPlotlyChart"],
  [data-testid="stVegaLiteChart"],
  [data-testid="stArrowVegaLiteChart"],
  [data-testid="stPyplot"],
  [data-testid="stAltairChart"]{
    padding:2px!important;border-radius:10px!important;
  }
  [data-testid="stPlotlyChart"] .modebar{opacity:1}
}

[data-testid="stFileUploader"] section{border:1px dashed var(--j-line-strong)!important;border-radius:var(--j-r-panel)!important;background:var(--j-surface-2)!important}
[data-testid="stProgressBar"]>div>div{background:var(--j-accent)!important}
[data-testid="stCheckbox"] label,[data-testid="stRadio"] label,[data-testid="stToggle"] label{color:var(--j-text-2)!important}
[data-testid="stTextArea"] textarea{line-height:1.55!important}

/* Unified form controls and action hierarchy. */
[data-testid="stTextInput"] input,
[data-testid="stTextArea"] textarea,
[data-testid="stNumberInput"] input,
[data-testid="stDateInput"] input,
[data-testid="stTimeInput"] input,
[data-testid="stSelectbox"] [data-baseweb="select"]>div,
[data-testid="stMultiSelect"] [data-baseweb="select"]>div{
  min-height:42px!important;
  border:1px solid var(--j-line-strong)!important;
  border-radius:9px!important;
  background:var(--j-surface)!important;
  color:var(--j-text)!important;
  box-shadow:none!important;
  transition:border-color .14s ease,box-shadow .14s ease!important;
}
[data-testid="stTextArea"] textarea{min-height:100px!important;line-height:1.5!important}
[data-testid="stTextInput"] input:focus,
[data-testid="stTextArea"] textarea:focus,
[data-testid="stNumberInput"] input:focus,
[data-testid="stDateInput"] input:focus,
[data-testid="stTimeInput"] input:focus{
  border-color:var(--j-accent)!important;
  box-shadow:0 0 0 2px color-mix(in srgb,var(--j-accent) 18%,transparent)!important;
}
[data-testid="stWidgetLabel"] p{
  color:var(--j-text-2)!important;font-weight:550!important;
}
[data-testid="stForm"]{
  border:1px solid var(--j-line)!important;
  border-radius:var(--j-r-panel)!important;
  background:var(--j-surface)!important;
  padding:16px!important;
}
div.stButton>button,
div[data-testid="stFormSubmitButton"]>button,
[data-testid="stDownloadButton"] button{
  min-height:40px!important;
  padding:7px 15px!important;
  border-radius:9px!important;
  border:1px solid var(--j-line-strong)!important;
  font-weight:600!important;
  transition:background .14s ease,border-color .14s ease,transform .14s ease!important;
}
div.stButton>button[kind="primary"],
div[data-testid="stFormSubmitButton"]>button[kind="primary"]{
  background:var(--j-accent-strong)!important;
  border-color:var(--j-accent-strong)!important;
  color:#fff!important;
}
div.stButton>button:focus-visible,
div[data-testid="stFormSubmitButton"]>button:focus-visible,
[data-testid="stDownloadButton"] button:focus-visible{
  outline:2px solid var(--j-accent)!important;outline-offset:2px!important;
}
div.stButton>button:disabled,
div[data-testid="stFormSubmitButton"]>button:disabled{
  opacity:.48!important;cursor:not-allowed!important;
}
@media(max-width:760px){
  [data-testid="stTextInput"] input,
  [data-testid="stTextArea"] textarea,
  [data-testid="stNumberInput"] input,
  [data-testid="stDateInput"] input,
  [data-testid="stTimeInput"] input,
  [data-testid="stSelectbox"] [data-baseweb="select"]>div,
  [data-testid="stMultiSelect"] [data-baseweb="select"]>div{
    min-height:46px!important;font-size:16px!important;
  }
  div.stButton>button,
  div[data-testid="stFormSubmitButton"]>button,
  [data-testid="stDownloadButton"] button{
    width:100%!important;min-height:46px!important;
  }
  [data-testid="stForm"]{padding:12px!important}
}

[data-testid="stMarkdownContainer"] blockquote{border-left:3px solid var(--j-accent);color:var(--j-text-2);background:var(--j-surface-2);padding:.65rem 1rem;border-radius:0 var(--j-r-ctl) var(--j-r-ctl) 0}
[data-testid="stAlert"] p{line-height:1.55}
a,button,[role="button"]{-webkit-tap-highlight-color:transparent}
@media(max-width:900px){.jarvis-module-card{min-height:126px}.jarvis-kpi{min-height:134px;padding:13px 12px 45px}}
@media(max-width:760px){
.jarvis-sidebar-status{position:static;width:auto;margin:18px 0 4px}
.jarvis-home-stage{gap:9px;padding:12px}.jarvis-home-stage-index{flex:0 0 30px}
.jarvis-home-stage-value{font-size:1rem}.jarvis-module-card{min-height:0;padding:14px}
.jarvis-analytics-head{gap:10px}.jarvis-home-hero{padding:18px 16px}.jarvis-kpi{min-height:128px}
[data-testid="stMetricValue"]{font-size:clamp(1.25rem,5vw,1.65rem)!important}
[data-testid="stTabs"] button[role="tab"]{padding:.45rem .7rem!important}
[data-testid="stDataFrame"]{overflow-x:auto!important}
}
@media(prefers-reduced-motion:reduce){[data-testid="stButton"] button{transition:none!important}}
/* KPI cards stay readable at laptop and phone widths without horizontal overflow. */
.jarvis-kpi-grid{display:grid;width:100%;min-width:0;grid-template-columns:repeat(auto-fit,minmax(min(100%,180px),1fr));gap:14px;align-items:stretch}
.jarvis-kpi-grid>.jarvis-kpi{width:100%;min-width:0;max-width:none;min-height:146px;margin:0;box-sizing:border-box}
/* Compact, responsive summary metrics used by operational workspaces. */
.jarvis-summary-grid{display:grid;width:100%;min-width:0;grid-template-columns:repeat(auto-fit,minmax(min(100%,180px),1fr));gap:14px;align-items:stretch}
.jarvis-summary-grid-compact{grid-template-columns:repeat(auto-fit,minmax(min(100%,165px),1fr))}
.jarvis-summary-metric{display:flex;flex-direction:column;justify-content:space-between;gap:12px;min-width:0;min-height:96px;padding:14px 16px;background:var(--j-surface);border:1px solid var(--j-line);border-radius:var(--j-r-panel);box-sizing:border-box}
.jarvis-summary-label{color:var(--j-muted);font-size:.82rem;line-height:1.4;overflow-wrap:anywhere}
.jarvis-summary-value{color:var(--j-text);font-size:clamp(1.35rem,2vw,1.8rem);font-weight:650;line-height:1.1;letter-spacing:-.025em;font-variant-numeric:tabular-nums;overflow-wrap:anywhere}
@media(max-width:760px){.jarvis-summary-grid{gap:10px}.jarvis-summary-metric{min-height:84px;padding:12px}}
@media(max-width:760px){.jarvis-kpi-grid{gap:12px}.jarvis-kpi-grid>.jarvis-kpi{min-height:128px}}
@media(max-width:760px){
/* Keep Streamlit's mobile sidebar above the workspace instead of letting
   WebKit include it in the main flex row and shrink the chat column. */
[data-testid="stSidebar"]{
 /* Preserve Streamlit's own width and closed/open transform state. */
 position:fixed!important;top:0!important;bottom:0!important;
 height:100vh!important;height:100dvh!important;z-index:1001!important;
}
/* Keep Streamlit's full-width header layer behind the open sidebar so its
   transparent area cannot intercept taps on the sidebar close control. */
[data-testid="stHeader"]{z-index:999!important}
[data-testid="stMain"]{
 position:relative!important;flex:1 1 0%!important;
 width:100%!important;min-width:0!important;max-width:100%!important;
 margin-left:0!important;
}
[data-testid="stMainBlockContainer"]{
 width:100%!important;min-width:0!important;max-width:100%!important;
 box-sizing:border-box!important;
}
}

/* Phone-first layout: Streamlit columns become full-width rows on narrow screens. */
@media(max-width:760px){
[data-testid="stHorizontalBlock"]{display:flex!important;flex-wrap:wrap!important;gap:.7rem!important;align-items:stretch!important}
[data-testid="stHorizontalBlock"]>[data-testid="column"]{flex:1 1 100%!important;width:100%!important;min-width:0!important;max-width:100%!important}
[data-testid="stHorizontalBlock"]>[data-testid="column"]>div{width:100%!important;min-width:0!important}
[data-testid="stTextInput"],[data-testid="stTextArea"],[data-testid="stSelectbox"],[data-testid="stMultiSelect"],[data-testid="stNumberInput"],[data-testid="stDateInput"],[data-testid="stTimeInput"]{width:100%!important}
}


/* Consistent tables, forms and action states across every workspace. */
[data-testid="stDataFrame"] [role="columnheader"],
[data-testid="stDataEditor"] [role="columnheader"]{
  background:var(--j-surface-2)!important;
  color:var(--j-text)!important;
  font-weight:600!important;
}
[data-testid="stDataFrame"] [role="gridcell"],
[data-testid="stDataEditor"] [role="gridcell"]{
  color:var(--j-text-2)!important;
  font-size:.88rem!important;
}
[data-testid="stDataFrame"] [role="row"]:hover [role="gridcell"],
[data-testid="stDataEditor"] [role="row"]:hover [role="gridcell"]{
  background:var(--j-surface-2)!important;
}
[data-testid="stDataFrame"] canvas,
[data-testid="stDataEditor"] canvas{max-width:100%}
[data-testid="stDataFrame"] button,
[data-testid="stDataEditor"] button{min-height:30px!important}
[data-testid="stForm"]{padding:clamp(12px,2vw,20px)!important}
[data-testid="stForm"] [data-testid="stVerticalBlock"]{gap:.7rem}
[data-testid="stWidgetLabel"] p,
[data-testid="stWidgetLabel"] label,
[data-testid="stFileUploader"] label{
  color:var(--j-text-2)!important;
  font-size:.86rem!important;
  font-weight:500!important;
}
[data-testid="stSelectbox"] [role="option"],
[data-testid="stMultiSelect"] [role="option"]{
  color:var(--j-text)!important;
  background:var(--j-surface-2)!important;
}
[data-testid="stSelectbox"] [role="option"]:hover,
[data-testid="stMultiSelect"] [role="option"]:hover{
  background:var(--j-surface-3)!important;
}
div.stButton>button:disabled,
div[data-testid="stFormSubmitButton"]>button:disabled,
[data-testid="stDownloadButton"] button:disabled{
  opacity:.48!important;
  cursor:not-allowed!important;
  border-color:var(--j-line)!important;
}
[data-testid="stProgressBar"]{padding:.15rem 0}
[data-testid="stProgressBar"]>div{
  background:var(--j-surface-3)!important;
  border-radius:999px!important;
  overflow:hidden!important;
}
[data-testid="stProgressBar"]>div>div{border-radius:999px!important}
[data-testid="stCode"]{
  border:1px solid var(--j-line)!important;
  border-radius:var(--j-r-panel)!important;
  background:var(--j-surface-2)!important;
}
[data-testid="stNotification"],[data-testid="stAlert"]{
  padding:12px 15px!important;
}
[data-testid="stDataFrame"],[data-testid="stDataEditor"]{
  width:100%!important;
  min-width:0!important;
}
/* Small-screen layout: keep sidebar status in document flow and preserve touch scrolling. */
@media(max-width:760px){
  [data-testid="stSidebar"] .jarvis-sidebar-status{
    position:static!important;
    width:auto!important;
    margin:18px 0 4px!important;
  }
  [data-testid="stSidebar"] [data-testid="stVerticalBlock"]{
    padding-bottom:12px!important;
  }
  [data-testid="stTabs"] [role="tablist"]{
    scrollbar-width:thin;
    -webkit-overflow-scrolling:touch;
    overscroll-behavior-x:contain;
  }
  [data-testid="stTabs"] button[role="tab"]{
    flex:0 0 auto!important;
    min-width:max-content!important;
    padding-left:12px!important;
    padding-right:12px!important;
  }
  [data-testid="stDataFrame"],[data-testid="stDataEditor"],[data-testid="stTable"]{
    max-width:100%!important;
    overflow-x:auto!important;
    -webkit-overflow-scrolling:touch!important;
  }
  [data-testid="stMetric"]{min-width:0!important}
  [data-testid="stMetricValue"]{overflow-wrap:anywhere!important}
  [data-testid="stExpander"] summary{
    min-height:46px!important;
    align-items:center!important;
  }
}

@media(max-width:760px){
  [data-testid="stForm"]{padding:12px!important}
  [data-testid="stDataFrame"],[data-testid="stDataEditor"]{
    max-width:calc(100vw - 28px)!important;
  }
  [data-testid="stWidgetLabel"] p{font-size:.84rem!important}
  div.stButton>button,
  div[data-testid="stFormSubmitButton"]>button,
  [data-testid="stDownloadButton"] button{
    min-height:44px!important;
  }
}


/* Navigation hierarchy and active-page treatment. */
[data-testid="stSidebar"] [data-testid="stButton"]{width:100%}
[data-testid="stSidebar"] [data-testid="stButton"]>button{
  position:relative!important;
  display:flex!important;
  align-items:center!important;
  gap:10px!important;
  min-height:44px!important;
  padding:0 13px!important;
  margin:1px 0!important;
  border-radius:9px!important;
  font-size:.9rem!important;
  font-weight:500!important;
  letter-spacing:0!important;
  transition:background .14s ease,border-color .14s ease,color .14s ease!important;
}
[data-testid="stSidebar"] [data-testid="stButton"]>button[kind="primary"]{
  color:var(--j-text)!important;
  background:var(--j-accent-soft)!important;
  border:1px solid color-mix(in srgb,var(--j-accent) 32%,transparent)!important;
  box-shadow:inset 3px 0 0 var(--j-accent)!important;
  font-weight:650!important;
}
[data-testid="stSidebar"] [data-testid="stButton"]>button[kind="secondary"]{
  border-color:transparent!important;
}
[data-testid="stSidebar"] [data-testid="stButton"]>button[kind="secondary"]:hover{
  color:var(--j-text)!important;
  background:var(--j-surface-2)!important;
  border-color:var(--j-line)!important;
}
[data-testid="stSidebar"] .jarvis-nav-label{
  margin:17px 9px 7px!important;
  padding:0 2px!important;
  color:var(--j-muted)!important;
}
[data-testid="stSidebar"] .jarvis-sidebar-brand{
  padding:8px 9px 17px!important;
  margin-bottom:13px!important;
}
[data-testid="stSidebar"] .jarvis-sidebar-logo{
  width:38px;height:38px;border-radius:11px;
}
[data-testid="stSidebar"] .jarvis-sidebar-name{
  font-size:1.02rem;letter-spacing:.13em;
}
[data-testid="stSidebar"] .jarvis-sidebar-subtitle{
  font-size:.74rem;letter-spacing:.01em;
}
[data-testid="stSidebar"] [data-testid="stButton"]>button:focus-visible{
  outline:2px solid var(--j-accent)!important;
  outline-offset:2px!important;
}
@media(max-width:760px){
  [data-testid="stSidebar"] [data-testid="stButton"]>button{
    min-height:46px!important;padding:0 14px!important;
  }
  [data-testid="stSidebar"] .jarvis-nav-label{margin-top:14px!important}
}


/* Shared page title and section hierarchy. */
[data-testid="stHeading"]:has(h1){
  padding:0 0 13px!important;
  margin:0 0 5px!important;
  border-bottom:1px solid var(--j-line)!important;
}
[data-testid="stHeading"]:has(h1) h1{
  max-width:1100px;
  overflow-wrap:anywhere;
  text-wrap:balance;
}
[data-testid="stHeading"]:has(h2){
  padding:0 0 7px!important;
  margin:1.55rem 0 .45rem!important;
  border-bottom:1px solid var(--j-line)!important;
}
[data-testid="stHeading"]:has(h3){margin-top:1.05rem!important}
[data-testid="stHeading"]+[data-testid="stCaptionContainer"]{
  margin-top:5px!important;
  margin-bottom:17px!important;
}
.jarvis-page-eyebrow{
  display:block;
  width:fit-content;
  max-width:100%;
  padding:4px 9px;
  margin:0 0 8px!important;
  border:1px solid color-mix(in srgb,var(--j-accent) 24%,transparent);
  border-radius:6px;
  background:var(--j-accent-soft);
  color:var(--j-accent)!important;
  line-height:1.25!important;
}
[data-testid="stMarkdownContainer"] h2{
  scroll-margin-top:90px;
}
@media(max-width:760px){
  [data-testid="stHeading"]:has(h1){padding-bottom:10px!important}
  [data-testid="stHeading"]:has(h1) h1{
    font-size:clamp(1.55rem,7vw,1.9rem)!important;
    line-height:1.18!important;
  }
  [data-testid="stHeading"]:has(h2){margin-top:1.25rem!important}
  [data-testid="stHeading"]+[data-testid="stCaptionContainer"]{
    margin-bottom:13px!important;
  }
}

/* Shared panel, card and empty-state treatment. */
.jarvis-home-stage,.jarvis-saas-option,.jarvis-evidence-card,
.jarvis-kpi,.jarvis-summary-metric,.jarvis-data-note,
.jarvis-empty-state,.jarvis-empty{
  box-sizing:border-box;
  min-width:0;
  border-radius:var(--j-r-panel);
}
.jarvis-home-stage,.jarvis-saas-option{
  background:var(--j-surface);
  border:1px solid var(--j-line);
  transition:border-color .15s ease,background .15s ease;
}
.jarvis-home-stage:hover,.jarvis-saas-option:hover{
  border-color:var(--j-line-strong);
  background:var(--j-surface-2);
}
.jarvis-evidence-card{
  padding:15px 17px;
  margin:9px 0;
  overflow-wrap:anywhere;
}
.jarvis-empty-state,.jarvis-empty{
  display:flex;
  flex-direction:column;
  align-items:center;
  justify-content:center;
  gap:7px;
  min-height:112px;
  padding:22px 18px;
  line-height:1.55;
  text-align:center;
}
.jarvis-empty-state strong{
  font-size:.98rem;
  font-weight:650;
  line-height:1.35;
}
.jarvis-empty-state:not(:has(strong)){
  color:var(--j-muted);
}
.jarvis-data-note{
  padding:12px 15px;
  line-height:1.55;
  overflow-wrap:anywhere;
}
[data-testid="stVerticalBlockBorderWrapper"]{
  padding:clamp(12px,1.8vw,20px)!important;
}
[data-testid="stExpander"]{
  overflow:hidden;
}
[data-testid="stExpander"] [data-testid="stVerticalBlock"]{
  gap:.75rem;
}
@media(max-width:760px){
  .jarvis-home-stage,.jarvis-saas-option,.jarvis-evidence-card{
    padding:13px!important;
    margin:7px 0!important;
  }
  .jarvis-empty-state,.jarvis-empty{
    min-height:96px;
    padding:18px 13px;
  }
  [data-testid="stVerticalBlockBorderWrapper"]{
    padding:12px!important;
  }
}


/* Final responsive pass: consistent content width and safe mobile overflow. */
[data-testid="stMainBlockContainer"]{
  width:100%;
  max-width:1600px;
  min-width:0;
  margin-inline:auto;
  box-sizing:border-box;
}
[data-testid="stVerticalBlock"],[data-testid="stHorizontalBlock"],
[data-testid="column"],[data-testid="stElementContainer"]{
  min-width:0;
}
[data-testid="stMarkdownContainer"],
[data-testid="stCaptionContainer"]{
  overflow-wrap:anywhere;
}
img,svg,canvas,iframe{
  max-width:100%;
}
@media(min-width:761px){
  [data-testid="stMainBlockContainer"]{
    padding-left:clamp(22px,3vw,48px)!important;
    padding-right:clamp(22px,3vw,48px)!important;
  }
}
@media(max-width:760px){
  [data-testid="stMainBlockContainer"]{
    padding-left:14px!important;
    padding-right:14px!important;
  }
  [data-testid="stHorizontalBlock"]{
    flex-wrap:wrap!important;
    gap:12px!important;
  }
  [data-testid="stHorizontalBlock"]>[data-testid="column"]{
    min-width:min(100%,260px)!important;
    flex:1 1 100%!important;
    width:100%!important;
  }
  [data-testid="stPlotlyChart"],[data-testid="stVegaLiteChart"],
  [data-testid="stDeckGlChart"]{
    width:100%!important;
    max-width:100%!important;
    overflow:hidden!important;
  }
  [data-testid="stMarkdownContainer"] pre{
    max-width:100%;
    overflow-x:auto;
    -webkit-overflow-scrolling:touch;
  }
}
@media(max-width:380px){
  [data-testid="stMainBlockContainer"]{
    padding-left:10px!important;
    padding-right:10px!important;
  }
  [data-testid="stSidebar"] [data-testid="stButton"]>button{
    padding-left:10px!important;
    padding-right:10px!important;
    font-size:.86rem!important;
  }
  [data-testid="stMetricValue"]{
    font-size:clamp(1.15rem,7vw,1.65rem)!important;
  }
}



"""


def inject_jarvis_visual_system() -> None:
    """Az egyetlen globális stíluslap és a munkamenet témájának beinjektálása."""
    theme = str(st.session_state.get("jarvis_theme", "dark")).strip().lower()
    light_theme = ""
    if theme == "light":
        light_theme = """
        <style>
        :root{color-scheme:light;--j-bg:#f5f7fa;--j-surface:#ffffff;--j-surface-2:#eef2f7;--j-surface-3:#e3eaf3;--j-line:#dae1eb;--j-line-strong:#c5d0df;--j-text:#0f1a2a;--j-text-2:#44546b;--j-muted:#66768d;--j-accent:#0b6bcb;--j-accent-strong:#0759aa;--j-accent-soft:rgba(11,107,203,.10);--j-ok:#0f8a66;--j-warn:#9a6200;--j-danger:#c2334d;--j-fact:#0b6bcb;--j-hypothesis:#9a6200;--j-ai:#6d4ae0}
        [data-testid="stAppViewContainer"],[data-testid="stMain"],[data-testid="stMainBlockContainer"]{background:var(--j-bg)!important}
        [data-testid="stSidebar"]{background:var(--j-surface)!important}
        [data-testid="stChatMessage"]:has([data-testid="chatAvatarIcon-user"]){background:var(--j-accent-soft)!important}

        [data-testid="stMarkdownContainer"] code{background:var(--j-surface-3)!important;color:#174b7d!important}
        [data-testid="stSidebar"]{border-right-color:var(--j-line)!important}
        [data-testid="stSidebar"] div.stButton>button{color:var(--j-text-2)!important}
        [data-testid="stSidebar"] [data-testid="stButton"]>button[kind="primary"]{
          color:var(--j-text)!important;background:var(--j-accent-soft)!important;
          border-color:rgba(11,107,203,.28)!important;box-shadow:inset 3px 0 0 var(--j-accent)!important
        }
        [data-testid="stSidebar"] [data-testid="stButton"]>button[kind="secondary"]:hover{
          color:var(--j-text)!important;background:var(--j-surface-2)!important
        }
        [data-testid="stTextInput"] input,[data-testid="stTextArea"] textarea,
        [data-testid="stNumberInput"] input,[data-testid="stDateInput"] input,
        [data-testid="stTimeInput"] input,[data-testid="stSelectbox"] [data-baseweb="select"]>div,
        [data-testid="stMultiSelect"] [data-baseweb="select"]>div{
          background:var(--j-surface)!important;color:var(--j-text)!important;
          border-color:var(--j-line-strong)!important
        }
        div.stButton>button,div[data-testid="stFormSubmitButton"]>button,
        [data-testid="stDownloadButton"] button{
          color:var(--j-text)!important;background:var(--j-surface-2)!important;
          border-color:var(--j-line-strong)!important
        }
        div.stButton>button[kind="primary"],
        div[data-testid="stFormSubmitButton"]>button[kind="primary"]{
          color:#fff!important;background:var(--j-accent-strong)!important;
          border-color:var(--j-accent-strong)!important
        }
        [data-testid="stExpander"],[data-testid="stForm"],
        [data-testid="stVerticalBlockBorderWrapper"]{
          background:var(--j-surface)!important;border-color:var(--j-line)!important
        }
        [data-testid="stTabs"] button[role="tab"]{color:var(--j-muted)!important}
        [data-testid="stTabs"] button[role="tab"][aria-selected="true"]{color:var(--j-text)!important}
        [data-testid="stAlert"],[data-testid="stNotification"]{
          background:var(--j-surface-2)!important;border-color:var(--j-line)!important
        }
        [data-testid="stChatMessage"]{background:var(--j-surface)!important;border-color:var(--j-line)!important}
        [data-testid="stChatMessage"] p,[data-testid="stChatMessage"] li{color:var(--j-text)!important}
        [data-testid="stDataFrame"],[data-testid="stDataEditor"],[data-testid="stTable"],
        [data-testid="stPlotlyChart"]{border-color:var(--j-line)!important}
        .jarvis-page-eyebrow,.jarvis-eyebrow{color:var(--j-accent)!important}
        .jarvis-data-note{background:var(--j-surface-2)!important;color:var(--j-text-2)!important}
        [data-testid="stBottom"]{background:var(--j-bg)!important}
        [data-testid="stChatInput"]{background:var(--j-surface)!important;border-color:var(--j-line-strong)!important}
        [data-testid="stChatInput"] textarea{color:var(--j-text)!important}
        </style>
        """
    st.markdown(f"<style>{_CSS}</style>{light_theme}", unsafe_allow_html=True)


def render_workspace_eyebrow(label: str, streamlit_api=None) -> None:
    """Egységes, visszafogott oldalcímke, a bevett rövidítések megőrzésével."""
    ui = streamlit_api if streamlit_api is not None else st
    raw = str(label)[:100]
    acronyms = {
        "AI": "AI", "API": "API", "B2B": "B2B", "CRM": "CRM",
        "JARVIS": "JARVIS", "KPI": "KPI", "RBAC": "RBAC",
        "SAAS": "SaaS", "SQL": "SQL", "UI": "UI", "UX": "UX",
    }
    if raw.isupper():
        pretty = " / ".join(
            " ".join(acronyms.get(word, word.capitalize()) for word in part.strip().split())
            for part in raw.split("/")
        )
    else:
        pretty = raw
    ui.markdown(f'<div class="jarvis-page-eyebrow">{escape(pretty)}</div>', unsafe_allow_html=True)


def render_page_header(title: str, subtitle: str = "", eyebrow: str = "", streamlit_api=None) -> None:
    """Egységes oldalfej, szemantikus Streamlit-címmel és leírással."""
    ui = streamlit_api if streamlit_api is not None else st
    if eyebrow:
        render_workspace_eyebrow(eyebrow, ui)
    title_writer = getattr(ui, "title", None)
    if callable(title_writer):
        title_writer(str(title))
    else:
        ui.markdown(f"### {escape(str(title))}")
    if subtitle:
        caption_writer = getattr(ui, "caption", None)
        if callable(caption_writer):
            caption_writer(str(subtitle))
        else:
            ui.markdown(escape(str(subtitle)))


def render_nav_label(label: str) -> None:
    """Accessible group heading for the workspace navigation."""
    safe_label = escape(str(label or "").strip()[:40])
    if not safe_label:
        return
    st.markdown(
        f'<div class="jarvis-nav-label" role="heading" aria-level="2">{safe_label}</div>',
        unsafe_allow_html=True,
    )


def status_pill(text: str, tone: str = "info") -> str:
    """HTML-jelvény állapothoz."""
    tone = tone if tone in {"ok", "warn", "danger", "info"} else "info"
    return f'<span class="jarvis-pill {tone}">{escape(str(text)[:60])}</span>'


def render_empty_state(title: str, hint: str = "", streamlit_api=None) -> None:
    """Üres állapot és rövid útmutatás."""
    ui = streamlit_api if streamlit_api is not None else st
    ui.markdown(
        f'<div class="jarvis-empty-state"><strong>{escape(str(title))}</strong>'
        f'{escape(str(hint))}</div>',
        unsafe_allow_html=True,
    )



def render_summary_metrics(metrics, streamlit_api=None, min_card_width: int = 180) -> None:
    """Render accessible, responsive summary cards with consistent spacing."""
    ui = streamlit_api if streamlit_api is not None else st
    try:
        compact = not isinstance(min_card_width, bool) and int(min_card_width) < 180
    except (TypeError, ValueError):
        compact = False
    grid_class = "jarvis-summary-grid jarvis-summary-grid-compact" if compact else "jarvis-summary-grid"
    cards = []
    for item in metrics or []:
        if not isinstance(item, (tuple, list)) or len(item) < 2:
            continue
        label, value = item[0], item[1]
        safe_label = escape(str(label or "")[:120])
        safe_value = escape("—" if value is None else str(value)[:100])
        cards.append(
            '<article class="jarvis-summary-metric">'
            f'<div class="jarvis-summary-label">{safe_label}</div>'
            f'<div class="jarvis-summary-value">{safe_value}</div>'
            '</article>'
        )
    if cards:
        ui.markdown(
            f'<section class="{grid_class}" role="group" aria-label="Összefoglaló mutatók">'
            + "".join(cards)
            + '</section>',
            unsafe_allow_html=True,
        )



def hide_chat_composer(streamlit_api=None) -> None:
    """Hide Streamlit's global chat composer on non-chat workspaces."""
    ui = streamlit_api if streamlit_api is not None else st
    ui.markdown('<style>[data-testid="stBottom"]{display:none!important}</style>', unsafe_allow_html=True)
