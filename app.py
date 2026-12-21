import streamlit as st

from modules import moving_averages
from modules import garch
from modules import algorithmic_trading
from modules import portfolio
from modules import analytics
from modules import distributed_lag
from modules import reliability
from modules import portfolio_optimizer
from utils.ui_extras import (
    APP_NAME,
    APP_TAGLINE,
    inject_css,
    ticker_banner,
    bank_cards,
    market_pulse,
)


# ============================================================
# ########## MAKE CHANGES HERE: APPLICATION CONFIGURATION ##########
# ============================================================

st.set_page_config(
    page_title="BankPulse",
    page_icon="💠",
    layout="wide"
)

# ============================================================
# ########## END CUSTOMIZATION ZONE ##########
# ============================================================


inject_css()


st.sidebar.title(f"💠 {APP_NAME}")
st.sidebar.caption(APP_TAGLINE)

ticker_banner()

# ============================================================
# ########## MAKE CHANGES HERE: PAGE NAVIGATION ##########
# ============================================================

pages = {
    "Home": None,
    "Portfolio Analysis": portfolio.render,
    "GARCH Modelling": garch.render,
    "Algorithmic Trading": algorithmic_trading.render,
    "Moving Averages": moving_averages.render,
    "Financial Analytics": analytics.render,
    "Distributed Lag Models": distributed_lag.render,
    "Portfolio Optimiser": portfolio_optimizer.render,
    "Bank Reliability": reliability.render
}

selected_page = st.sidebar.selectbox(
    "Navigate",
    list(pages.keys())
)

# ============================================================
# ########## END CUSTOMIZATION ZONE ##########
# ============================================================


if selected_page == "Home":

    st.title(f"{APP_NAME} | Bank Analytics")

    st.write(
        "An interactive financial analytics application comparing "
        "Federal Bank, IDFC First Bank, Yes Bank and HDFC Bank."
    )

    bank_cards()
    market_pulse()

    st.divider()

    st.subheader("Available Modules")

    col1, col2, col3 = st.columns(3)

    with col1:
        st.markdown("### 📈 Portfolio")
        st.write("Explore portfolio allocation and returns.")

    with col2:
        st.markdown("### 📉 GARCH")
        st.write("Estimate and visualize financial volatility.")

    with col3:
        st.markdown("### 🤖 Algorithmic Trading")
        st.write("Experiment with rule-based trading strategies.")

    col4, col5, col6 = st.columns(3)

    with col4:
        st.markdown("### 📊 Moving Averages")
        st.write("Explore SMA indicators and price trends.")

    with col5:
        st.markdown("### 🔍 Analytics")
        st.write("Explore descriptive statistics and correlations.")

    with col6:
        st.markdown("### 🛠️ Open Source")
        st.write("Fork the project and customize your own modules.")

    col7, col8, col9 = st.columns(3)

    with col7:
        st.markdown("### ⏳ Distributed Lag")
        st.write("How bank returns react to the Nifty, rupee, oil and VIX over time.")

    with col8:
        st.markdown("### 🎯 Portfolio Optimiser")
        st.write("Min-risk, max-Sharpe and mean-reversion portfolios.")

    with col9:
        st.markdown("### 🛡️ Bank Reliability")
        st.write("Which bank's trading signals can be trusted most?")

    st.divider()

    st.info(
        "Select a module from the sidebar to get started."
    )

else:

    pages[selected_page]()
