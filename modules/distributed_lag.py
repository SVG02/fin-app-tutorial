import numpy as np
import pandas as pd
import streamlit as st
import plotly.graph_objects as go
import statsmodels.api as sm

from utils.data import get_stock_data, BANKS

# ============================================================
# ########## MAKE CHANGES HERE: ECONOMIC FACTORS ##########
# ============================================================

FACTORS = {
    "Nifty 50": "^NSEI",
    "Nifty Bank": "^NSEBANK",
    "USD/INR": "USDINR=X",
    "Brent Crude Oil": "BZ=F",
    "India VIX": "^INDIAVIX"
}

# ============================================================
# ########## END CUSTOMIZATION ZONE ##########
# ============================================================


def _close(ticker, period):
    """Closing prices on plain calendar dates, so markets in different time zones line up."""
    series = get_stock_data(ticker, period)["Close"].copy()
    series.index = pd.to_datetime(series.index).tz_localize(None).normalize()
    return series[~series.index.duplicated(keep="last")]


def _load(bank_ticker, factor_ticker, period, freq):
    prices = pd.concat(
        [_close(bank_ticker, period), _close(factor_ticker, period)],
        axis=1
    )

    # Banks and factors have different holidays: carry the last value forward
    prices = prices.ffill().dropna()

    if freq == "Weekly":
        prices = prices.resample("W-FRI").last().dropna()

    returns = prices.pct_change().dropna() * 100
    returns.columns = ["y", "x"]

    return returns


def render():

    st.title("Distributed Lag Models")

    st.write(
        "How does a bank's return react to an economic factor **today and in the "
        "past few periods**? Returns are in percent, so a coefficient of 0.8 means "
        "a 1% move in the factor goes with a 0.8% move in the bank."
    )

    c1, c2, c3, c4 = st.columns(4)

    bank = c1.selectbox("Bank", list(BANKS.keys()))
    factor = c2.selectbox("Economic factor", list(FACTORS.keys()))
    freq = c3.radio("Frequency", ["Daily", "Weekly"], horizontal=True)
    period = c4.selectbox("History", ["2y", "5y"], index=1)

    max_lag = st.slider("Number of lags (k)", 1, 10, 5)

    try:
        data = _load(BANKS[bank], FACTORS[factor], period, freq)
    except Exception as e:
        st.error(f"Data problem: {e}")
        return

    unit = "day" if freq == "Daily" else "week"

    # ---------------------------------------------------------
    # 1. Distributed lag model
    # y_t = a + b0 x_t + b1 x_(t-1) + ... + bk x_(t-k) + e_t
    # ---------------------------------------------------------

    X = pd.concat(
        {f"x(t-{i})" if i else "x(t)": data["x"].shift(i) for i in range(max_lag + 1)},
        axis=1
    )

    frame = pd.concat([data["y"], X], axis=1).dropna()

    dl = sm.OLS(
        frame["y"],
        sm.add_constant(frame.drop(columns="y"))
    ).fit(cov_type="HAC", cov_kwds={"maxlags": 4})

    betas = dl.params.drop("const")
    ci = dl.conf_int().drop("const")

    st.subheader("1. Distributed lag model")

    st.latex(r"y_t = \alpha + \beta_0 x_t + \beta_1 x_{t-1} + \dots + \beta_k x_{t-k} + \varepsilon_t")

    fig = go.Figure(go.Bar(
        x=list(betas.index),
        y=betas.values,
        error_y=dict(
            type="data",
            symmetric=False,
            array=(ci[1] - betas).values,
            arrayminus=(betas - ci[0]).values
        ),
        marker_color=["#19C3A6" if p < 0.05 else "#8A93AA" for p in dl.pvalues.drop("const")]
    ))

    fig.update_layout(
        title="Lag coefficients (teal = significant at 5%, whiskers = 95% interval)",
        yaxis_title="Coefficient",
        height=380,
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(0,0,0,0)"
    )

    st.plotly_chart(fig, use_container_width=True)

    table = pd.DataFrame({
        "Coefficient": betas,
        "Std. error": dl.bse.drop("const"),
        "t-stat": dl.tvalues.drop("const"),
        "p-value": dl.pvalues.drop("const")
    })

    st.dataframe(table.round(4), use_container_width=True)

    long_run = betas.sum()

    # Mean lag only makes sense when the coefficients share one sign
    same_sign = (betas > 0).all() or (betas < 0).all()
    weights = np.arange(len(betas))
    mean_lag = (weights * betas.values).sum() / long_run if same_sign and long_run != 0 else np.nan

    m1, m2, m3, m4 = st.columns(4)
    m1.metric("Impact multiplier (β0)", f"{betas.iloc[0]:.3f}")
    m2.metric("Long-run multiplier (Σβ)", f"{long_run:.3f}")
    m3.metric("Mean lag", f"{mean_lag:.2f} {unit}s" if not np.isnan(mean_lag) else "n/a")
    m4.metric("R²", f"{dl.rsquared:.3f}")

    if np.isnan(mean_lag):
        st.caption(
            "Mean lag is shown only when all lag coefficients have the same sign. "
            "Here they mix positive and negative values, so it would be misleading."
        )

    significant = [name for name, p in dl.pvalues.drop("const").items() if p < 0.05]

    if significant:
        st.info(
            f"Significant effects of **{factor}** on **{bank}**: {', '.join(significant)}. "
            f"If the factor rises 1% in every {unit}, the bank is expected to move about "
            f"**{long_run:.2f}%** in total."
        )
    else:
        st.info(
            f"No lag of **{factor}** is statistically significant for **{bank}** here."
        )

    # ---------------------------------------------------------
    # 2. Koyck transformation
    # y_t = a + b x_t + lambda y_(t-1) + v_t
    # ---------------------------------------------------------

    st.subheader("2. Koyck model (geometric lags)")

    st.latex(r"y_t = \alpha + \beta x_t + \lambda y_{t-1} + v_t")

    st.write(
        "The Koyck model assumes the effect of the factor fades by a constant "
        "fraction λ every period, so only one lag of the bank's own return is needed."
    )

    k = pd.concat({
        "y": data["y"],
        "x": data["x"],
        "y_lag": data["y"].shift(1)
    }, axis=1).dropna()

    koyck = sm.OLS(k["y"], sm.add_constant(k[["x", "y_lag"]])).fit(
        cov_type="HAC", cov_kwds={"maxlags": 4}
    )

    beta = koyck.params["x"]
    lam = koyck.params["y_lag"]

    k1, k2, k3, k4 = st.columns(4)
    k1.metric("Short-run effect (β)", f"{beta:.3f}")
    k2.metric("λ (speed of decay)", f"{lam:.3f}", help=f"p-value {koyck.pvalues['y_lag']:.3f}")

    if 0 < lam < 1:
        long_run_k = beta / (1 - lam)
        mean_lag_k = lam / (1 - lam)
        median_lag_k = np.log(0.5) / np.log(lam)

        k3.metric("Long-run effect β/(1-λ)", f"{long_run_k:.3f}")
        k4.metric("Mean lag λ/(1-λ)", f"{mean_lag_k:.2f} {unit}s")

        lags = np.arange(0, 11)
        fig2 = go.Figure(go.Bar(x=[f"t-{i}" if i else "t" for i in lags], y=beta * lam ** lags, marker_color="#7C5CFF"))
        fig2.update_layout(
            title="Implied effect of the factor at each lag: β·λⁱ",
            yaxis_title="Effect",
            height=320,
            paper_bgcolor="rgba(0,0,0,0)",
            plot_bgcolor="rgba(0,0,0,0)"
        )
        st.plotly_chart(fig2, use_container_width=True)

        st.info(
            f"About half of the total effect is felt within **{median_lag_k:.1f} {unit}s**. "
            f"The effect shrinks by {(1 - lam) * 100:.0f}% each {unit}."
        )
    else:
        k3.metric("Long-run effect", "n/a")
        k4.metric("Mean lag", "n/a")

        st.warning(
            "λ is outside the range 0 to 1, so the geometric-lag story does not hold "
            "for this pair (the Koyck model needs a stable, positive decay). "
            "This is common for daily stock returns, which have little memory. "
            "Try weekly data or another factor."
        )

    with st.expander("Notes for your report"):
        st.markdown(
            "- Returns (not prices) are used, because prices are non-stationary and would give spurious results.\n"
            "- Standard errors are HAC (Newey-West), which stay reliable when errors are autocorrelated.\n"
            "- The Koyck model puts a lagged dependent variable on the right-hand side; if errors are "
            "autocorrelated, its estimates can be biased. Compare it with the model in section 1.\n"
            "- Different factors often move together, so each regression here uses **one factor at a time**."
        )
