"""Hostel Management System - Streamlit web app.

Run with:  streamlit run app.py
Connects to hostel.db (SQLite) located next to this file.
Every SQLite connection enables PRAGMA foreign_keys = ON.
sqlite3.IntegrityError is caught in execute_write() and shown as st.error().
"""

from contextlib import closing
from datetime import date
from pathlib import Path

import pandas as pd
import plotly.graph_objects as go
import re
import sqlite3
import streamlit as st

DB_PATH = Path(__file__).resolve().parent / "hostel.db"
BRANCHES = ["CSE", "ISE", "ECE", "EEE", "MECH", "CIVIL"]
MONTH_RE = re.compile(r"\d{4}-(0[1-9]|1[0-2])")
PHONE_RE = re.compile(r"\d{10,13}")


# ------------------------------------------------------------- ui feedback
# Confirmations are queued so they survive the st.rerun() after each write.

def queue_feedback(message):
    """Queue a sleek success banner + toast for the next script run."""
    st.session_state.setdefault("_ui_feedback", []).append(message)


def flush_feedback():
    """Show queued st.success() banner and st.toast() with a checkmark."""
    for message in st.session_state.pop("_ui_feedback", []):
        st.success(f"✅ {message}")
        st.toast(message, icon="✅")


def kpi_card(label, value, icon, accent, glow, delay=0):
    """Animated glassmorphism stat card used in place of st.metric."""
    return f"""
    <div class="kpi-card" style="--accent:{accent};--glow:{glow};--delay:{delay:.2f}s">
        <div class="kpi-icon">{icon}</div>
        <div class="kpi-copy">
            <span class="kpi-label">{label}</span>
            <span class="kpi-value">{value}</span>
        </div>
        <span class="kpi-spark"></span>
    </div>
    """


def style_plotly(fig, height=330):
    """Shared dark/glass Plotly styling with smooth transitions."""
    fig.update_layout(
        template="plotly_dark",
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(0,0,0,0)",
        font=dict(family="Segoe UI, Inter, sans-serif", color="#dbe4ff", size=12),
        height=height,
        margin=dict(l=8, r=8, t=34, b=8),
        transition=dict(duration=900, easing="cubic-in-out"),
        hoverlabel=dict(
            bgcolor="rgba(14,19,42,.96)",
            bordercolor="#8b7bff",
            font_color="#ffffff",
        ),
        legend=dict(
            orientation="h", yanchor="bottom", y=1.03, x=0,
            font=dict(color="#c8d2f0"),
        ),
    )
    fig.update_xaxes(gridcolor="rgba(255,255,255,.06)", zeroline=False, showline=False)
    fig.update_yaxes(gridcolor="rgba(255,255,255,.06)", zeroline=False, showline=False)
    return fig


# Replay control shared by both animated figures.
REPLAY_MENU = [
    dict(
        type="buttons",
        showactive=False,
        y=1.18,
        x=1.0,
        xanchor="right",
        buttons=[dict(
            label="▶ Animate",
            method="animate",
            args=[["start", "final"], dict(
                frame=dict(duration=950, redraw=False),
                transition=dict(duration=950, easing="cubic-out"),
                fromcurrent=False,
            )],
        )],
    )
]


def render_occupancy_chart():
    """Stacked, animated block-wise occupancy bars from room_vacancy_view."""
    df = run_query(
        "SELECT block_name, COALESCE(SUM(occupied_beds), 0) AS occupied, "
        "COALESCE(SUM(available_beds), 0) AS available "
        "FROM room_vacancy_view GROUP BY block_name ORDER BY block_name"
    )
    if df.empty:
        st.info("No occupancy data available yet.")
        return

    blocks = df["block_name"].tolist()
    occupied = [int(v) for v in df["occupied"]]
    available = [int(v) for v in df["available"]]

    def bar(x, y, name, color):
        return go.Bar(
            x=x, y=y, name=name,
            marker=dict(color=color, line=dict(color="rgba(255,255,255,.35)", width=1)),
            hovertemplate=f"{name}: %{{y}} beds<extra>%{{x}}</extra>",
        )

    fig = go.Figure(
        data=[
            bar(blocks, occupied, "Occupied", "#8b7bff"),
            bar(blocks, available, "Available", "#34d8ff"),
        ]
    )
    fig.frames = [
        go.Frame(
            data=[
                bar(blocks, [0] * len(blocks), "Occupied", "#8b7bff"),
                bar(blocks, [0] * len(blocks), "Available", "#34d8ff"),
            ],
            name="start",
        ),
        go.Frame(
            data=[
                bar(blocks, occupied, "Occupied", "#8b7bff"),
                bar(blocks, available, "Available", "#34d8ff"),
            ],
            name="final",
        ),
    ]
    style_plotly(fig, height=330).update_layout(
        barmode="stack", updatemenus=REPLAY_MENU,
        hovermode="x unified",
    )
    st.plotly_chart(
        fig,
        width="stretch",
        config={"displaylogo": False, "modeBarButtonsToRemove": ["lasso2d", "select2d"]},
    )


def render_fee_chart():
    """Animated donut chart of Fee_Payments status counts."""
    df = run_query("SELECT status, COUNT(*) AS count FROM Fee_Payments GROUP BY status ORDER BY status")
    if df.empty:
        st.info("No fee records yet.")
        return

    labels = df["status"].tolist()
    values = [int(v) for v in df["count"]]
    palette = {"Paid": "#3ddc97", "Pending": "#ff8fab"}
    colors = [palette.get(label, "#8b7bff") for label in labels]

    def pie(rotation):
        return go.Pie(
            labels=labels, values=values, hole=0.66, rotation=rotation, sort=False,
            marker=dict(colors=colors, line=dict(color="#0b1024", width=2)),
            pull=[0.035] * len(labels),
            textinfo="label+percent",
            hovertemplate="%{label}: %{value} records (%{percent})<extra></extra>",
        )

    fig = go.Figure(pie(rotation=200))
    fig.frames = [
        go.Frame(data=[pie(rotation=0)], name="start"),
        go.Frame(data=[pie(rotation=200)], name="final"),
    ]
    style_plotly(fig, height=330).update_layout(
        updatemenus=REPLAY_MENU,
        showlegend=True,
        legend=dict(orientation="h", yanchor="bottom", y=-0.06, x=0.5, xanchor="center",
                    font=dict(color="#c8d2f0")),
    )
    fig.add_annotation(
        text=f"<b>{sum(values):,}</b><br><span style='font-size:11px'>records</span>",
        x=0.5, y=0.5, showarrow=False, font=dict(size=28, color="#eef2ff"),
    )
    st.plotly_chart(
        fig,
        width="stretch",
        config={"displaylogo": False, "modeBarButtonsToRemove": ["lasso2d", "select2d"]},
    )


st.set_page_config(page_title="Hostel Management System", page_icon="🏨", layout="wide")

APP_CSS = r"""
<style>
:root {
  --glass-line: rgba(255,255,255,.12);
  --txt: #eaf0ff;
  --muted: #98a6cf;
}
/* ---------- app canvas ---------- */
[data-testid="stAppViewContainer"] {
  background:
    radial-gradient(900px 520px at 8% -10%, rgba(109,94,252,.26), transparent 62%),
    radial-gradient(820px 520px at 96% 4%, rgba(0,212,255,.17), transparent 62%),
    radial-gradient(760px 520px at 55% 110%, rgba(255,105,180,.11), transparent 62%),
    #070b18;
  color: var(--txt);
}
[data-testid="stAppViewContainer"] h1,
[data-testid="stAppViewContainer"] h2,
[data-testid="stAppViewContainer"] h3,
[data-testid="stAppViewContainer"] [data-testid="stMarkdownContainer"],
[data-testid="stAppViewContainer"] label {
  color: var(--txt) !important;
}
[data-testid="stAppViewContainer"] h1 {
  font-size: 2rem !important;
  font-weight: 800 !important;
  background: linear-gradient(90deg, #ffffff, #a9c4ff);
  -webkit-background-clip: text;
  background-clip: text;
  -webkit-text-fill-color: transparent;
}
[data-testid="stAppViewContainer"] h2 {
  display: flex; align-items: center; gap: 10px;
  font-weight: 700 !important; letter-spacing: .2px;
}
[data-testid="stAppViewContainer"] h2::before {
  content: ""; width: 4px; height: 22px; border-radius: 6px;
  background: linear-gradient(180deg, #8b7bff, #34d8ff);
  box-shadow: 0 0 14px rgba(139,123,255,.55);
}
[data-testid="stCaptionContainer"] { color: var(--muted) !important; }

/* ---------- staggered fade-in / slide-up for blocks ---------- */
[data-testid="stAppViewContainer"] [data-testid="stVerticalBlock"] > div {
  animation: rise .65s cubic-bezier(.22,.82,.24,1) both;
}
[data-testid="stAppViewContainer"] [data-testid="stVerticalBlock"] > div:nth-child(1) { animation-delay: .03s; }
[data-testid="stAppViewContainer"] [data-testid="stVerticalBlock"] > div:nth-child(2) { animation-delay: .10s; }
[data-testid="stAppViewContainer"] [data-testid="stVerticalBlock"] > div:nth-child(3) { animation-delay: .17s; }
[data-testid="stAppViewContainer"] [data-testid="stVerticalBlock"] > div:nth-child(4) { animation-delay: .24s; }
[data-testid="stAppViewContainer"] [data-testid="stVerticalBlock"] > div:nth-child(5) { animation-delay: .31s; }
[data-testid="stAppViewContainer"] [data-testid="stVerticalBlock"] > div:nth-child(6) { animation-delay: .38s; }
[data-testid="stAppViewContainer"] [data-testid="stVerticalBlock"] > div:nth-child(7) { animation-delay: .45s; }
[data-testid="stAppViewContainer"] [data-testid="stVerticalBlock"] > div:nth-child(n+8) { animation-delay: .52s; }
@keyframes rise {
  from { opacity: 0; transform: translateY(24px) scale(.985); }
  to   { opacity: 1; transform: translateY(0) scale(1); }
}

/* ---------- animated gradient header banner ---------- */
.hero-banner {
  position: relative; overflow: hidden;
  display: flex; align-items: center; justify-content: space-between; gap: 24px;
  padding: 28px 34px; border-radius: 24px;
  background: linear-gradient(120deg,#121b3d 0%,#392368 32%,#0a3b56 66%,#121b3d 100%);
  background-size: 300% 300%;
  border: 1px solid rgba(255,255,255,.16);
  box-shadow: 0 24px 60px rgba(0,0,0,.42), inset 0 1px 0 rgba(255,255,255,.10);
  backdrop-filter: blur(12px);
  animation: gradientShift 14s ease infinite, rise .85s cubic-bezier(.22,.82,.24,1) both;
}
.hero-banner::after {
  content: ""; position: absolute; inset: 0; pointer-events: none;
  background: linear-gradient(110deg, transparent 32%, rgba(255,255,255,.12) 49%, transparent 66%);
  transform: translateX(-110%);
  animation: shimmer 7s ease-in-out infinite;
}
@keyframes gradientShift {
  0% { background-position: 0% 50%; }
  50% { background-position: 100% 50%; }
  100% { background-position: 0% 50%; }
}
@keyframes shimmer {
  0%, 55% { transform: translateX(-110%); }
  85%, 100% { transform: translateX(110%); }
}
.hero-eyebrow {
  font-size: 11px; letter-spacing: 3px; text-transform: uppercase;
  color: #b9c8ff; font-weight: 700; margin-bottom: 8px;
}
.hero-title { font-size: 30px !important; font-weight: 800 !important; margin: 0 !important; line-height: 1.15 !important; }
.hero-title span { color: #7ce9ff; }
.hero-sub { margin: 8px 0 0 !important; color: #c6d2f5 !important; font-size: 14px; }
.hero-pill {
  flex-shrink: 0; display: flex; align-items: center; gap: 9px;
  padding: 10px 16px; border-radius: 999px; font-size: 11px; font-weight: 800;
  letter-spacing: 1.4px; color: #dff9ec;
  background: rgba(61,220,151,.12); border: 1px solid rgba(61,220,151,.38);
  box-shadow: 0 8px 24px rgba(0,0,0,.25);
}
.pulse-dot {
  width: 9px; height: 9px; border-radius: 50%; background: #3ddc97;
  box-shadow: 0 0 0 0 rgba(61,220,151,.7); animation: pulse 1.9s infinite;
}
@keyframes pulse {
  70% { box-shadow: 0 0 0 9px rgba(61,220,151,0); }
  100% { box-shadow: 0 0 0 0 rgba(61,220,151,0); }
}

/* ---------- animated KPI cards ---------- */
.kpi-card {
  position: relative; overflow: hidden;
  display: flex; align-items: center; gap: 14px;
  padding: 18px; border-radius: 18px; min-height: 104px;
  background: linear-gradient(145deg, rgba(255,255,255,.10), rgba(255,255,255,.025));
  border: 1px solid var(--glass-line); border-left: 4px solid var(--accent);
  box-shadow: 0 14px 34px rgba(0,0,0,.28), inset 0 1px 0 rgba(255,255,255,.08);
  backdrop-filter: blur(14px);
  animation: rise .75s cubic-bezier(.22,.82,.24,1) both;
  animation-delay: var(--delay, 0s);
  transition: transform .3s cubic-bezier(.2,.8,.2,1), box-shadow .3s ease, border-color .3s ease;
}
.kpi-card:hover {
  transform: translateY(-8px);
  border-color: var(--accent);
  box-shadow: 0 26px 52px rgba(0,0,0,.46), 0 0 30px var(--glow);
}
.kpi-icon {
  flex-shrink: 0; width: 46px; height: 46px; border-radius: 14px;
  display: grid; place-items: center; font-size: 22px;
  background: linear-gradient(145deg, var(--accent), rgba(255,255,255,.12));
  box-shadow: 0 8px 20px var(--glow);
  animation: float 4s ease-in-out infinite alternate;
  animation-delay: var(--delay, 0s);
}
@keyframes float { from { transform: translateY(0); } to { transform: translateY(-5px); } }
.kpi-copy { display: flex; flex-direction: column; gap: 2px; min-width: 0; }
.kpi-label {
  font-size: 11px; letter-spacing: 1.4px; text-transform: uppercase;
  color: var(--muted); font-weight: 700;
}
.kpi-value { font-size: 30px; font-weight: 800; color: #fff; line-height: 1.1; text-shadow: 0 0 24px var(--glow); }
.kpi-spark {
  position: absolute; right: -34px; top: -34px; width: 120px; height: 120px;
  border-radius: 50%; background: radial-gradient(circle, var(--glow), transparent 68%);
  opacity: .8; pointer-events: none;
}

/* ---------- sidebar ---------- */
section[data-testid="stSidebar"] {
  background: linear-gradient(180deg, rgba(17,23,48,.98), rgba(7,10,24,.99)) !important;
  border-right: 1px solid rgba(255,255,255,.08);
  box-shadow: 14px 0 44px rgba(0,0,0,.38);
}
section[data-testid="stSidebar"] [data-testid="stMarkdownContainer"] { color: var(--txt); }
.side-brand { padding: 4px 4px 18px; border-bottom: 1px solid rgba(255,255,255,.09); margin-bottom: 18px; }
.side-logo {
  width: 46px; height: 46px; border-radius: 14px; display: grid; place-items: center;
  font-size: 23px; margin-bottom: 12px;
  background: linear-gradient(145deg, #8b7bff, #00d4ff);
  box-shadow: 0 10px 26px rgba(109,94,252,.45);
  animation: float 4s ease-in-out infinite alternate;
}
.side-name { font-size: 18px; font-weight: 800; color: #fff; }
.side-tag { font-size: 11px; letter-spacing: 1.6px; text-transform: uppercase; color: #8fa3d6; }
.side-nav-label { font-size: 11px; letter-spacing: 2px; text-transform: uppercase; color: #7e8cb8; margin-bottom: 10px; }
section[data-testid="stSidebar"] [role="radiogroup"] { display: flex; flex-direction: column; gap: 7px; }
section[data-testid="stSidebar"] [role="radiogroup"] label {
  display: flex; align-items: center; gap: 10px;
  padding: 11px 14px; border-radius: 13px; cursor: pointer;
  background: rgba(255,255,255,.035);
  border: 1px solid rgba(255,255,255,.07);
  color: #b6c2e4 !important; font-weight: 600; font-size: 14px;
  box-shadow: inset 0 1px 0 rgba(255,255,255,.03);
  transition: transform .25s ease, background .25s ease, border-color .25s ease, box-shadow .25s ease, color .25s ease;
}
section[data-testid="stSidebar"] [role="radiogroup"] label div { color: inherit !important; }
section[data-testid="stSidebar"] [role="radiogroup"] label:hover {
  transform: translateX(5px);
  background: rgba(139,123,255,.14);
  border-color: rgba(139,123,255,.42);
  color: #fff !important;
  box-shadow: 0 10px 22px rgba(0,0,0,.28);
}
section[data-testid="stSidebar"] [role="radiogroup"] label[data-checked="true"],
section[data-testid="stSidebar"] [role="radiogroup"] label:has(input:checked) {
  background: linear-gradient(90deg, rgba(139,123,255,.38), rgba(52,216,255,.13));
  border-color: rgba(52,216,255,.52);
  color: #fff !important;
  box-shadow: 0 0 0 1px rgba(139,123,255,.22), 0 12px 26px rgba(0,0,0,.36);
}
section[data-testid="stSidebar"] [role="radiogroup"] label:nth-child(1)::before { content: "📊"; }
section[data-testid="stSidebar"] [role="radiogroup"] label:nth-child(2)::before { content: "🛏️"; }
section[data-testid="stSidebar"] [role="radiogroup"] label:nth-child(3)::before { content: "💰"; }
section[data-testid="stSidebar"] [role="radiogroup"] label:nth-child(4)::before { content: "🛠️"; }
section[data-testid="stSidebar"] [role="radiogroup"] label:nth-child(5)::before { content: "🧾"; }
.side-foot { margin-top: 26px; padding-top: 16px; border-top: 1px solid rgba(255,255,255,.08); font-size: 11px; color: #7584b0; }

/* ---------- forms, buttons, inputs, data ---------- */
[data-testid="stForm"] {
  background: rgba(255,255,255,.035); border: 1px solid rgba(255,255,255,.10) !important;
  border-radius: 18px; padding: 18px 18px 12px !important;
  box-shadow: 0 14px 32px rgba(0,0,0,.20); backdrop-filter: blur(8px);
}
[data-testid="stButton"] button, [data-testid="stFormSubmitButton"] button {
  background: linear-gradient(120deg, #7a69ff, #24c7f5) !important;
  color: #fff !important; border: 1px solid rgba(255,255,255,.22) !important;
  border-radius: 12px !important; font-weight: 700 !important;
  box-shadow: 0 10px 22px rgba(109,94,252,.30);
  transition: transform .25s cubic-bezier(.2,.8,.2,1), box-shadow .25s ease, filter .25s ease !important;
}
[data-testid="stButton"] button:hover, [data-testid="stFormSubmitButton"] button:hover {
  transform: translateY(-3px) scale(1.015); filter: brightness(1.09);
  box-shadow: 0 16px 30px rgba(109,94,252,.48), 0 0 22px rgba(52,216,255,.28);
}
[data-testid="stButton"] button:active, [data-testid="stFormSubmitButton"] button:active { transform: translateY(-1px) scale(.99); }
/* ---------- form controls: dark slate / white text / visible border ---------- */
[data-testid="stTextInput"] input,
[data-testid="stNumberInput"] input,
[data-testid="stTextArea"] textarea,
[data-testid="stDateInput"] input {
  background: #1e293b !important;
  color: #ffffff !important;
  -webkit-text-fill-color: #ffffff !important;
  caret-color: #ffffff !important;
  border: 1px solid #475569 !important;
  border-radius: 10px !important;
  box-shadow: none !important;
  transition: border-color .2s ease, box-shadow .2s ease !important;
}
/* placeholders (including the "Choose an option" selectbox prompt) */
[data-testid="stTextInput"] input::placeholder,
[data-testid="stNumberInput"] input::placeholder,
[data-testid="stTextArea"] textarea::placeholder,
[data-testid="stDateInput"] input::placeholder,
[data-testid="stSelectbox"] input::placeholder {
  color: #94a3b8 !important;
  -webkit-text-fill-color: #94a3b8 !important;
  opacity: 1 !important;
}
/* selectbox control (Streamlit 1.67 uses React Aria; older versions use baseweb) */
[data-testid="stSelectbox"] .react-aria-ComboBox > div,
[data-testid="stSelectbox"] [data-baseweb="select"] > div {
  background: #1e293b !important;
  border: 1px solid #475569 !important;
  border-radius: 10px !important;
  box-shadow: none !important;
  color: #ffffff !important;
}
[data-testid="stSelectbox"] input[role="combobox"],
[data-testid="stSelectbox"] [data-baseweb="select"] input,
[data-testid="stSelectbox"] [data-baseweb="select"] [data-id="select-box-value"],
[data-testid="stSelectbox"] [data-baseweb="select"] [data-id="select-box-placeholder"] {
  background: transparent !important;
  color: #ffffff !important;
  -webkit-text-fill-color: #ffffff !important;
  border: 0 !important;
  box-shadow: none !important;
}
[data-testid="stSelectbox"] button {
  background: transparent !important;
  color: #ffffff !important;
  border: 0 !important;
}
/* focus keeps the slate border and adds a soft halo */
[data-testid="stTextInput"] input:focus,
[data-testid="stNumberInput"] input:focus,
[data-testid="stTextArea"] textarea:focus,
[data-testid="stDateInput"] input:focus,
[data-testid="stSelectbox"] input[role="combobox"]:focus,
[data-testid="stSelectbox"] .react-aria-ComboBox > div:focus-within,
[data-testid="stSelectbox"] [data-baseweb="select"] > div:focus-within {
  border-color: #475569 !important;
  box-shadow: 0 0 0 3px rgba(148,163,184,.20) !important;
}
/* date input: visible segments, separators and calendar button */
[data-testid="stDateInputField"],
[data-testid="stDateInputFieldsScroller"] {
  background: #1e293b !important;
  color: #ffffff !important;
  border: 1px solid #475569 !important;
  border-radius: 10px !important;
}
[data-testid="stDateInput"] [role="spinbutton"],
[data-testid="stDateInput"] [data-type="literal"] {
  color: #ffffff !important;
  -webkit-text-fill-color: #ffffff !important;
}
[data-testid="stDateInputCalendarButton"] {
  background: #334155 !important;
  color: #ffffff !important;
  border: 1px solid #475569 !important;
  border-radius: 9px !important;
}
/* number input steppers */
[data-testid="stNumberInput"] button {
  background: #334155 !important;
  color: #ffffff !important;
  border-color: #475569 !important;
}
/* date-picker calendar popup */
[data-testid="stDateInputCalendar"] {
  background: #1e293b !important;
  color: #ffffff !important;
  border: 1px solid #475569 !important;
  border-radius: 12px !important;
  box-shadow: 0 20px 45px rgba(0,0,0,.50) !important;
}
[data-testid="stDateInputCalendar"] * { color: #ffffff !important; }
[data-testid="stDateInputCalendar"] button,
[data-testid="stDateInputCalendar"] [role="gridcell"] { background: transparent !important; }
[data-testid="stDateInputCalendar"] button:hover,
[data-testid="stDateInputCalendar"] [role="gridcell"]:hover,
[data-testid="stDateInputCalendar"] [role="gridcell"][aria-selected="true"],
[data-testid="stDateInputCalendar"] [role="gridcell"][data-selected="true"] {
  background: #475569 !important;
}
[data-testid="stDateInputCalendar"] [aria-disabled="true"] { color: #64748b !important; }
/* dropdown menu (rendered in a portal outside the app container) */
[data-testid="stSelectboxVirtualDropdown"],
[role="listbox"][data-rac] {
  background: #1e293b !important;
  color: #ffffff !important;
  border: 1px solid #475569 !important;
  border-radius: 10px !important;
  box-shadow: 0 16px 34px rgba(0,0,0,.45) !important;
}
[data-testid="stSelectboxVirtualDropdown"] [role="option"],
[role="listbox"][data-rac] [role="option"],
[data-testid="stSelectboxVirtualDropdown"] [data-item-hl] {
  background: transparent !important;
  color: #ffffff !important;
  -webkit-text-fill-color: #ffffff !important;
}
[data-testid="stSelectboxVirtualDropdown"] [role="option"]:hover,
[role="listbox"][data-rac] [role="option"]:hover {
  background: #334155 !important;
}
[data-testid="stSelectboxVirtualDropdown"] [role="option"][aria-selected="true"],
[data-testid="stSelectboxVirtualDropdown"] [role="option"][data-selected="true"],
[role="listbox"][data-rac] [role="option"][aria-selected="true"],
[role="listbox"][data-rac] [role="option"][data-selected="true"] {
  background: #475569 !important;
  color: #ffffff !important;
  -webkit-text-fill-color: #ffffff !important;
}
[data-testid="stDataFrame"] {
  border: 1px solid rgba(255,255,255,.10); border-radius: 16px; overflow: hidden;
  box-shadow: 0 16px 36px rgba(0,0,0,.30);
}
[data-testid="stContainer"] {
  background: linear-gradient(150deg, rgba(255,255,255,.065), rgba(255,255,255,.02));
  border: 1px solid rgba(255,255,255,.10) !important;
  border-radius: 18px !important; padding: 14px 16px !important;
  box-shadow: 0 16px 34px rgba(0,0,0,.26); backdrop-filter: blur(10px);
  transition: transform .3s ease, box-shadow .3s ease, border-color .3s ease;
}
[data-testid="stContainer"]:hover {
  transform: translateY(-4px); border-color: rgba(139,123,255,.45) !important;
  box-shadow: 0 24px 46px rgba(0,0,0,.38), 0 0 24px rgba(139,123,255,.14);
}
[data-testid="stAlert"] {
  border-radius: 14px !important;
  background: rgba(30,41,59,.88) !important;
  border: 1px solid #475569 !important;
  box-shadow: 0 12px 30px rgba(0,0,0,.28) !important;
  backdrop-filter: blur(10px) !important;
  animation: bannerIn .4s cubic-bezier(.22,.82,.24,1) both;
}
[data-testid="stAlert"] p,
[data-testid="stAlert"] [data-testid="stMarkdownContainer"] {
  color: #ffffff !important;
}
@keyframes bannerIn {
  from { opacity: 0; transform: translateY(-10px); }
  to   { opacity: 1; transform: translateY(0); }
}
hr { border-color: rgba(255,255,255,.10) !important; }

@media (prefers-reduced-motion: reduce) {
  *, *::before, *::after {
    animation-duration: .001ms !important; animation-iteration-count: 1 !important;
    transition-duration: .001ms !important;
  }
}
</style>
"""

HERO_HTML = """
<div class="hero-banner">
  <div>
    <div class="hero-eyebrow">Nightingale Hostel · Control Center</div>
    <div class="hero-title">Hostel Management <span>Suite</span></div>
    <p class="hero-sub">Occupancy, fees and maintenance — beautifully in sync.</p>
  </div>
  <div class="hero-pill"><span class="pulse-dot"></span> SYSTEM ONLINE</div>
</div>
"""

SIDEBAR_BRAND_HTML = """
<div class="side-brand">
  <div class="side-logo">🏨</div>
  <div class="side-name">Hostel HQ</div>
  <div class="side-tag">Nightingale Residence</div>
</div>
<div class="side-nav-label">Navigation</div>
"""

st.markdown(APP_CSS, unsafe_allow_html=True)
st.markdown(HERO_HTML, unsafe_allow_html=True)
flush_feedback()

# ---------------------------------------------------------------- utilities

def get_conn():
    """Open hostel.db and always enable FK enforcement."""
    conn = sqlite3.connect(DB_PATH)
    conn.execute("PRAGMA foreign_keys = ON")
    return conn


def ensure_db():
    """Build hostel.db from schema.sql + seed.sql if it is missing or empty."""
    ready = False
    if DB_PATH.exists():
        with closing(sqlite3.connect(DB_PATH)) as conn:
            ready = (
                conn.execute(
                    "SELECT COUNT(*) FROM sqlite_master "
                    "WHERE type='table' AND name='Students'"
                ).fetchone()[0]
                > 0
            )
    if ready:
        return
    with closing(sqlite3.connect(DB_PATH)) as conn:
        conn.execute("PRAGMA foreign_keys = ON")
        base = Path(__file__).resolve().parent
        conn.executescript((base / "schema.sql").read_text(encoding="utf-8"))
        conn.executescript((base / "seed.sql").read_text(encoding="utf-8"))
        conn.commit()


def _plain_params(params):
    """Convert numpy scalars from DataFrames to native Python for sqlite3."""
    return tuple(p.item() if hasattr(p, "item") else p for p in params)


def run_query(sql, params=()):
    """Run a SELECT and return a DataFrame (connection always closed)."""
    with closing(get_conn()) as conn:
        return pd.read_sql_query(sql, conn, params=_plain_params(params))


def scalar(sql, params=()):
    df = run_query(sql, params)
    if df.empty or pd.isna(df.iloc[0, 0]):
        return 0
    return df.iloc[0, 0]


def execute_write(sql, params=(), action="Save"):
    """Run an INSERT/UPDATE/DELETE with FK pragma on; friendly errors on failure."""
    with closing(get_conn()) as conn:
        try:
            conn.execute(sql, _plain_params(params))
            conn.commit()
            return True
        except sqlite3.Error as exc:
            conn.rollback()
            st.error(f"⚠️ {action} failed: {exc}")
            return False


def execute_write_many(statements, action="Save"):
    """Run several writes atomically with FK checks; roll back on failure."""
    with closing(get_conn()) as conn:
        try:
            for sql, params in statements:
                conn.execute(sql, _plain_params(params))
            conn.commit()
            return True
        except sqlite3.Error as exc:
            conn.rollback()
            st.error(f"⚠️ {action} failed: {exc}")
            return False


def students_df():
    return run_query(
        "SELECT usn, name, phone, branch, year, room_id FROM Students ORDER BY usn"
    )


ensure_db()


# ------------------------------------------------------------------ pages

def page_dashboard():
    st.title("📊 Dashboard")

    # Same four scalar queries as before, now shown as animated glass cards.
    total_students = scalar("SELECT COUNT(*) FROM Students")
    available_beds = scalar("SELECT COALESCE(SUM(available_beds), 0) FROM room_vacancy_view")
    pending_fees = scalar("SELECT COUNT(*) FROM Fee_Payments WHERE status = 'Pending'")
    open_complaints = scalar("SELECT COUNT(*) FROM Complaints WHERE status = 'Open'")

    kpis = [
        ("Total Students", total_students, "🎓", "#8b7bff", "rgba(139,123,255,.38)"),
        ("Available Beds", available_beds, "🛏️", "#34d8ff", "rgba(52,216,255,.36)"),
        ("Pending Fees", pending_fees, "💰", "#ff8fab", "rgba(255,143,171,.34)"),
        ("Open Complaints", open_complaints, "🛠️", "#3ddc97", "rgba(61,220,151,.34)"),
    ]
    cols = st.columns(4)
    for i, (label, value, icon, accent, glow) in enumerate(kpis):
        with cols[i]:
            st.markdown(
                kpi_card(label, value, icon, accent, glow, delay=0.10 * i),
                unsafe_allow_html=True,
            )

    st.markdown(
        '<div class="side-nav-label" style="margin-top:18px">Live insights · interactive charts</div>',
        unsafe_allow_html=True,
    )
    chart_cols = st.columns(2)
    with chart_cols[0]:
        st.caption("Block-wise occupancy")
        with st.container(border=True):
            render_occupancy_chart()
    with chart_cols[1]:
        st.caption("Fee collection status")
        with st.container(border=True):
            render_fee_chart()

    st.subheader("Room Vacancy (live, from room_vacancy_view)")
    df = run_query(
        "SELECT room_no, block_name, capacity, occupied_beds, available_beds "
        "FROM room_vacancy_view"
    )
    st.dataframe(df, width="stretch")


def page_room_allocation():
    st.title("🛏️ Room Allocation (CRUD)")

    st.subheader("Register a new student")
    with st.form("register_student"):
        usn = st.text_input("USN", help="e.g. 22CSE001")
        name = st.text_input("Name")
        phone = st.text_input("Phone", help="10-13 digits")
        branch = st.selectbox("Branch", BRANCHES)
        year = st.selectbox("Year", [1, 2, 3, 4])
        room_df = run_query(
            "SELECT room_no FROM room_vacancy_view WHERE available_beds > 0 ORDER BY room_no"
        )
        room_no = None
        if room_df.empty:
            st.warning("No rooms with available beds.")
        else:
            room_no = st.selectbox("Room (has free beds)", room_df["room_no"].tolist())
        join_date = st.date_input("Join date", value=date.today())
        if st.form_submit_button("Add Student"):
            usn, name, phone = usn.strip().upper(), name.strip(), phone.strip()
            if not usn or not name or not phone:
                st.error("⚠️ Please fill USN, Name and Phone.")
            elif not PHONE_RE.fullmatch(phone):
                st.error("⚠️ Phone must contain 10–13 digits.")
            elif room_no is None:
                st.error("⚠️ No room with available beds to register the student.")
            else:
                room_id = run_query(
                    "SELECT room_id FROM Rooms WHERE room_no = ?", (room_no,)
                ).iloc[0, 0]
                ok = execute_write(
                    """INSERT INTO Students (usn, name, phone, branch, year, room_id, join_date)
                       VALUES (?, ?, ?, ?, ?, ?, ?)""",
                    (usn, name, phone, branch, year, room_id, join_date.isoformat()),
                    action="Add Student",
                )
                if ok:
                    queue_feedback(f"{usn} registered in room {room_no}")
                    st.rerun()

    st.subheader("Search & view students")
    search = st.text_input("Search by USN or Name", placeholder="e.g. 22CSE or Arjun")
    if search:
        df = run_query(
            "SELECT s.usn, s.name, s.phone, s.branch, s.year, r.room_no "
            "FROM Students s LEFT JOIN Rooms r ON r.room_id = s.room_id "
            "WHERE s.usn LIKE ? OR s.name LIKE ? ORDER BY s.usn",
            (f"%{search}%", f"%{search}%"),
        )
    else:
        df = run_query(
            "SELECT s.usn, s.name, s.phone, s.branch, s.year, r.room_no "
            "FROM Students s LEFT JOIN Rooms r ON r.room_id = s.room_id ORDER BY s.usn"
        )
    st.dataframe(df, width="stretch")

    st.subheader("Update or delete a student")
    students = students_df()
    if students.empty:
        st.info("No students found.")
    else:
        sel_usn = st.selectbox("Student", students["usn"].tolist(), key="manage_student")
        cur = run_query(
            "SELECT usn, phone, room_id FROM Students WHERE usn = ?", (sel_usn,)
        ).iloc[0]
        old_room_id = None if pd.isna(cur["room_id"]) else int(cur["room_id"])

        with st.form("update_student"):
            new_phone = st.text_input("Phone", value=cur["phone"], key=f"u_phone_{sel_usn}")
            room_df = run_query(
                "SELECT room_id, room_no, capacity, occupied_count FROM Rooms ORDER BY room_no"
            )
            if old_room_id is None:
                selectable = room_df[room_df["occupied_count"] < room_df["capacity"]]
            else:
                selectable = room_df[
                    (room_df["occupied_count"] < room_df["capacity"])
                    | (room_df["room_id"] == old_room_id)
                ]
            rooms_list = selectable["room_no"].tolist()
            cur_room_rows = (
                run_query("SELECT room_no FROM Rooms WHERE room_id = ?", (old_room_id,))
                if old_room_id is not None
                else pd.DataFrame()
            )
            cur_room = cur_room_rows.iloc[0, 0] if not cur_room_rows.empty else ""
            room_idx = rooms_list.index(cur_room) if cur_room in rooms_list else 0
            new_room = st.selectbox("Room", rooms_list, index=room_idx)
            if st.form_submit_button("Update Student"):
                new_phone = new_phone.strip()
                if not PHONE_RE.fullmatch(new_phone):
                    st.error("⚠️ Phone must contain 10–13 digits.")
                elif not rooms_list:
                    st.error("⚠️ No rooms available.")
                else:
                    new_room_row = run_query(
                        "SELECT room_id, capacity, occupied_count FROM Rooms WHERE room_no = ?",
                        (new_room,),
                    ).iloc[0]
                    new_room_id = new_room_row["room_id"]
                    if new_room_id == old_room_id:
                        statements = [(
                            "UPDATE Students SET phone = ?, room_id = ? WHERE usn = ?",
                            (new_phone, new_room_id, sel_usn),
                        )]
                    elif new_room_row["occupied_count"] >= new_room_row["capacity"]:
                        statements = []
                        st.error("⚠️ That room is full. Choose a room with a free bed.")
                    else:
                        statements = []
                        if old_room_id is not None:
                            statements.append((
                                "UPDATE Rooms SET occupied_count = occupied_count - 1 "
                                "WHERE room_id = ?",
                                (old_room_id,),
                            ))
                        statements.append((
                            "UPDATE Rooms SET occupied_count = occupied_count + 1 "
                            "WHERE room_id = ?",
                            (new_room_id,),
                        ))
                        statements.append((
                            "UPDATE Students SET phone = ?, room_id = ? WHERE usn = ?",
                            (new_phone, new_room_id, sel_usn),
                        ))
                    if statements:
                        ok = execute_write_many(statements, action="Update Student")
                        if ok:
                            queue_feedback(f"Student {sel_usn} updated")
                            st.rerun()

        if st.checkbox("I confirm deleting this student"):
            if st.button("🗑 Delete Student"):
                ok = execute_write(
                    "DELETE FROM Students WHERE usn = ?", (sel_usn,), action="Delete Student"
                )
                if ok:
                    queue_feedback(f"Student {sel_usn} deleted")
                    st.rerun()


def page_fees():
    st.title("💰 Fee Management")

    st.subheader("Record a new payment")
    with st.form("record_payment"):
        students = students_df()
        if students.empty:
            st.info("No students found.")
        else:
            usn = st.selectbox("Student", students["usn"].tolist())
            amount = st.number_input("Amount", min_value=0.01, step=100.0, format="%.2f")
            month = st.text_input("Month (YYYY-MM)", value=date.today().strftime("%Y-%m"))
            status = st.selectbox("Status", ["Paid", "Pending"])
            paid_date = st.date_input("Paid date", value=date.today()) if status == "Paid" else None
            if st.form_submit_button("Record Payment"):
                if not month or not MONTH_RE.fullmatch(month):
                    st.error("⚠️ Month must be in YYYY-MM format.")
                else:
                    ok = execute_write(
                        "INSERT INTO Fee_Payments (usn, amount, month, status, paid_date) "
                        "VALUES (?, ?, ?, ?, ?)",
                        (usn, round(float(amount), 2), month, status,
                         paid_date.isoformat() if paid_date else None),
                        action="Record Payment",
                    )
                    if ok:
                        queue_feedback(f"₹{amount:,.2f} payment recorded for {usn}")
                        st.rerun()

    st.subheader("Mark Pending payments as Paid")
    pending = run_query(
        "SELECT f.payment_id, s.usn, s.name, f.month, f.amount "
        "FROM Fee_Payments f INNER JOIN Students s ON s.usn = f.usn "
        "WHERE f.status = 'Pending' ORDER BY f.month, s.usn"
    )
    if pending.empty:
        st.info("No pending payments.")
    else:
        options = [
            f"{r.payment_id} — {r.usn} — {r.month} — ₹{r.amount:.2f}"
            for _, r in pending.iterrows()
        ]
        sel = st.selectbox("Pending payment", options)
        payment_id = int(sel.split(" — ")[0])
        if st.button("Mark as Paid"):
            ok = execute_write(
                "UPDATE Fee_Payments SET status = 'Paid', paid_date = date('now') "
                "WHERE payment_id = ?",
                (payment_id,),
                action="Mark Paid",
            )
            if ok:
                queue_feedback("Payment marked as Paid")
                st.rerun()

    st.subheader("Fee records")
    status_filter = st.radio("Status filter", ["All", "Paid", "Pending"], horizontal=True)
    sql = (
        "SELECT f.payment_id, s.usn, s.name, f.amount, f.month, f.status, f.paid_date "
        "FROM Fee_Payments f INNER JOIN Students s ON s.usn = f.usn"
    )
    params = ()
    if status_filter != "All":
        sql += " WHERE f.status = ?"
        params = (status_filter,)
    df = run_query(sql, params)
    if df.empty:
        st.info("No fee records.")
    else:
        st.dataframe(df.sort_values("month", ascending=False), width="stretch")


def page_complaints():
    st.title("🛠️ Maintenance Complaints")

    st.subheader("Log a new complaint")
    with st.form("new_complaint"):
        students = students_df()
        if students.empty:
            st.info("No students found.")
        else:
            usn = st.selectbox("Student", students["usn"].tolist())
            category = st.selectbox(
                "Category",
                ["Maintenance", "Plumbing", "Electrical", "Noise", "Cleanliness", "Water Supply"],
            )
            status = st.selectbox("Initial status", ["Open", "InProgress", "Resolved"], index=0)
            description = st.text_area("Description")
            if st.form_submit_button("Log Complaint"):
                if not description.strip():
                    st.error("⚠️ Description is required.")
                else:
                    ok = execute_write(
                        "INSERT INTO Complaints (usn, category, description, status) "
                        "VALUES (?, ?, ?, ?)",
                        (usn, category, description.strip(), status),
                        action="Log Complaint",
                    )
                    if ok:
                        queue_feedback(f"Complaint logged ({status})")
                        st.rerun()

    st.subheader("Update complaint status")
    df = run_query(
        "SELECT complaint_id, usn, category, description, status, created_at FROM Complaints ORDER BY created_at DESC"
    )
    if df.empty:
        st.info("No complaints yet.")
    else:
        options = [f"{r.complaint_id} — {r.usn} — {r.category} — {r.status}" for _, r in df.iterrows()]
        sel = st.selectbox("Complaint", options)
        cid = int(sel.split(" — ")[0])
        cur_status = run_query("SELECT status FROM Complaints WHERE complaint_id = ?", (cid,)).iloc[0, 0]
        new_status = st.selectbox("New status", ["Open", "InProgress", "Resolved"],
                                  index=["Open", "InProgress", "Resolved"].index(cur_status))
        if st.button("Update Status"):
            ok = execute_write(
                "UPDATE Complaints SET status = ? WHERE complaint_id = ?",
                (new_status, cid),
                action="Update Status",
            )
            if ok:
                queue_feedback(f"Complaint #{cid} → {new_status}")
                st.rerun()


def page_reports():
    st.title("📊 SQL Reports (For Viva)")

    reports = [
        (
            "1) Students with INNER JOIN across Students / Rooms / Hostel_Blocks",
            """
SELECT s.usn, s.name, s.year, r.room_no, b.block_name, r.monthly_rent
FROM Students s
INNER JOIN Rooms r ON r.room_id = s.room_id
INNER JOIN Hostel_Blocks b ON b.block_id = r.block_id
ORDER BY b.block_name, r.room_no;
""",
        ),
        (
            "2) LEFT JOIN: students WITHOUT complaints",
            """
SELECT s.usn, s.name, r.room_no
FROM Students s
LEFT JOIN Complaints c ON c.usn = s.usn
LEFT JOIN Rooms r ON r.room_id = s.room_id
WHERE c.complaint_id IS NULL
ORDER BY s.usn;
""",
        ),
        (
            "3) GROUP BY + HAVING: block-wise occupancy and occupied rent revenue",
            """
SELECT b.block_name,
       COUNT(r.room_id) AS room_count,
       SUM(r.capacity) AS total_capacity,
       SUM(r.occupied_count) AS occupied_beds,
       ROUND(SUM(r.monthly_rent * r.occupied_count), 2) AS occupied_rent_revenue
FROM Hostel_Blocks b
INNER JOIN Rooms r ON r.block_id = b.block_id
GROUP BY b.block_name
HAVING SUM(r.occupied_count) > 0
ORDER BY b.block_name;
""",
        ),
        (
            "4) Correlated subquery: students with Pending fees",
            """
SELECT s.usn, s.name,
       (SELECT COUNT(*) FROM Fee_Payments f
        WHERE f.usn = s.usn AND f.status = 'Pending') AS pending_fees
FROM Students s
WHERE (SELECT COUNT(*) FROM Fee_Payments f
       WHERE f.usn = s.usn AND f.status = 'Pending') > 0
ORDER BY pending_fees DESC, s.usn;
""",
        ),
        (
            "5) Multi-table warden summary (Wardens INNER JOIN Blocks, LEFT JOIN Rooms)",
            """
SELECT w.warden_id, w.name, b.block_name,
       COUNT(r.room_id) AS managed_rooms,
       COALESCE(SUM(r.occupied_count), 0) AS total_occupied_beds
FROM Wardens w
INNER JOIN Hostel_Blocks b ON b.block_id = w.block_id
LEFT JOIN Rooms r ON r.block_id = b.block_id
GROUP BY w.warden_id, w.name, b.block_name
ORDER BY w.name;
""",
        ),
    ]

    for title, sql in reports:
        st.subheader(title)
        st.code(sql, language="sql")
        df = run_query(sql)
        if df.empty:
            st.info("No rows.")
        else:
            st.dataframe(df, width="stretch")
        st.divider()


# ------------------------------------------------------------------ nav

NAV = [
    "Dashboard",
    "Room Allocation",
    "Fee Management",
    "Maintenance Complaints",
    "SQL Reports (For Viva)",
]

st.sidebar.markdown(SIDEBAR_BRAND_HTML, unsafe_allow_html=True)
pg = st.sidebar.radio("Page", NAV, label_visibility="collapsed")
st.sidebar.markdown(
    '<div class="side-foot">Hostel Management System · SQLite backed</div>',
    unsafe_allow_html=True,
)

if pg == "Dashboard":
    page_dashboard()
elif pg == "Room Allocation":
    page_room_allocation()
elif pg == "Fee Management":
    page_fees()
elif pg == "Maintenance Complaints":
    page_complaints()
elif pg == "SQL Reports (For Viva)":
    page_reports()
