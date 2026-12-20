import streamlit as st
import plotly.express as px
import pandas as pd
import numpy as np
from utils.data import get_multiple_stock_data, BANKS


def render():

    st.title("Financial Analytics")
    st.write("Explore descriptive statistics and relationships between assets.")

    # ============================================================
    # ########## MAKE CHANGES HERE: ASSET SELECTION ##########
    # ============================================================

    stock_options = BANKS

    selected_assets = st.multiselect(
        "Select Assets",
        options=list(stock_options.keys()),
        default=list(BANKS.keys())
    )

    period = st.selectbox(
        "Analysis Period",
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

        if prices.empty:
            st.warning("No data available.")
            return

        returns = prices.pct_change().dropna()

        st.subheader("Historical Prices")
        st.dataframe(prices.tail(10), use_container_width=True)

        st.subheader("Descriptive Statistics")

        st.dataframe(
            prices.describe(),
            use_container_width=True
        )

        st.subheader("Risk Summary")

        ticker_to_name = {v: k for k, v in BANKS.items()}
        years = len(returns) / 252
        total = (1 + returns).prod()
        wealth = (1 + returns).cumprod()

        risk_table = pd.DataFrame({
            "Annual Return (%)": (total ** (1 / years) - 1) * 100,
            "Annual Volatility (%)": returns.std() * np.sqrt(252) * 100,
            "Max Drawdown (%)": (wealth / wealth.cummax() - 1).min() * 100,
            "Worst Day (%)": returns.min() * 100,
            "Best Day (%)": returns.max() * 100,
        })
        risk_table["Return / Risk"] = (
            risk_table["Annual Return (%)"] / risk_table["Annual Volatility (%)"]
        )
        risk_table.index = [ticker_to_name.get(c, c) for c in risk_table.index]

        st.dataframe(risk_table.round(2), use_container_width=True)

        st.subheader("Drawdown")

        drawdown = (wealth / wealth.cummax() - 1) * 100
        drawdown.columns = [ticker_to_name.get(c, c) for c in drawdown.columns]

        fig_dd = px.line(
            drawdown,
            title="Drop from Previous Peak (%)"
        )

        fig_dd.update_layout(template="plotly_dark")

        st.plotly_chart(fig_dd, use_container_width=True)

        st.subheader("Daily Returns")

        fig_returns = px.line(
            returns,
            title="Daily Percentage Returns"
        )

        fig_returns.update_layout(template="plotly_dark")

        st.plotly_chart(fig_returns, use_container_width=True)

        st.subheader("Correlation Matrix")

        correlation = returns.corr()

        fig_corr = px.imshow(
            correlation,
            text_auto=".2f",
            color_continuous_scale="RdBu",
            zmin=-1,
            zmax=1,
            title="Asset Return Correlations"
        )

        fig_corr.update_layout(template="plotly_dark")

        st.plotly_chart(fig_corr, use_container_width=True)

    except Exception as e:
        st.error(f"Unable to run analytics: {e}")
