import numpy as np
import pandas as pd
import streamlit as st
import plotly.graph_objects as go

from utils.data import get_multiple_stock_data, BANKS

# ============================================================
# ########## MAKE CHANGES HERE: RELIABILITY SETTINGS ##########
# ============================================================

DEFAULT_COST_BPS = 10          # trading cost per position change (10 bps = 0.10%)
RISK_FREE = 0.065              # annual risk-free rate used in Sharpe

# Default importance of each ingredient in the reliability score (0 switches one off)
DEFAULT_WEIGHTS = {
    "Year-by-year consistency": 1,
    "Beats buy & hold": 1,
    "Trade win rate": 1,
    "Drawdown control": 1,
    "Recent-period strength": 1,
}

# ============================================================
# ########## END CUSTOMIZATION ZONE ##########
# ============================================================


# ----------------------------- strategies (signal = 1 means "hold the stock")

def sma_signal(px):
    return (px.rolling(20).mean() > px.rolling(50).mean()).astype(int)


def rsi_signal(px, n=14, buy_below=35, exit_above=55):
    d = px.diff()
    up = d.clip(lower=0).ewm(alpha=1 / n, adjust=False).mean()
    dn = (-d.clip(upper=0)).ewm(alpha=1 / n, adjust=False).mean()
    rsi = 100 - 100 / (1 + up / dn.replace(0, np.nan))

    sig = pd.Series(np.nan, index=px.index)
    sig[rsi < buy_below] = 1
    sig[rsi > exit_above] = 0

    return sig.ffill().fillna(0).astype(int)


def macd_signal(px):
    macd = px.ewm(span=12, adjust=False).mean() - px.ewm(span=26, adjust=False).mean()
    return (macd > macd.ewm(span=9, adjust=False).mean()).astype(int)


STRATEGIES = {
    "SMA 20/50 crossover": sma_signal,
    "RSI mean reversion": rsi_signal,
    "MACD crossover": macd_signal,
}


# ----------------------------- backtest helpers

def backtest(px, signal, cost_bps):
    """Signal at today's close -> position from tomorrow. Cost on every position change."""
    ret = px.pct_change().fillna(0)
    pos = signal.shift(1).fillna(0)
    turnover = pos.diff().abs().fillna(pos.abs())
    strat = pos * ret - turnover * cost_bps / 1e4
    return pos, strat, ret


def sharpe(r):
    r = r.dropna()
    if len(r) < 20 or r.std() == 0:
        return np.nan
    annual = (1 + r).prod() ** (252 / len(r)) - 1
    return (annual - RISK_FREE) / (r.std() * np.sqrt(252))


def max_drawdown(r):
    wealth = (1 + r).cumprod()
    return (wealth / wealth.cummax() - 1).min()


def trade_returns(px, pos, cost_bps):
    """Return of each completed trade (entry/exit at the prices the backtest actually uses)."""
    prev = px.shift(1)
    change = pos.diff().fillna(pos)
    trades, entry = [], None

    for t in px.index:
        if change[t] == 1:
            entry = prev[t]
        elif change[t] == -1 and entry is not None:
            trades.append(prev[t] / entry - 1 - 2 * cost_bps / 1e4)
            entry = None

    if entry is not None:  # trade still open: mark to the last price
        trades.append(px.iloc[-1] / entry - 1 - cost_bps / 1e4)

    return trades


def yearly(r):
    out = {}
    for year, chunk in r.groupby(r.index.year):
        if len(chunk) >= 60:  # skip very short partial years
            out[year] = (1 + chunk).prod() - 1
    return pd.Series(out)


def components(px, signal, cost_bps):
    pos, strat, market = backtest(px, signal, cost_bps)

    y_s, y_m = yearly(strat), yearly(market)
    trades = trade_returns(px, pos, cost_bps)

    recent = strat.tail(int(len(strat) * 0.3))
    recent_sharpe = sharpe(recent)

    comp = {
        "Year-by-year consistency": float((y_s > 0).mean()) if len(y_s) else 0.0,
        "Beats buy & hold": float((y_s > y_m.reindex(y_s.index)).mean()) if len(y_s) else 0.0,
        "Trade win rate": float(np.mean([t > 0 for t in trades])) if trades else 0.0,
        "Drawdown control": float(np.clip(1 - abs(max_drawdown(strat)) / 0.5, 0, 1)),
        "Recent-period strength": float(np.clip(0 if np.isnan(recent_sharpe) else recent_sharpe, 0, 1)),
    }

    extra = {
        "Strategy return (%)": ((1 + strat).prod() - 1) * 100,
        "Buy & hold return (%)": ((1 + market).prod() - 1) * 100,
        "Strategy Sharpe": sharpe(strat),
        "Max drawdown (%)": max_drawdown(strat) * 100,
        "Trades": len(trades),
    }

    return comp, extra, strat, market, y_s, y_m


def score(comp, weights):
    total = sum(weights.values())
    if total == 0:
        return np.nan
    return 100 * sum(comp[k] * w for k, w in weights.items()) / total


def render():

    st.title("Bank Reliability for Trading")

    st.write(
        "Can rule-based trading signals be **trusted** on each bank? Three strategies are "
        "back-tested on every bank and judged on consistency, not just on total profit. "
        "A bank scores high only when signals worked in most years, won most trades, "
        "kept losses small and still worked recently."
    )

    c1, c2 = st.columns(2)
    period = c1.selectbox("History", ["3y", "5y"], index=1)
    cost = c2.slider("Trading cost per trade (bps)", 0, 50, DEFAULT_COST_BPS)

    with st.expander("What counts towards the score? (adjust the weights)"):
        wcols = st.columns(len(DEFAULT_WEIGHTS))
        weights = {
            name: wcols[i].slider(name, 0, 5, default, key=f"rel_{name}")
            for i, (name, default) in enumerate(DEFAULT_WEIGHTS.items())
        }
        st.caption(
            "Consistency: share of calendar years the strategy made money. "
            "Beats buy & hold: share of years it did better than just holding. "
            "Trade win rate: share of trades that made money after costs. "
            "Drawdown control: 100% means no drawdown, 0% means a 50% or worse fall. "
            "Recent-period strength: Sharpe ratio over the latest 30% of the data."
        )

    if sum(weights.values()) == 0:
        st.warning("Give at least one ingredient a non-zero weight.")
        return

    try:
        prices = get_multiple_stock_data(list(BANKS.values()), period)
    except Exception as e:
        st.error(f"Could not load prices: {e}")
        return

    results = {}

    for bank, ticker in BANKS.items():
        if ticker not in prices.columns:
            continue

        px = prices[ticker].dropna()

        for name, fn in STRATEGIES.items():
            comp, extra, strat, market, y_s, y_m = components(px, fn(px), cost)
            results[(bank, name)] = {
                "comp": comp, "extra": extra, "strat": strat,
                "market": market, "y_s": y_s, "y_m": y_m,
                "score": score(comp, weights),
            }

    if not results:
        st.error("No bank data available.")
        return

    # ------------------------------------------------ ranking
    rows = []

    for bank in BANKS:
        mine = {k: v for k, v in results.items() if k[0] == bank}
        if not mine:
            continue

        best = max(mine, key=lambda k: mine[k]["score"])
        row = {
            "Bank": bank,
            "Reliability score": np.mean([v["score"] for v in mine.values()]),
            "Most reliable strategy": best[1],
        }
        for ing in DEFAULT_WEIGHTS:
            row[ing] = np.mean([v["comp"][ing] for v in mine.values()]) * 100
        rows.append(row)

    rank = pd.DataFrame(rows).sort_values("Reliability score", ascending=False).set_index("Bank")

    st.subheader("Reliability ranking")

    colors = ["#19C3A6" if s >= 60 else "#FFB547" if s >= 40 else "#FF6B6B" for s in rank["Reliability score"]]

    fig = go.Figure(go.Bar(
        x=rank["Reliability score"],
        y=rank.index,
        orientation="h",
        marker_color=colors,
        text=[f"{v:.0f}" for v in rank["Reliability score"]],
        textposition="outside"
    ))

    fig.update_layout(
        title="Reliability score out of 100 (teal 60+, amber 40-60, red below 40)",
        xaxis_range=[0, 105],
        yaxis=dict(autorange="reversed"),
        height=300,
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(0,0,0,0)"
    )

    st.plotly_chart(fig, use_container_width=True)

    st.dataframe(rank.round(1), use_container_width=True)

    top, bottom = rank.index[0], rank.index[-1]
    top_score = rank.loc[top, "Reliability score"]

    verdict = (
        "reasonably dependable" if top_score >= 60
        else "mixed" if top_score >= 40
        else "not very dependable"
    )

    st.info(
        f"**{top}** ranks first ({top_score:.0f}/100): rule-based signals look **{verdict}** on it. "
        f"**{bottom}** ranks last ({rank.loc[bottom, 'Reliability score']:.0f}/100). "
        "A high score means past signals were consistent, not that future trades will win."
    )

    # ------------------------------------------------ detail
    st.subheader("Bank deep-dive")

    bank = st.selectbox("Bank", list(rank.index))

    detail = []
    for name in STRATEGIES:
        r = results[(bank, name)]
        detail.append({"Strategy": name, "Reliability score": r["score"], **r["extra"]})

    detail = pd.DataFrame(detail).set_index("Strategy")
    st.dataframe(detail.round(2), use_container_width=True)

    strategy = st.selectbox("Strategy", list(STRATEGIES))
    r = results[(bank, strategy)]

    years = pd.DataFrame({
        "Strategy (%)": r["y_s"] * 100,
        "Buy & hold (%)": r["y_m"].reindex(r["y_s"].index) * 100
    })
    years["Better than buy & hold?"] = np.where(years["Strategy (%)"] > years["Buy & hold (%)"], "Yes", "No")
    years.index = years.index.astype(str)

    left, right = st.columns([1, 1.3])

    with left:
        st.markdown("**Year by year**")
        st.dataframe(years.round(1), use_container_width=True)

    with right:
        fig2 = go.Figure()
        fig2.add_trace(go.Scatter(
            x=r["strat"].index, y=(1 + r["strat"]).cumprod() * 100,
            name=strategy, line=dict(color="#7C5CFF", width=2.4)
        ))
        fig2.add_trace(go.Scatter(
            x=r["market"].index, y=(1 + r["market"]).cumprod() * 100,
            name="Buy & hold", line=dict(color="#8A93AA", width=1.6)
        ))
        fig2.update_layout(
            title="Growth of ₹100", height=330,
            paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)"
        )
        st.plotly_chart(fig2, use_container_width=True)

    with st.expander("Limits of this analysis"):
        st.markdown(
            "- Strategy settings (20/50, RSI 14, MACD 12/26/9) are fixed, not tuned, so there is no hidden over-fitting.\n"
            "- Calendar years with fewer than 60 trading days are left out of the yearly checks.\n"
            "- Slippage, taxes and volume limits are ignored; real results would be lower.\n"
            "- Five years gives only a handful of yearly observations, so treat the scores as indicative."
        )
