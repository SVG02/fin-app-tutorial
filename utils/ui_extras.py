"""BankPulse visuals: styling, scrolling price banner, bank cards and a market-pulse strip.

Everything here is plain HTML/CSS (no new packages). The cards carry their own colours,
so they stay readable whether the app theme is light or dark.
"""

import html

import plotly.graph_objects as go
import streamlit as st

from utils.data import BANKS, get_multiple_stock_data

# ============================================================
# ########## MAKE CHANGES HERE: NAME AND COLOURS ##########
# ============================================================

APP_NAME = "BankPulse"
APP_TAGLINE = "Live pulse of four private banks"

# Accent colour for each bank (used on cards and the chart)
BANK_ACCENTS = {
    "Federal Bank": "#FFB547",
    "IDFC First Bank": "#FF6B8B",
    "Yes Bank": "#4DA3FF",
    "HDFC Bank": "#2EE6B6",
}

UP = "#2EE6B6"      # green
DOWN = "#FF6B6B"    # red
VIOLET = "#7C5CFF"
TEAL = "#19C3A6"

# Card background (a dark gradient: left colour -> right colour)
CARD_BG_FROM = "#1A1646"
CARD_BG_TO = "#0E2B35"

# ============================================================
# ########## END CUSTOMIZATION ZONE ##########
# ============================================================


def inject_css():
    st.markdown(
        f"""
<style>
.block-container {{ padding-top: 2rem; max-width: 1150px; }}

/* gradient page title, readable on light and dark themes */
h1 {{
    background: linear-gradient(90deg, {VIOLET}, {TEAL});
    -webkit-background-clip: text;
    background-clip: text;
    -webkit-text-fill-color: transparent;
    letter-spacing: -0.02em;
}}

/* st.metric cards used on other pages: force readable text */
div[data-testid="stMetric"] {{
    background: linear-gradient(135deg, {CARD_BG_FROM}, {CARD_BG_TO});
    border: 1px solid rgba(255,255,255,0.08);
    border-left: 4px solid {VIOLET};
    border-radius: 12px;
    padding: 0.8rem 1rem;
}}
div[data-testid="stMetric"] label,
div[data-testid="stMetric"] label p,
div[data-testid="stMetricLabel"] p {{ color: #B9C2D6 !important; }}
div[data-testid="stMetricValue"],
div[data-testid="stMetricValue"] div {{ color: #FFFFFF !important; }}

footer {{ visibility: hidden; }}

/* ---------- scrolling banner ---------- */
.bp-marquee {{
    overflow: hidden; white-space: nowrap;
    background: linear-gradient(90deg, {CARD_BG_FROM}, {CARD_BG_TO});
    border-radius: 999px; padding: 0.45rem 0;
    margin-bottom: 1.1rem; border: 1px solid rgba(255,255,255,0.08);
}}
.bp-track {{ display: inline-flex; animation: bp-scroll 40s linear infinite; }}
.bp-marquee:hover .bp-track {{ animation-play-state: paused; }}
@keyframes bp-scroll {{ from {{ transform: translateX(0); }} to {{ transform: translateX(-50%); }} }}
.bp-item {{ display: inline-flex; align-items: center; gap: 0.5rem; padding: 0 1.4rem;
    font-family: 'Source Code Pro', monospace; font-size: 0.85rem; color: #E8ECF7; }}
.bp-item b {{ font-weight: 600; color: #FFFFFF; }}
.bp-sep {{ color: {VIOLET}; }}
.bp-up {{ color: {UP}; }} .bp-down {{ color: {DOWN}; }}

/* ---------- bank cards ---------- */
.bp-card {{
    background: linear-gradient(135deg, {CARD_BG_FROM}, {CARD_BG_TO});
    border: 1px solid rgba(255,255,255,0.08);
    border-top: 3px solid var(--a);
    border-radius: 16px; padding: 0.95rem 1.05rem 0.85rem;
    color: #FFFFFF; height: 100%;
    box-shadow: 0 6px 18px rgba(0,0,0,0.18);
    transition: transform .15s ease, box-shadow .15s ease;
}}
.bp-card:hover {{ transform: translateY(-4px); box-shadow: 0 12px 26px rgba(0,0,0,0.3); }}
.bp-top {{ display: flex; justify-content: space-between; align-items: center; }}
.bp-name {{ font-size: 0.85rem; color: #C5CCE0; font-weight: 500; }}
.bp-chip {{ font-size: 0.72rem; font-weight: 600; border-radius: 999px; padding: 0.1rem 0.5rem; }}
.bp-chip.up {{ background: rgba(46,230,182,0.16); color: {UP}; }}
.bp-chip.down {{ background: rgba(255,107,107,0.16); color: {DOWN}; }}
.bp-price {{ font-size: 1.75rem; font-weight: 600; margin: 0.15rem 0 0.1rem; color: #FFFFFF; }}
.bp-spark {{ display: block; width: 100%; height: 36px; }}
.bp-range-label {{ display: flex; justify-content: space-between; font-size: 0.66rem; color: #9AA5C0; margin-top: 0.35rem; }}
.bp-range {{ position: relative; height: 5px; border-radius: 99px; margin-top: 0.2rem;
    background: linear-gradient(90deg, {DOWN}, #FFD166, {UP}); opacity: .9; }}
.bp-dot {{ position: absolute; top: -4px; width: 13px; height: 13px; border-radius: 50%;
    background: #fff; border: 3px solid var(--a); transform: translateX(-50%); }}

/* ---------- market pulse chips ---------- */
.bp-pulse {{ display: flex; flex-wrap: wrap; gap: 0.5rem; margin: 0.9rem 0 0.4rem; }}
.bp-pill {{ background: linear-gradient(135deg, {CARD_BG_FROM}, {CARD_BG_TO}); color: #E8ECF7;
    border: 1px solid rgba(255,255,255,0.08); border-radius: 999px;
    padding: 0.35rem 0.9rem; font-size: 0.82rem; }}
.bp-pill b {{ color: #fff; }}
</style>
""",
        unsafe_allow_html=True,
    )


def _load():
    """One year of closes for the four banks. Returns a DataFrame or None."""
    try:
        return get_multiple_stock_data(list(BANKS.values()), "1y")
    except Exception:
        return None


def _stats(prices):
    rows = []
    for name, ticker in BANKS.items():
        if ticker not in prices.columns:
            continue
        s = prices[ticker].dropna()
        if len(s) < 25:
            continue
        rows.append({
            "name": name,
            "last": float(s.iloc[-1]),
            "day": float(s.iloc[-1] / s.iloc[-2] - 1) * 100,
            "month": float(s.iloc[-1] / s.iloc[-22] - 1) * 100,
            "low": float(s.min()),
            "high": float(s.max()),
            "spark": list(s.tail(30).values),
        })
    return rows


def ticker_banner():
    """Scrolling strip with every bank's latest price. Call once, near the top of the app."""
    prices = _load()
    if prices is None:
        return
    rows = _stats(prices)
    if not rows:
        return

    items = ""
    for r in rows:
        cls = "bp-up" if r["day"] >= 0 else "bp-down"
        arrow = "▲" if r["day"] >= 0 else "▼"
        items += (
            f'<span class="bp-item"><b>{html.escape(r["name"])}</b>'
            f'<span>₹{r["last"]:,.2f}</span>'
            f'<span class="{cls}">{arrow} {abs(r["day"]):.2f}%</span>'
            f'<span class="bp-sep">◆</span></span>'
        )
    # repeat the set so the loop never shows a gap, even on wide screens
    st.markdown(
        f'<div class="bp-marquee"><div class="bp-track">{items * 4}{items * 4}</div></div>',
        unsafe_allow_html=True,
    )


def _sparkline(values, color):
    w, h = 140, 36
    lo, hi = min(values), max(values)
    span = (hi - lo) or 1
    pts = [
        f"{i / (len(values) - 1) * w:.1f},{h - 3 - (v - lo) / span * (h - 6):.1f}"
        for i, v in enumerate(values)
    ]
    line = " ".join(pts)
    area = f"0,{h} " + line + f" {w},{h}"
    return (
        f'<svg class="bp-spark" viewBox="0 0 {w} {h}" preserveAspectRatio="none">'
        f'<polygon points="{area}" fill="{color}" opacity="0.15"/>'
        f'<polyline points="{line}" fill="none" stroke="{color}" stroke-width="2" '
        f'stroke-linejoin="round" stroke-linecap="round"/></svg>'
    )


def bank_cards():
    """Four bank cards: price, today's move, 30-day sparkline and 52-week range."""
    prices = _load()
    if prices is None:
        st.caption("Live prices are unavailable right now.")
        return
    rows = _stats(prices)
    cols = st.columns(len(rows))
    for col, r in zip(cols, rows):
        accent = BANK_ACCENTS.get(r["name"], VIOLET)
        up = r["day"] >= 0
        pos = (r["last"] - r["low"]) / ((r["high"] - r["low"]) or 1) * 100
        spark_color = UP if r["month"] >= 0 else DOWN
        col.markdown(
            f'<div class="bp-card" style="--a:{accent}">'
            f'<div class="bp-top"><span class="bp-name">{html.escape(r["name"])}</span>'
            f'<span class="bp-chip {"up" if up else "down"}">{"▲" if up else "▼"} {abs(r["day"]):.2f}%</span></div>'
            f'<div class="bp-price">₹{r["last"]:,.2f}</div>'
            f'{_sparkline(r["spark"], spark_color)}'
            f'<div class="bp-range-label"><span>52W low ₹{r["low"]:,.0f}</span><span>high ₹{r["high"]:,.0f}</span></div>'
            f'<div class="bp-range"><div class="bp-dot" style="left:{pos:.0f}%"></div></div>'
            f'</div>',
            unsafe_allow_html=True,
        )


def market_pulse():
    """Chips (mood, top mover, weakest) and a 1-month performance chart."""
    prices = _load()
    if prices is None:
        return
    rows = _stats(prices)
    if not rows:
        return

    green = sum(r["day"] >= 0 for r in rows)
    best = max(rows, key=lambda r: r["day"])
    worst = min(rows, key=lambda r: r["day"])
    avg = sum(r["day"] for r in rows) / len(rows)
    mood = "Bullish" if green >= 3 else "Bearish" if green <= 1 else "Mixed"
    icon = {"Bullish": "🟢", "Bearish": "🔴", "Mixed": "🟡"}[mood]

    st.markdown(
        '<div class="bp-pulse">'
        f'<span class="bp-pill">{icon} Today: <b>{mood}</b> ({green} of {len(rows)} banks up)</span>'
        f'<span class="bp-pill">🚀 Top mover: <b>{html.escape(best["name"])}</b> {best["day"]:+.2f}%</span>'
        f'<span class="bp-pill">🧊 Weakest: <b>{html.escape(worst["name"])}</b> {worst["day"]:+.2f}%</span>'
        f'<span class="bp-pill">📊 Average move: <b>{avg:+.2f}%</b></span>'
        '</div>',
        unsafe_allow_html=True,
    )

    st.subheader("Last 1 month")
    fig = go.Figure(go.Bar(
        x=[r["name"] for r in rows],
        y=[r["month"] for r in rows],
        marker_color=[BANK_ACCENTS.get(r["name"], VIOLET) for r in rows],
        text=[f'{r["month"]:+.1f}%' for r in rows],
        textposition="outside",
    ))
    fig.add_hline(y=0, line_color="#8A93AA", line_width=1)
    fig.update_layout(
        height=300, margin=dict(l=10, r=10, t=10, b=10),
        paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)",
        yaxis_title="Return (%)", showlegend=False,
    )
    st.plotly_chart(fig, use_container_width=True)
