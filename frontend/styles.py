"""HackForge Design System — crisp typography, lively high-contrast palette, and purposeful micro-interactions."""

HACKFORGE_CSS = """
<link rel="preconnect" href="https://fonts.googleapis.com">
<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link href="https://fonts.googleapis.com/css2?family=JetBrains+Mono:wght@400;500;600;700&family=Plus+Jakarta+Sans:wght@400;500;600;700;800&display=swap" rel="stylesheet">

<style>
:root {
  --hf-bg: #F6F8FC;
  --hf-surface: #FFFFFF;
  --hf-surface-soft: #F1F5F9;
  --hf-border: #E2E8F0;
  --hf-border-strong: #CBD5E1;
  --hf-ink: #0F172A;
  --hf-ink-secondary: #334155;
  --hf-ink-muted: #475569;

  --hf-cobalt: #2563EB;
  --hf-cobalt-hover: #1D4ED8;
  --hf-cobalt-soft: #EFF6FF;
  --hf-cobalt-border: #BFDBFE;

  --hf-indigo: #4F46E5;
  --hf-indigo-soft: #EEF2FF;
  --hf-indigo-border: #C7D2FE;

  --hf-emerald: #059669;
  --hf-emerald-soft: #ECFDF5;
  --hf-emerald-border: #A7F3D0;

  --hf-amber: #D97706;
  --hf-amber-soft: #FFFBEB;
  --hf-amber-border: #FDE68A;

  --hf-coral: #E11D48;
  --hf-coral-soft: #FFF1F2;
  --hf-coral-border: #FECDD3;

  --hf-shadow-sm: 0 1px 2px rgba(15, 23, 42, 0.04), 0 2px 8px rgba(15, 23, 42, 0.03);
  --hf-shadow-md: 0 4px 12px rgba(15, 23, 42, 0.06), 0 1px 3px rgba(15, 23, 42, 0.04);
  --hf-shadow-hover: 0 10px 24px rgba(37, 99, 235, 0.09), 0 2px 6px rgba(15, 23, 42, 0.04);
}

/* Crisp font rendering — zero blurry aliasing */
html, body, .stApp {
  font-family: 'Plus Jakarta Sans', -apple-system, BlinkMacSystemFont, 'Segoe UI', sans-serif !important;
  color: var(--hf-ink) !important;
  background-color: var(--hf-bg) !important;
  -webkit-font-smoothing: antialiased;
  -moz-osx-font-smoothing: grayscale;
  text-rendering: optimizeLegibility;
}

/* Generous, comfortable reading scale */
.stApp p,
.stApp li,
.stMarkdown p,
.stMarkdown li {
  font-size: 16.5px !important;
  line-height: 1.62 !important;
  color: var(--hf-ink-secondary);
}

code, pre, .stCode, .hf-mono {
  font-family: 'JetBrains Mono', ui-monospace, SFMono-Regular, Menlo, monospace !important;
  font-variant-ligatures: none;
}

/* Clean layout spacing */
.block-container {
  max-width: 1380px !important;
  padding-top: 1.4rem !important;
  padding-bottom: 3.5rem !important;
  padding-left: 2.2rem !important;
  padding-right: 2.2rem !important;
}

header[data-testid="stHeader"] {
  background: rgba(246, 248, 252, 0.92) !important;
  border-bottom: 1px solid var(--hf-border);
}

/* Sidebar styling */
section[data-testid="stSidebar"] {
  background-color: #FFFFFF !important;
  border-right: 1px solid var(--hf-border) !important;
}
section[data-testid="stSidebar"] .stMarkdown p,
section[data-testid="stSidebar"] label {
  font-size: 15px !important;
}

/* Native Streamlit inputs & labels enlarged & sharpened */
.stTextInput label,
.stTextArea label,
.stSelectbox label,
.stRadio label {
  font-size: 15.5px !important;
  font-weight: 600 !important;
  color: var(--hf-ink) !important;
  margin-bottom: 0.3rem !important;
}

.stTextInput input,
.stTextArea textarea,
.stSelectbox div[data-baseweb="select"] > div {
  font-family: 'Plus Jakarta Sans', sans-serif !important;
  font-size: 16px !important;
  color: var(--hf-ink) !important;
  background-color: #FFFFFF !important;
  border: 1.5px solid var(--hf-border-strong) !important;
  border-radius: 10px !important;
  transition: border-color 180ms ease, box-shadow 180ms ease !important;
}

.stTextInput input:focus,
.stTextArea textarea:focus {
  border-color: var(--hf-cobalt) !important;
  box-shadow: 0 0 0 3px rgba(37, 99, 235, 0.14) !important;
}

/* Native Buttons with tactile micro-interaction */
.stButton > button,
.stDownloadButton > button {
  font-family: 'Plus Jakarta Sans', sans-serif !important;
  font-size: 15.5px !important;
  font-weight: 600 !important;
  border-radius: 10px !important;
  padding: 0.58rem 1.15rem !important;
  border: 1px solid var(--hf-border-strong) !important;
  transition: transform 160ms cubic-bezier(0.2, 0.8, 0.2, 1),
              box-shadow 180ms ease,
              background-color 180ms ease,
              border-color 180ms ease !important;
}

.stButton > button:hover,
.stDownloadButton > button:hover {
  transform: translateY(-1px);
  box-shadow: var(--hf-shadow-sm);
  border-color: var(--hf-cobalt) !important;
}

.stButton > button:active,
.stDownloadButton > button:active {
  transform: translateY(0px) scale(0.985) !important;
}

.stButton > button[kind="primary"] {
  background: linear-gradient(135deg, #2563EB 0%, #4F46E5 100%) !important;
  color: #FFFFFF !important;
  border: none !important;
  box-shadow: 0 4px 14px rgba(37, 99, 235, 0.28) !important;
  font-size: 16.5px !important;
  padding: 0.72rem 1.35rem !important;
}

.stButton > button[kind="primary"]:hover {
  background: linear-gradient(135deg, #1D4ED8 0%, #4338CA 100%) !important;
  box-shadow: 0 8px 20px rgba(37, 99, 235, 0.34) !important;
}

/* Native Tabs elevated into Studio Pill Bar */
.stTabs [data-baseweb="tab-list"] {
  gap: 8px;
  background: #FFFFFF;
  padding: 6px;
  border-radius: 14px;
  border: 1px solid var(--hf-border);
  box-shadow: var(--hf-shadow-sm);
  margin-bottom: 1.1rem;
}

.stTabs [data-baseweb="tab"] {
  font-family: 'Plus Jakarta Sans', sans-serif !important;
  font-size: 16px !important;
  font-weight: 600 !important;
  color: var(--hf-ink-muted) !important;
  border-radius: 10px !important;
  padding: 10px 18px !important;
  transition: background-color 160ms ease, color 160ms ease !important;
}

.stTabs [data-baseweb="tab"]:hover {
  color: var(--hf-ink) !important;
  background-color: var(--hf-surface-soft) !important;
}

.stTabs [aria-selected="true"] {
  background-color: var(--hf-cobalt-soft) !important;
  color: var(--hf-cobalt) !important;
}

.stTabs [data-baseweb="tab-highlight"],
.stTabs [data-baseweb="tab-border"] {
  display: none !important;
}

/* Animations */
@keyframes hfFadeSlideUp {
  0% {
    opacity: 0;
    transform: translate3d(0, 10px, 0);
  }
  100% {
    opacity: 1;
    transform: translate3d(0, 0, 0);
  }
}

@keyframes hfPulseRing {
  0% {
    box-shadow: 0 0 0 0 rgba(37, 99, 235, 0.45);
  }
  70% {
    box-shadow: 0 0 0 9px rgba(37, 99, 235, 0);
  }
  100% {
    box-shadow: 0 0 0 0 rgba(37, 99, 235, 0);
  }
}

@keyframes hfShimmer {
  0% {
    background-position: -200% 0;
  }
  100% {
    background-position: 200% 0;
  }
}

@keyframes hfGaugeStroke {
  from {
    stroke-dashoffset: 251.2;
  }
}

/* Component Primitives */
.hf-animate-in {
  animation: hfFadeSlideUp 380ms cubic-bezier(0.16, 1, 0.3, 1) both;
}

.hf-topbar {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 16px;
  background: var(--hf-surface);
  border: 1px solid var(--hf-border);
  border-radius: 16px;
  padding: 18px 24px;
  box-shadow: var(--hf-shadow-sm);
  margin-bottom: 1.35rem;
}

.hf-brand-wrap {
  display: flex;
  align-items: center;
  gap: 14px;
}

.hf-brand-logo {
  width: 44px;
  height: 44px;
  border-radius: 12px;
  background: linear-gradient(135deg, #2563EB 0%, #4F46E5 100%);
  display: flex;
  align-items: center;
  justify-content: center;
  box-shadow: 0 4px 12px rgba(37, 99, 235, 0.25);
  flex-shrink: 0;
}

.hf-brand-title {
  font-size: 26px;
  font-weight: 800;
  letter-spacing: -0.03em;
  color: var(--hf-ink);
  line-height: 1.15;
  margin: 0;
}

.hf-brand-sub {
  font-size: 15px;
  font-weight: 500;
  color: var(--hf-ink-muted);
  margin: 2px 0 0 0;
}

.hf-status-strip {
  display: flex;
  align-items: center;
  gap: 10px;
  flex-wrap: wrap;
}

.hf-pill {
  display: inline-flex;
  align-items: center;
  gap: 7px;
  padding: 6px 13px;
  border-radius: 999px;
  font-size: 14px;
  font-weight: 600;
  border: 1px solid var(--hf-border);
  background: var(--hf-surface-soft);
  color: var(--hf-ink-secondary);
  font-variant-numeric: tabular-nums;
}

.hf-pill-emerald {
  background: var(--hf-emerald-soft);
  border-color: var(--hf-emerald-border);
  color: #065F46;
}

.hf-pill-cobalt {
  background: var(--hf-cobalt-soft);
  border-color: var(--hf-cobalt-border);
  color: #1E40AF;
}

.hf-pill-amber {
  background: var(--hf-amber-soft);
  border-color: var(--hf-amber-border);
  color: #92400E;
}

.hf-pill-coral {
  background: var(--hf-coral-soft);
  border-color: var(--hf-coral-border);
  color: #9F1239;
}

.hf-pill-indigo {
  background: var(--hf-indigo-soft);
  border-color: var(--hf-indigo-border);
  color: #3730A3;
}

.hf-dot {
  width: 8px;
  height: 8px;
  border-radius: 50%;
  display: inline-block;
}

.hf-dot-emerald { background: var(--hf-emerald); }
.hf-dot-amber { background: var(--hf-amber); }
.hf-dot-cobalt { background: var(--hf-cobalt); animation: hfPulseRing 1.6s infinite; }

.hf-card {
  background: var(--hf-surface);
  border: 1px solid var(--hf-border);
  border-radius: 16px;
  padding: 22px 24px;
  box-shadow: var(--hf-shadow-sm);
  margin-bottom: 16px;
  transition: transform 200ms cubic-bezier(0.2, 0.8, 0.2, 1),
              box-shadow 200ms ease,
              border-color 200ms ease;
}

.hf-card:hover {
  transform: translateY(-2px);
  box-shadow: var(--hf-shadow-hover);
  border-color: var(--hf-cobalt-border);
}

.hf-card-static {
  background: var(--hf-surface);
  border: 1px solid var(--hf-border);
  border-radius: 16px;
  padding: 22px 24px;
  box-shadow: var(--hf-shadow-sm);
  margin-bottom: 16px;
}

.hf-section-kicker {
  font-size: 13px;
  font-weight: 700;
  text-transform: uppercase;
  letter-spacing: 0.08em;
  color: var(--hf-cobalt);
  margin-bottom: 6px;
}

.hf-card-title {
  font-size: 20px;
  font-weight: 700;
  letter-spacing: -0.015em;
  color: var(--hf-ink);
  margin: 0 0 10px 0;
  line-height: 1.3;
}

.hf-body {
  font-size: 16.5px;
  line-height: 1.62;
  color: var(--hf-ink-secondary);
  margin: 0;
}

/* Pipeline Stepper */
.hf-node-row {
  display: flex;
  align-items: flex-start;
  gap: 14px;
  padding: 15px 16px;
  border-radius: 13px;
  border: 1px solid var(--hf-border);
  background: var(--hf-surface);
  margin-bottom: 10px;
  transition: all 220ms cubic-bezier(0.2, 0.8, 0.2, 1);
}

.hf-node-row.is-active {
  border-color: var(--hf-cobalt);
  background: linear-gradient(135deg, #FFFFFF 0%, #EFF6FF 100%);
  box-shadow: 0 6px 18px rgba(37, 99, 235, 0.12);
}

.hf-node-row.is-done {
  border-color: var(--hf-emerald-border);
  background: #FFFFFF;
}

.hf-node-badge {
  width: 34px;
  height: 34px;
  border-radius: 10px;
  display: flex;
  align-items: center;
  justify-content: center;
  font-family: 'JetBrains Mono', monospace;
  font-size: 13.5px;
  font-weight: 700;
  flex-shrink: 0;
  margin-top: 2px;
}

.hf-node-badge.queued {
  background: var(--hf-surface-soft);
  color: var(--hf-ink-muted);
  border: 1px solid var(--hf-border);
}

.hf-node-badge.active {
  background: var(--hf-cobalt);
  color: #FFFFFF;
  animation: hfPulseRing 1.5s infinite;
}

.hf-node-badge.done {
  background: var(--hf-emerald-soft);
  color: var(--hf-emerald);
  border: 1px solid var(--hf-emerald-border);
}

.hf-shimmer-bar {
  height: 5px;
  border-radius: 999px;
  margin-top: 10px;
  background: linear-gradient(90deg, #DBEAFE 0%, #2563EB 45%, #4F46E5 55%, #DBEAFE 100%);
  background-size: 200% 100%;
  animation: hfShimmer 1.4s linear infinite;
}

.hf-pivot-banner {
  border: 1px solid var(--hf-amber-border);
  background: var(--hf-amber-soft);
  border-left: 4px solid var(--hf-amber);
  border-radius: 12px;
  padding: 14px 16px;
  margin: 12px 0;
  animation: hfFadeSlideUp 320ms ease both;
}

/* Blueprint Hero Card */
.hf-hero {
  background: linear-gradient(135deg, #FFFFFF 0%, #F8FAFF 65%, #EEF2FF 100%);
  border: 1px solid var(--hf-indigo-border);
  border-radius: 18px;
  padding: 26px 28px;
  box-shadow: var(--hf-shadow-md);
  margin-bottom: 1.25rem;
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 24px;
  flex-wrap: wrap;
}

.hf-hero-title {
  font-size: 31px;
  font-weight: 800;
  letter-spacing: -0.025em;
  color: var(--hf-ink);
  margin: 6px 0 8px 0;
  line-height: 1.18;
}

.hf-hero-tagline {
  font-size: 17.5px;
  font-weight: 500;
  color: var(--hf-ink-secondary);
  margin: 0 0 14px 0;
  line-height: 1.5;
  max-width: 780px;
}

/* Radial Novelty Gauge */
.hf-gauge-box {
  display: flex;
  align-items: center;
  gap: 16px;
  background: #FFFFFF;
  border: 1px solid var(--hf-border);
  border-radius: 16px;
  padding: 14px 20px;
  box-shadow: var(--hf-shadow-sm);
}

.hf-gauge-svg {
  width: 88px;
  height: 88px;
  transform: rotate(-90deg);
}

.hf-gauge-track {
  fill: none;
  stroke: #E2E8F0;
  stroke-width: 8.5;
}

.hf-gauge-arc {
  fill: none;
  stroke-width: 8.5;
  stroke-linecap: round;
  animation: hfGaugeStroke 900ms cubic-bezier(0.16, 1, 0.3, 1) forwards;
}

/* Feature Comparison Cards */
.hf-scope-in {
  background: linear-gradient(180deg, #FFFFFF 0%, #F0FDF9 100%);
  border: 1px solid var(--hf-emerald-border);
  border-top: 4px solid var(--hf-emerald);
  border-radius: 14px;
  padding: 18px 20px;
  margin-bottom: 12px;
}

.hf-scope-cut {
  background: linear-gradient(180deg, #FFFFFF 0%, #FFF5F7 100%);
  border: 1px solid var(--hf-coral-border);
  border-top: 4px solid var(--hf-coral);
  border-radius: 14px;
  padding: 18px 20px;
  margin-bottom: 12px;
}

/* HTTP Method Badges */
.hf-method {
  display: inline-block;
  font-family: 'JetBrains Mono', monospace;
  font-size: 13px;
  font-weight: 700;
  padding: 3px 10px;
  border-radius: 7px;
  min-width: 68px;
  text-align: center;
}
.hf-method-GET { background: #ECFDF5; color: #065F46; border: 1px solid #A7F3D0; }
.hf-method-POST { background: #EFF6FF; color: #1E40AF; border: 1px solid #BFDBFE; }
.hf-method-PUT { background: #FFFBEB; color: #92400E; border: 1px solid #FDE68A; }
.hf-method-DELETE { background: #FFF1F2; color: #9F1239; border: 1px solid #FECDD3; }

/* Competitor Card */
.hf-comp-row {
  display: flex;
  align-items: flex-start;
  justify-content: space-between;
  gap: 16px;
  padding: 16px 18px;
  background: #FFFFFF;
  border: 1px solid var(--hf-border);
  border-radius: 13px;
  margin-bottom: 10px;
  transition: transform 180ms ease, border-color 180ms ease, box-shadow 180ms ease;
}

.hf-comp-row:hover {
  transform: translateY(-2px);
  border-color: var(--hf-cobalt-border);
  box-shadow: var(--hf-shadow-sm);
}

.hf-comp-link {
  font-size: 17px;
  font-weight: 700;
  color: var(--hf-cobalt) !important;
  text-decoration: none !important;
}

.hf-comp-link:hover {
  text-decoration: underline !important;
}

/* Demo Script Timeline */
.hf-timeline-card {
  background: #FFFFFF;
  border: 1px solid var(--hf-border);
  border-left: 4px solid var(--hf-indigo);
  border-radius: 14px;
  padding: 18px 22px;
  margin-bottom: 12px;
  box-shadow: var(--hf-shadow-sm);
  transition: transform 180ms ease, box-shadow 180ms ease;
}

.hf-timeline-card:hover {
  transform: translateX(3px);
  box-shadow: var(--hf-shadow-md);
}

.hf-time-pill {
  font-family: 'JetBrains Mono', monospace;
  font-size: 13.5px;
  font-weight: 700;
  color: #3730A3;
  background: var(--hf-indigo-soft);
  border: 1px solid var(--hf-indigo-border);
  padding: 4px 11px;
  border-radius: 8px;
}

/* Task Checklist Item */
.hf-task-item {
  display: flex;
  align-items: flex-start;
  gap: 10px;
  padding: 10px 12px;
  background: var(--hf-surface-soft);
  border-radius: 10px;
  margin-bottom: 8px;
  font-size: 15.5px;
  color: var(--hf-ink-secondary);
  line-height: 1.5;
}
</style>
"""
