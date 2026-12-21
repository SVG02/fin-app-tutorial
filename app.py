import importlib

import streamlit as st

# ============================================================
# Your original pages (these files already exist in your repo)
# ============================================================
from modules import moving_averages
from modules import garch
from modules import algorithmic_trading
from modules import portfolio
from modules import analytics


# ============================================================
# ########## MAKE CHANGES HERE: APPLICATION CONFIGURATION ##########
# ============================================================

st.set_page_config(
    page_title="BankPulse",
    page_icon="💠",
    layout="wide",
    initial_sidebar_state="expanded"      # sidebar is open when the app loads
)

# ============================================================
# ########## END CUSTOMIZATION ZONE ##########
# ============================================================


# ============================================================
# Optional look-and-feel (utils/ui_extras.py). If you have not added
# that file, the app still runs with the default look.
# ============================================================
try:
    from utils.ui_extras import (
        APP_NAME,
        APP_TAGLINE,
        inject_css,
        ticker_banner,
        bank_cards,
        market_pulse,
    )
    HAS_EXTRAS = True
except ImportError:
    APP_NAME = "BankPulse"
    APP_TAGLINE = "Live pulse of four private banks"
    HAS_EXTRAS = False

    def inject_css():
        pass

    def ticker_banner():
        pass

    def bank_cards():
        pass

    def market_pulse():
        pass

inject_css()


# ============================================================
# Keep the sidebar permanently open (hides the collapse arrow)
# ============================================================
st.markdown("""
<style>
[data-testid="stSidebarCollapseButton"],
[data-testid="stSidebarCollapsedControl"],
[data-testid="collapsedControl"] {
    display: none !important;
}

section[data-testid="stSidebar"] div[role="radiogroup"] label {
    padding: 0.15rem 0;
}
</style>
""", unsafe_allow_html=True)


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
}

# Extra pages: each one appears in the menu only if its file exists in /modules.
# (menu title, file name without .py, short description for the Home page)
OPTIONAL_PAGES = [
    ("Data Wrangling", "data_wrangling", "🧹", "Check, clean and prepare the price data."),
    ("Distributed Lag Models", "distributed_lag", "⏳", "How bank returns react to the Nifty, rupee, oil and VIX."),
    ("Portfolio Optimiser", "portfolio_optimizer", "🎯", "Min-risk, max-Sharpe and mean-reversion portfolios."),
    ("Markov & Goal Programming", "markov_goal", "🎲", "State-transition chains and goal-programming portfolios."),
    ("Strategy Lab", "algo_lab", "🧪", "RSI, MACD and volume-based trading rules."),
    ("Decision Tree & Random Forest", "tree_models", "🌲", "Predict next-day direction with tree models."),
    ("Bank Reliability", "reliability", "🛡️", "Which bank's trading signals can be trusted most?"),
]

extra_tiles = []

for title, module_name, icon, description in OPTIONAL_PAGES:
    try:
        module = importlib.import_module(f"modules.{module_name}")
        pages[title] = module.render
        extra_tiles.append((icon, title, description))
    except Exception:
        pass    # file not added (or a package is missing): just skip this page

# A radio list keeps every page visible in the sidebar at all times
selected_page = st.sidebar.radio(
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

    tiles = [
        ("📈", "Portfolio", "Explore portfolio allocation and returns."),
        ("📉", "GARCH", "Estimate and visualize financial volatility."),
        ("🤖", "Algorithmic Trading", "Experiment with rule-based trading strategies."),
        ("📊", "Moving Averages", "Explore SMA indicators and price trends."),
        ("🔍", "Analytics", "Explore descriptive statistics and correlations."),
    ] + extra_tiles

    for start in range(0, len(tiles), 3):
        cols = st.columns(3)
        for col, (icon, title, description) in zip(cols, tiles[start:start + 3]):
            with col:
                st.markdown(f"### {icon} {title}")
                st.write(description)

    st.divider()

    st.info(
        "Select a module from the sidebar to get started."
    )

else:

    pages[selected_page]()
