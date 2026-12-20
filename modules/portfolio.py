import streamlit as st
import plotly.express as px
import pandas as pd
import numpy as np
from utils.data import get_multiple_stock_data, BANKS


def render():

    st.title("Portfolio Analysis")
    st.write("Explore portfolio performance using selected market assets.")

    # ============================================================
    # ########## MAKE CHANGES HERE: ASSET SELECTION ##########
    # ============================================================

    stock_options = BANKS

    selected_assets = st.multiselect(
        "Select Portfolio Assets",
        options=list(stock_options.keys()),
        default=list(BANKS.keys())
    )

    period = st.selectbox(
        "Portfolio Period",
        ["6mo", "1y", "2y", "5y"],
        index=1
    )

    # ============================================================
    # ########## END CUSTOMIZATION ZONE ##########
    # ============================================================

    if not selected_assets:
        st.info("Select at least one asset.")
        return

    tickers = [
        stock_options[asset] for asset in selected_assets
    ]

    try:
        prices = get_multiple_stock_data(tickers, period)

        if prices.empty or len(prices.columns) == 0:
            st.warning("Unable to retrieve portfolio data.")
            return

        prices = prices.dropna()

        # ============================================================
        # ########## MAKE CHANGES HERE: PORTFOLIO WEIGHTS ##########
        # ============================================================

        st.subheader("Your Portfolio Weights")
        st.caption("Set any weights. They are rescaled to add up to 100%.")

        ticker_to_name = {v: k for k, v in BANKS.items()}
        slider_cols = st.columns(len(prices.columns))

        raw_weights = [
            slider_cols[i].slider(
                ticker_to_name.get(col, col),
                0, 100, 100 // len(prices.columns),
                key=f"weight_{col}"
            )
            for i, col in enumerate(prices.columns)
        ]

        if sum(raw_weights) == 0:
            st.warning("Give at least one bank a non-zero weight.")
            return

        weights = [w / sum(raw_weights) for w in raw_weights]

        # ============================================================
        # ########## END CUSTOMIZATION ZONE ##########
        # ============================================================

        returns = prices.pct_change().dropna()

        portfolio_returns = returns.dot(weights)

        cumulative_returns = (
            1 + portfolio_returns
        ).cumprod()

        st.subheader("Portfolio Performance")

        # Risk metrics (risk-free rate assumed 6.5% p.a.)
        years = len(portfolio_returns) / 252
        annual_return = cumulative_returns.iloc[-1] ** (1 / years) - 1
        annual_vol = portfolio_returns.std() * np.sqrt(252)
        sharpe = (annual_return - 0.065) / annual_vol
        max_dd = (cumulative_returns / cumulative_returns.cummax() - 1).min()

        m1, m2, m3, m4 = st.columns(4)
        m1.metric("Cumulative Return", f"{(cumulative_returns.iloc[-1] - 1) * 100:.2f}%")
        m2.metric("Annual Volatility", f"{annual_vol * 100:.2f}%")
        m3.metric("Sharpe Ratio", f"{sharpe:.2f}")
        m4.metric("Max Drawdown", f"{max_dd * 100:.2f}%")

        fig = px.line(
            cumulative_returns,
            title="Portfolio Growth of 1 Unit of Capital",
            labels={"value": "Portfolio Value", "index": "Date"}
        )

        fig.update_layout(template="plotly_dark")

        st.plotly_chart(fig, use_container_width=True)

        st.subheader("Asset Allocation")

        allocation = pd.DataFrame({
            "Asset": prices.columns,
            "Weight": weights
        })

        fig_allocation = px.pie(
            allocation,
            names="Asset",
            values="Weight",
            title="Portfolio Weights"
        )

        fig_allocation.update_layout(template="plotly_dark")

        st.plotly_chart(fig_allocation, use_container_width=True)

        st.subheader("Individual Asset Returns")

        asset_returns = (
            prices.iloc[-1] / prices.iloc[0] - 1
        ) * 100

        st.dataframe(
            asset_returns.rename("Return (%)").to_frame(),
            use_container_width=True
        )

    except Exception as e:
        st.error(f"Unable to analyse portfolio: {e}")
