
import streamlit as st
import plotly.graph_objects as go
import pandas as pd
from utils.data import get_stock_data, BANKS


def render():

    st.title("Algorithmic Trading")
    st.write("Build and evaluate a simple rule-based trading strategy.")

    # ==============================================================
    # ########## MAKE CHANGES HERE: STRATEGY SETTINGS ##########
    # ============================================================

        bank = st.selectbox("Select Bank", list(BANKS.keys()))
    ticker = BANKS[bank]

    period = st.selectbox(
        "Backtesting Period",
        ["6mo", "1y", "2y", "5y"],
        index=1
    )

    short_window = st.slider(
        "Short SMA",
        5, 50, 7
    )

    long_window = st.slider(
        "Long SMA",
        20, 200, 30
    )

    # ============================================================
    # ########## END CUSTOMIZATION ZONE ##########
    # ============================================================

    if short_window >= long_window:
        st.warning("Short SMA must be smaller than Long SMA.")
        return

    try:
        df = get_stock_data(ticker, period, "1d")

        if df.empty:
            st.warning("No market data available.")
            return

        # ============================================================
        # ########## MAKE CHANGES HERE: STRATEGY LOGIC ##########
        # ============================================================

        df["Short_SMA"] = df["Close"].rolling(short_window).mean()
        df["Long_SMA"] = df["Close"].rolling(long_window).mean()

        df["Signal"] = (
            df["Short_SMA"] > df["Long_SMA"]
        ).astype(int)

        df["Position"] = df["Signal"].diff()

        df["Market_Return"] = df["Close"].pct_change()

        # Use previous day's signal to avoid look-ahead bias.
        df["Strategy_Return"] = (
            df["Signal"].shift(1) * df["Market_Return"]
        )

        df["Buy_Hold"] = (
            1 + df["Market_Return"].fillna(0)
        ).cumprod()

        df["Strategy"] = (
            1 + df["Strategy_Return"].fillna(0)
        ).cumprod()

        # ============================================================
        # ########## END CUSTOMIZATION ZONE ##########
        # ============================================================

        st.subheader("Price and Trading Signals")

        fig = go.Figure()

        fig.add_trace(go.Scatter(
            x=df.index,
            y=df["Close"],
            name="Closing Price"
        ))

        fig.add_trace(go.Scatter(
            x=df.index,
            y=df["Short_SMA"],
            name=f"SMA {short_window}"
        ))

        fig.add_trace(go.Scatter(
            x=df.index,
            y=df["Long_SMA"],
            name=f"SMA {long_window}"
        ))

        buy_signals = df[df["Position"] == 1]
        sell_signals = df[df["Position"] == -1]

        fig.add_trace(go.Scatter(
            x=buy_signals.index,
            y=buy_signals["Close"],
            mode="markers",
            name="Buy",
            marker=dict(symbol="triangle-up", size=10)
        ))

        fig.add_trace(go.Scatter(
            x=sell_signals.index,
            y=sell_signals["Close"],
            mode="markers",
            name="Sell",
            marker=dict(symbol="triangle-down", size=10)
        ))

        fig.update_layout(template="plotly_dark", height=550)

        st.plotly_chart(fig, use_container_width=True)

        st.subheader("Strategy Performance")

        performance = go.Figure()

        performance.add_trace(go.Scatter(
            x=df.index,
            y=df["Buy_Hold"],
            name="Buy and Hold"
        ))

        performance.add_trace(go.Scatter(
            x=df.index,
            y=df["Strategy"],
            name="SMA Strategy"
        ))

        performance.update_layout(
            title="Growth of 1 Unit of Capital",
            template="plotly_dark"
        )

        st.plotly_chart(performance, use_container_width=True)

        col1, col2 = st.columns(2)

        with col1:
            st.metric(
                "Strategy Return",
                f"{(df['Strategy'].iloc[-1] - 1) * 100:.2f}%"
            )

        with col2:
            st.metric(
                "Buy and Hold Return",
                f"{(df['Buy_Hold'].iloc[-1] - 1) * 100:.2f}%"
            )

        st.caption(
            "Illustrative backtest. Transaction costs, slippage and taxes "
            "are not included."
        )

    except Exception as e:
        st.error(f"Unable to run strategy: {e}")
