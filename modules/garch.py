
import streamlit as st
import plotly.graph_objects as go
from arch import arch_model
from utils.data import get_stock_data, BANKS


def render():

    st.title("GARCH Volatility Modelling")
    st.write("Estimate and visualize conditional volatility using GARCH models.")

    # ============================================================
    # ########## MAKE CHANGES HERE: MODEL SETTINGS ##########
    # ============================================================

        bank = st.selectbox("Select Bank", list(BANKS.keys()))
    ticker = BANKS[bank]

    period = st.selectbox(
        "Historical Period",
        ["1y", "2y", "5y"],
        index=1
    )

    distribution = st.selectbox(
        "Error Distribution",
        ["normal", "t", "skewt"],
        index=0
    )

    # ============================================================
    # ########## END CUSTOMIZATION ZONE ##########
    # ============================================================

    try:
        df = get_stock_data(ticker, period, "1d")

        if df.empty or len(df) < 50:
            st.warning("At least 50 observations are recommended.")
            return

        returns = df["Close"].pct_change().dropna() * 100

        # ============================================================
        # ########## MAKE CHANGES HERE: GARCH MODEL ##########
        # ============================================================

        model = arch_model(
            returns,
            mean="Constant",
            vol="GARCH",
            p=1,
            q=1,
            dist=distribution
        )

        with st.spinner("Estimating GARCH model..."):
            result = model.fit(disp="off")

        # ============================================================
        # ########## END CUSTOMIZATION ZONE ##########
        # ============================================================

        st.subheader("Model Results")
        st.text(str(result.summary()))

        st.subheader("Conditional Volatility")

        fig = go.Figure()

        fig.add_trace(go.Scatter(
            x=result.conditional_volatility.index,
            y=result.conditional_volatility,
            name="Conditional Volatility"
        ))

        fig.update_layout(
            title="GARCH(1,1) Conditional Volatility",
            xaxis_title="Date",
            yaxis_title="Volatility (%)",
            template="plotly_dark"
        )

        st.plotly_chart(fig, use_container_width=True)

        st.metric(
            "Latest Estimated Volatility",
            f"{result.conditional_volatility.iloc[-1]:.3f}%"
        )

    except Exception as e:
        st.error(f"Unable to run GARCH model: {e}")
