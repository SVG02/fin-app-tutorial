import importlib
import os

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
    initial_sidebar_state="expanded"
)

# NMIMS logo at the top of the sidebar (skipped quietly if the file is missing)
if os.path.exists("assets/download.png"):
    st.logo("assets/download.png")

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

.nav-group {
    font-size: 0.8rem;
    font-weight: 700;
    color: #7C5CFF;
    margin: 0.8rem 0 0.1rem;
}
</style>
""", unsafe_allow_html=True)


st.sidebar.title(f"💠 {APP_NAME}")
st.sidebar.caption(APP_TAGLINE)

ticker_banner()


# ============================================================
# ########## MAKE CHANGES HERE: TEAM AND MENTOR ##########
# ============================================================

MENTOR = "Dr. Neha Chhabra Roy"

TEAM = [
    ("Srishti Sarda", "E048"),
    ("Preet Parihar", "E030"),
    ("Tushar Vaswani", "E057"),
    ("Apeksha Chaudhary", "G011"),
    ("Aditya Hirani", "G007"),
    ("Swarangi Gulalkari", "G056"),
]


# ============================================================
# ########## MAKE CHANGES HERE: PAGE CATEGORIES ##########
# ============================================================

# category -> list of (menu title, file name in /modules, icon, description)
# A page appears only if its file exists in /modules.
CATEGORIES = {
    "Portfolio": [
        ("Portfolio Analysis", "portfolio", "📈", "Explore portfolio allocation and returns."),
        ("Portfolio Optimiser", "portfolio_optimizer", "🎯", "Min-risk, max-Sharpe and mean-reversion portfolios."),
        ("Markov & Goal Programming", "markov_goal", "🎲", "State-transition chains and goal-programming portfolios."),
    ],
    "Trading strategies": [
        ("Moving Averages", "moving_averages", "📊", "Explore SMA indicators and price trends."),
        ("Algorithmic Trading", "algorithmic_trading", "🤖", "Experiment with rule-based trading strategies."),
        ("Strategy Lab", "algo_lab", "🧪", "RSI, MACD and volume-based trading rules."),
    ],
    "Modelling and forecasting": [
        ("GARCH Modelling", "garch", "📉", "Estimate and visualize financial volatility."),
        ("Distributed Lag Models", "distributed_lag", "⏳", "How bank returns react to the Nifty, rupee, oil and VIX."),
        ("Decision Tree & Random Forest", "tree_models", "🌲", "Predict next-day direction with tree models."),
        ("ML Models", "ml_models", "🧠", "Random Forest, Logistic Regression, SVM and Decision Tree compared."),
    ],
    "Bank insights": [
        ("Data Wrangling", "data_wrangling", "🧹", "Check, clean and prepare the price data."),
        ("Financial Analytics", "analytics", "🔍", "Explore descriptive statistics and correlations."),
        ("Bank Reliability", "reliability", "🛡️", "Which bank's trading signals can be trusted most?"),
        ("News & Recommendation", "news_reco", "📰", "Latest headlines and a plain-words outlook for each bank."),
    ],
}

# ============================================================
# ########## END CUSTOMIZATION ZONE ##########
# ============================================================


def home():

    st.title(f"{APP_NAME} | Bank Analytics")

    st.write(
        "An interactive financial analytics application comparing "
        "Federal Bank, IDFC First Bank, Yes Bank and HDFC Bank."
    )

    with st.container(border=True):
        st.markdown(f"**Mentor:** {MENTOR}")
        st.markdown("**Team**")
        for start in range(0, len(TEAM), 3):
            cols = st.columns(3)
            for col, (name, roll) in zip(cols, TEAM[start:start + 3]):
                col.markdown(f"{name}  \n:gray[{roll}]")

    bank_cards()
    market_pulse()

    st.divider()

    st.subheader("Available Modules")

    for category, tiles in available.items():
        st.markdown(f"#### {category}")
        cols = st.columns(3)
        for col, (page, icon, description) in zip(cols, tiles):
            with col:
                st.page_link(page, label=f"**{page.title}**", icon=icon)
                st.caption(description)

    st.divider()

    st.info("Select a module from the sidebar to get started.")


# Load every page file that exists, grouped by category
home_page = st.Page(home, title="Home", default=True)
all_pages = [home_page]
available = {}

for category, items in CATEGORIES.items():
    for title, module_name, icon, description in items:
        try:
            module = importlib.import_module(f"modules.{module_name}")
        except ImportError:
            continue    # file not added (or a package is missing): skip this page
        page = st.Page(module.render, title=title, url_path=module_name)
        all_pages.append(page)
        available.setdefault(category, []).append((page, icon, description))

# Streamlit's own menu is hidden so we can draw it under the app name
current_page = st.navigation(all_pages, position="hidden")

with st.sidebar:
    st.page_link(home_page, label="Home", icon="🏠")
    for category, tiles in available.items():
        st.markdown(f'<div class="nav-group">{category}</div>', unsafe_allow_html=True)
        for page, icon, _ in tiles:
            st.page_link(page, label=page.title, icon=icon)

current_page.run()
