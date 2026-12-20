import streamlit as st
import yfinance as yf
import pandas as pd
import plotly.graph_objects as go
from utils.data import BANKS


def render():

    st.title("Moving Average Analysis")
    st.write("Explore Simple Moving Averages using historical market data.")

    # ============================================================
    # ########## MAKE CHANGES HERE: STOCK SELECTION ##########
    # ============================================================

    stock_options = BANKS

    selected_stock = st.selectbox(
        "Select Company",
        list(stock_options.keys())
    )

    ticker = stock_options[selected_stock]

    # ============================================================
    # ########## END CUSTOMIZATION ZONE ##########
    # ============================================================


    # ============================================================
    # ########## MAKE CHANGES HERE: DATA PERIOD ##########
    # ============================================================

    col1, col2 = st.columns(2)

    with col1:
        period = st.selectbox(
            "Historical Period",
            ["6mo", "1y", "2y", "5y"],
            index=1
        )

    with col2:
        interval = st.selectbox(
            "Data Interval",
            ["1d", "1wk", "1mo"],
            index=0
        )

    # ============================================================
    # ########## END CUSTOMIZATION ZONE ##########
    # ============================================================


    # Fetch Yahoo Finance data

    @st.cache_data(ttl=900)
    def fetch_data(ticker, period, interval):

        data = yf.Ticker(ticker).history(
            period=period,
            interval=interval,
            auto_adjust=True
        )

        return data


    try:
        with st.spinner("Fetching market data..."):
            df = fetch_data(ticker, period, interval)

        if df.empty:
            st.error("No market data found. Please try another ticker.")
            return

    except Exception as e:
        st.error(f"Unable to fetch data: {e}")
        return


    st.success(f"Loaded data for {selected_stock} ({ticker})")

    # ============================================================
    # ########## MAKE CHANGES HERE: SMA PARAMETERS ##########
    # ============================================================

    st.subheader("Moving Average Parameters")

    available_smas = [7, 14, 21, 50, 100, 200]

    selected_smas = st.multiselect(
        "Select SMA periods",
        options=available_smas,
        default=[7, 14]
    )

    custom_sma = st.number_input(
        "Add Custom SMA Period",
        min_value=2,
        max_value=500,
        value=30,
        step=1
    )

    add_custom = st.checkbox("Include Custom SMA", value=False)

    if add_custom:
        selected_smas = selected_smas + [custom_sma]

    selected_smas = sorted(set(selected_smas))

    # ============================================================
    # ########## END CUSTOMIZATION ZONE ##########
    # ============================================================


    # Calculate moving averages

    for sma in selected_smas:
        df[f"SMA_{sma}"] = df["Close"].rolling(
            window=sma
        ).mean()


    # ============================================================
    # ########## MAKE CHANGES HERE: CHART CONFIGURATION ##########
    # ============================================================

    st.subheader("Price and Moving Average Chart")

    fig = go.Figure()

    fig.add_trace(
        go.Scatter(
            x=df.index,
            y=df["Close"],
            name="Closing Price",
            line=dict(width=2)
        )
    )

    for sma in selected_smas:

        fig.add_trace(
            go.Scatter(
                x=df.index,
                y=df[f"SMA_{sma}"],
                name=f"SMA {sma}",
                line=dict(width=1.5)
            )
        )

    fig.update_layout(
        title=f"{selected_stock} - Moving Average Analysis",
        xaxis_title="Date",
        yaxis_title="Price",
        template="plotly_dark",
        hovermode="x unified",
        height=600
    )

    st.plotly_chart(fig, use_container_width=True)

    # ============================================================
    # ########## END CUSTOMIZATION ZONE ##########
    # ============================================================


    # ============================================================
    # ########## MAKE CHANGES HERE: DATA OUTPUT ##########
    # ============================================================

    st.subheader("Latest Market Data")

    latest_price = df["Close"].iloc[-1]

    st.metric(
        "Latest Closing Price",
        f"{latest_price:,.2f}"
    )

    if selected_smas:

        st.subheader("Latest SMA Values")

        latest_values = {
            f"SMA {sma}": round(df[f"SMA_{sma}"].iloc[-1], 2)
            for sma in selected_smas
        }

        st.dataframe(
            pd.DataFrame([latest_values]),
            use_container_width=True
        )

    with st.expander("View Historical Data"):
        st.dataframe(
            df.tail(30),
            use_container_width=True
        )

    # ============================================================
    # ########## END CUSTOMIZATION ZONE ##########
    # ============================================================
