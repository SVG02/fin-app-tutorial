import streamlit as st

from modules import moving_averages
from modules import garch
from modules import algorithmic_trading
from modules import portfolio
from modules import analytics
from utils.data import get_multiple_stock_data, BANKS


# ============================================================
# ########## MAKE CHANGES HERE: APPLICATION CONFIGURATION ##########
# ============================================================

st.set_page_config(
    page_title="FINA Template",
    page_icon="📊",
    layout="wide"
)

# ============================================================
# ########## END CUSTOMIZATION ZONE ##########
# ============================================================


# ============================================================
# ########## MAKE CHANGES HERE: LOOK AND FEEL (CSS) ##########
# ============================================================

st.markdown("""
<style>
    .block-container { padding-top: 2rem; max-width: 1150px; }

    h1, h2, h3 { letter-spacing: -0.01em; }
    h1 { color: #F2B134; }

    /* metric cards */
    div[data-testid="stMetric"] {
        background: #131A23;
        border: 1px solid #232D3A;
        border-left: 4px solid #F2B134;
        border-radius: 10px;
        padding: 0.8rem 1rem;
    }

    section[data-testid="stSidebar"] { border-right: 1px solid #232D3A; }
    footer { visibility: hidden; }
</style>
""", unsafe_allow_html=True)

# ============================================================
# ########## END CUSTOMIZATION ZONE ##########
# ============================================================


st.sidebar.title("FINA")
st.sidebar.caption("Bank Analytics: Federal, IDFC First, Yes and HDFC")

# ============================================================
# ########## MAKE CHANGES HERE: PAGE NAVIGATION ##########
# ============================================================

pages = {
    "Home": None,
    "Portfolio Analysis": portfolio.render,
    "GARCH Modelling": garch.render,
    "Algorithmic Trading": algorithmic_trading.render,
    "Moving Averages": moving_averages.render,
    "Financial Analytics": analytics.render
}

selected_page = st.sidebar.selectbox(
    "Navigate",
    list(pages.keys())
)

# ============================================================
# ########## END CUSTOMIZATION ZONE ##########
# ============================================================


if selected_page == "Home":

    st.title("FINA | Bank Analytics")

    st.write(
        "An interactive financial analytics application comparing "
        "Federal Bank, IDFC First Bank, Yes Bank and HDFC Bank."
    )

    # Latest price strip for the four banks
    try:
        latest = get_multiple_stock_data(list(BANKS.values()), "5d")
        strip = st.columns(len(BANKS))

        for col, (name, ticker) in zip(strip, BANKS.items()):
            if ticker in latest.columns:
                series = latest[ticker].dropna()
                change = (series.iloc[-1] / series.iloc[-2] - 1) * 100
                col.metric(name, f"₹{series.iloc[-1]:,.2f}", f"{change:+.2f}%")
    except Exception:
        st.caption("Live prices are unavailable right now.")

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

    st.divider()

    st.info(
        "Select a module from the sidebar to get started."
    )

else:

    pages[selected_page]()
