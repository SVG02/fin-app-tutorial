import numpy as np
import pandas as pd
import streamlit as st
import plotly.graph_objects as go
from scipy.optimize import minimize

from utils.data import get_multiple_stock_data, BANKS

# ============================================================
# ########## MAKE CHANGES HERE: OPTIMISER SETTINGS ##########
# ============================================================

DEFAULT_RF = 6.5        # risk-free rate, % per year
TRADING_DAYS = 252
RANDOM_PORTFOLIOS = 3000

# ============================================================
# ########## END CUSTOMIZATION ZONE ##########
# ============================================================


def stats(w, mu, cov):
    ret = float(w @ mu)
    vol = float(np.sqrt(w @ cov @ w))
    return ret, vol


def optimise(mu, cov, rf, target_vol):
    """Long-only portfolios (weights 0-100%, adding to 100%)."""
    n = len(mu)
    x0 = np.ones(n) / n
    bounds = [(0, 1)] * n
    full = {"type": "eq", "fun": lambda w: w.sum() - 1}

    def solve(objective, extra=()):
        res = minimize(objective, x0, method="SLSQP", bounds=bounds, constraints=[full, *extra])
        return res.x if res.success else None

    min_risk = solve(lambda w: w @ cov @ w)
    max_sharpe = solve(lambda w: -(w @ mu - rf) / np.sqrt(w @ cov @ w))
    max_return = solve(
        lambda w: -(w @ mu),
        [{"type": "ineq", "fun": lambda w: target_vol ** 2 - w @ cov @ w}]
    )

    return min_risk, max_sharpe, max_return


def frontier(mu, cov, lo, hi, points=35):
    n = len(mu)
    x0 = np.ones(n) / n
    out = []

    for target in np.linspace(lo, hi, points):
        res = minimize(
            lambda w: w @ cov @ w, x0, method="SLSQP", bounds=[(0, 1)] * n,
            constraints=[
                {"type": "eq", "fun": lambda w: w.sum() - 1},
                {"type": "eq", "fun": lambda w, t=target: w @ mu - t},
            ]
        )
        if res.success:
            out.append((np.sqrt(res.fun), target))

    return out


def simulate(returns, weights, freq):
    """Value of 1 rupee invested, with optional periodic rebalancing back to target weights."""
    holdings = np.array(weights, dtype=float)
    values, last_key = [], None

    for date, row in returns.iterrows():
        key = None if freq == "Never" else (
            (date.year, date.month) if freq == "Monthly" else (date.year, (date.month - 1) // 3)
        )

        if last_key is not None and key != last_key:
            holdings = holdings.sum() * np.array(weights)

        holdings = holdings * (1 + row.values)
        values.append(holdings.sum())
        last_key = key

    return pd.Series(values, index=returns.index)


def render():

    st.title("Portfolio Optimiser")

    st.write(
        "Combine the banks in the smartest way: lowest risk, highest return for a risk "
        "budget, or best return per unit of risk. Long-only (no short selling)."
    )

    ticker_to_name = {v: k for k, v in BANKS.items()}

    c1, c2, c3 = st.columns([2, 1, 1])
    chosen = c1.multiselect("Banks", list(BANKS.keys()), default=list(BANKS.keys()))
    period = c2.selectbox("History", ["1y", "2y", "5y"], index=1)
    rf = c3.number_input("Risk-free rate (%)", 0.0, 15.0, DEFAULT_RF, 0.25) / 100

    if len(chosen) < 2:
        st.warning("Choose at least two banks.")
        return

    try:
        prices = get_multiple_stock_data([BANKS[b] for b in chosen], period)
    except Exception as e:
        st.error(f"Could not load prices: {e}")
        return

    prices = prices.dropna()
    prices.columns = [ticker_to_name[c] for c in prices.columns]
    returns = prices.pct_change().dropna()

    if len(returns) < 60:
        st.warning("Not enough overlapping data. Try a longer history.")
        return

    mu = returns.mean().values * TRADING_DAYS
    cov = returns.cov().values * TRADING_DAYS
    vol_each = np.sqrt(np.diag(cov))

    # lowest achievable risk sets the floor of the risk-budget slider
    floor_w = optimise(mu, cov, rf, 1.0)[0]
    lowest = stats(floor_w, mu, cov)[1] if floor_w is not None else vol_each.min()
    lo = int(np.ceil(lowest * 100))
    hi = max(int(np.ceil(vol_each.max() * 100)), lo + 1)

    target = st.slider(
        "Risk budget for the max-return portfolio (annual volatility, %)",
        lo, hi, lo + (hi - lo) // 2
    )

    min_risk, max_sharpe, max_return = optimise(mu, cov, rf, target / 100)

    portfolios = {
        "Minimum risk": min_risk,
        "Maximum Sharpe": max_sharpe,
        f"Max return (risk ≤ {target}%)": max_return,
        "Equal weight": np.ones(len(chosen)) / len(chosen),
    }
    portfolios = {k: v for k, v in portfolios.items() if v is not None}

    # ------------------------------------------------ table
    st.subheader("Optimal portfolios")

    rows = {}
    for name, w in portfolios.items():
        r, v = stats(w, mu, cov)
        row = {f"{b} (%)": w[i] * 100 for i, b in enumerate(chosen)}
        row.update({"Return (%)": r * 100, "Volatility (%)": v * 100, "Sharpe": (r - rf) / v})
        rows[name] = row

    st.dataframe(pd.DataFrame(rows).T.round(2), use_container_width=True)

    # ------------------------------------------------ frontier
    rng = np.random.default_rng(1)
    W = rng.dirichlet(np.ones(len(chosen)), RANDOM_PORTFOLIOS)
    R = W @ mu
    V = np.sqrt(np.einsum("ij,jk,ik->i", W, cov, W))

    fig = go.Figure()

    fig.add_trace(go.Scatter(
        x=V * 100, y=R * 100, mode="markers", name="Random mixes",
        marker=dict(size=4, color=(R - rf) / V, colorscale="Viridis", opacity=0.55,
                    colorbar=dict(title="Sharpe", thickness=10)),
        hoverinfo="skip"
    ))

    front = frontier(mu, cov, stats(min_risk, mu, cov)[0], mu.max()) if min_risk is not None else []
    if front:
        fx, fy = zip(*front)
        fig.add_trace(go.Scatter(
            x=np.array(fx) * 100, y=np.array(fy) * 100, mode="lines",
            name="Efficient frontier", line=dict(color="white", width=2.5)
        ))

    for i, b in enumerate(chosen):
        fig.add_trace(go.Scatter(
            x=[vol_each[i] * 100], y=[mu[i] * 100], mode="markers+text", text=[b],
            textposition="top center", name=b, marker=dict(size=12)
        ))

    for name, w in portfolios.items():
        if name in ("Minimum risk", "Maximum Sharpe"):
            r, v = stats(w, mu, cov)
            fig.add_trace(go.Scatter(
                x=[v * 100], y=[r * 100], mode="markers", name=name,
                marker=dict(size=16, symbol="star" if "Sharpe" in name else "diamond",
                            color="#FFB547", line=dict(color="black", width=1))
            ))

    fig.update_layout(
        title="Risk vs return: every dot is a possible mix of the banks",
        xaxis_title="Annual volatility (%)", yaxis_title="Annual return (%)",
        height=560, paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)",
        legend=dict(orientation="h", yanchor="top", y=-0.18)
    )

    st.plotly_chart(fig, use_container_width=True)

    # ------------------------------------------------ mean reversion
    st.subheader("Mean-reversion portfolio")

    st.write(
        "Idea: a stock far **below** its recent average may bounce back. "
        "Each bank gets a z-score (how many standard deviations the price is from its "
        "moving average). Banks below average get more weight."
    )

    lookback = st.slider("Look-back window (days)", 20, 120, 60, 10)

    rolling = prices.rolling(lookback)
    z = ((prices - rolling.mean()) / rolling.std()).iloc[-1]

    tilt = (-z).clip(lower=0)

    if tilt.sum() > 0:
        mr_weights = tilt / tilt.sum()
        mr_note = "Weights follow how far each bank sits below its average."
    else:
        mr_weights = pd.Series(1 / len(chosen), index=chosen)
        mr_note = "Every bank is above its average right now, so the portfolio falls back to equal weights."

    left, right = st.columns(2)

    with left:
        figz = go.Figure(go.Bar(
            x=z.index, y=z.values,
            marker_color=["#19C3A6" if v < 0 else "#FF6B6B" for v in z.values]
        ))
        figz.add_hline(y=0, line_color="#8A93AA")
        figz.update_layout(
            title="Z-score today (negative = below average = cheaper)", height=320,
            paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)"
        )
        st.plotly_chart(figz, use_container_width=True)

    with right:
        figw = go.Figure(go.Pie(labels=list(mr_weights.index), values=mr_weights.values, hole=0.5))
        figw.update_layout(title="Mean-reversion weights", height=320, paper_bgcolor="rgba(0,0,0,0)")
        st.plotly_chart(figw, use_container_width=True)

    st.caption(mr_note)

    # ------------------------------------------------ rebalancing
    st.subheader("Does rebalancing help?")

    options = dict(portfolios)
    options["Mean reversion (today's weights)"] = mr_weights.values

    pick = st.selectbox("Portfolio to test", list(options.keys()), index=min(1, len(options) - 1))
    w_test = np.array(options[pick])

    fig2 = go.Figure()
    summary = {}

    for freq in ["Monthly", "Quarterly", "Never"]:
        v = simulate(returns, w_test, freq)
        fig2.add_trace(go.Scatter(x=v.index, y=v * 100, name=freq))
        daily = v.pct_change().dropna()
        summary[freq] = {
            "Final value of ₹100": v.iloc[-1] * 100,
            "Annual volatility (%)": daily.std() * np.sqrt(TRADING_DAYS) * 100,
            "Max drawdown (%)": ((v / v.cummax()) - 1).min() * 100,
        }

    fig2.update_layout(
        title="Growth of ₹100 by rebalancing frequency", yaxis_title="Value (₹)",
        height=380, paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)"
    )

    st.plotly_chart(fig2, use_container_width=True)
    st.dataframe(pd.DataFrame(summary).T.round(2), use_container_width=True)

    st.info(
        "Weights are chosen using the same history they are tested on, so the results look "
        "better than a real forward test would. Use them to understand trade-offs, not as a forecast."
    )
