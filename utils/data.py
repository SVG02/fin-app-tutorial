import streamlit as st
import yfinance as yf
import pandas as pd


# ============================================================
# ########## MAKE CHANGES HERE: YOUR BANKS ##########
# ============================================================

BANKS = {
    "Federal Bank": "FEDERALBNK.NS",
    "IDFC First Bank": "IDFCFIRSTB.NS",
    "Yes Bank": "YESBANK.NS",
    "HDFC Bank": "HDFCBANK.NS"
}

# ============================================================
# ########## END CUSTOMIZATION ZONE ##########
# ============================================================


# ============================================================
# ########## MAKE CHANGES HERE: DATA FETCHING SETTINGS ##########
# ============================================================

@st.cache_data(ttl=900)
def get_stock_data(ticker, period="1y", interval="1d"):

    data = yf.Ticker(ticker).history(
        period=period,
        interval=interval,
        auto_adjust=True
    )

    if data.empty:
        raise ValueError(f"No data found for {ticker}")

    return data


@st.cache_data(ttl=900)
def get_multiple_stock_data(tickers, period="1y"):

    stock_data = {}

    for ticker in tickers:

        data = yf.Ticker(ticker).history(
            period=period,
            interval="1d",
            auto_adjust=True
        )

        if not data.empty:
            stock_data[ticker] = data["Close"]

    if not stock_data:
        raise ValueError("No market data could be retrieved.")

    prices = pd.DataFrame(stock_data)

    return prices.dropna(how="all")


# ============================================================
# ########## END CUSTOMIZATION ZONE ##########
# ============================================================
