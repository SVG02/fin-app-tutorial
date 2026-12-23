import numpy as np
import pandas as pd
import streamlit as st
import plotly.graph_objects as go
from sklearn.ensemble import RandomForestClassifier
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import (
    accuracy_score, precision_score, recall_score, f1_score,
    roc_auc_score, roc_curve, confusion_matrix
)
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler
from sklearn.svm import SVC
from sklearn.tree import DecisionTreeClassifier, export_text

from utils.data import get_stock_data, BANKS

# ============================================================
# ########## MAKE CHANGES HERE: ML SETTINGS ##########
# ============================================================

TEST_SHARE = 0.20       # the latest 20% of days are kept aside to test the models
MIN_ROWS = 200          # fewer labelled days than this: the page asks for a longer history
RANDOM_STATE = 42

MODEL_COLOURS = {
    "Logistic Regression": "#4DA3FF",
    "Decision Tree": "#FFB547",
    "Random Forest": "#2EE6B6",
    "SVM": "#FF6B8B",
}

# ============================================================
# ########## END CUSTOMIZATION ZONE ##########
# ============================================================


def rsi(px, n=14):
    d = px.diff()
    up = d.clip(lower=0).ewm(alpha=1 / n, adjust=False).mean()
    dn = (-d.clip(upper=0)).ewm(alpha=1 / n, adjust=False).mean()
    return 100 - 100 / (1 + up / dn.replace(0, np.nan))


def build_features(data):
    """Indicators known at the close of each day (nothing from the future)."""
    px, vol = data["Close"], data["Volume"]
    f = pd.DataFrame(index=px.index)

    f["Return 1 day"] = px.pct_change()
    f["Return 5 days"] = px.pct_change(5)
    f["Return 20 days"] = px.pct_change(20)
    f["Price vs 20-day average"] = px / px.rolling(20).mean() - 1
    f["20-day vs 50-day average"] = px.rolling(20).mean() / px.rolling(50).mean() - 1
    f["RSI (14)"] = rsi(px)
    f["Volatility (20 days)"] = f["Return 1 day"].rolling(20).std()
    f["Volume vs 20-day average"] = vol / vol.rolling(20).mean() - 1

    macd = px.ewm(span=12, adjust=False).mean() - px.ewm(span=26, adjust=False).mean()
    f["MACD gap"] = (macd - macd.ewm(span=9, adjust=False).mean()) / px

    return f.replace([np.inf, -np.inf], np.nan).dropna()


def make_models(depth, trees, c_svm, balanced):
    cw = "balanced" if balanced else None
    return {
        "Logistic Regression": make_pipeline(
            StandardScaler(), LogisticRegression(max_iter=2000, class_weight=cw)
        ),
        "Decision Tree": DecisionTreeClassifier(
            max_depth=depth, min_samples_leaf=20, class_weight=cw, random_state=RANDOM_STATE
        ),
        "Random Forest": RandomForestClassifier(
            n_estimators=trees, max_depth=depth + 1, min_samples_leaf=10,
            class_weight=cw, random_state=RANDOM_STATE, n_jobs=-1
        ),
        "SVM": make_pipeline(
            StandardScaler(), SVC(kernel="rbf", C=c_svm, probability=True,
                                  class_weight=cw, random_state=RANDOM_STATE)
        ),
    }


def lean_word(p):
    if p >= 0.60:
        return "leans UP"
    if p <= 0.40:
        return "leans DOWN"
    return "no clear lean"


def render():

    st.title("Machine Learning Models")

    st.write(
        "Four classification models try to answer one question from the bank's own "
        "price history: **will the price be higher after the chosen number of days?** "
        "They are trained on the older part of the data and judged on the most recent part, "
        "which they have never seen."
    )

    c1, c2, c3 = st.columns(3)
    bank = c1.selectbox("Bank", list(BANKS.keys()))
    period = c2.selectbox("History", ["2y", "5y"], index=1)
    horizon = c3.selectbox(
        "Predict the move after", [1, 5, 10], index=1,
        format_func=lambda h: f"{h} trading day" + ("s" if h > 1 else "")
    )

    with st.expander("Model settings"):
        s1, s2, s3, s4 = st.columns(4)
        depth = s1.slider("Tree depth", 2, 10, 4)
        trees = s2.slider("Trees in the forest", 50, 400, 200, 50)
        c_svm = s3.slider("SVM strictness (C)", 0.1, 10.0, 1.0, 0.1)
        balanced = s4.checkbox("Balance up and down days", value=True)

    try:
        data = get_stock_data(BANKS[bank], period)
    except Exception as e:
        st.error(f"Could not load data: {e}")
        return

    px = data["Close"]
    features = build_features(data)

    future = px.shift(-horizon) / px - 1
    labelled_index = features.index.intersection(future.dropna().index)

    X = features.loc[labelled_index]
    y = (future.loc[labelled_index] > 0).astype(int)

    if len(X) < MIN_ROWS:
        st.warning("Not enough data for the models. Choose a longer history.")
        return

    # time-ordered split: the test set is always the most recent days
    split = int(len(X) * (1 - TEST_SHARE))
    train_end = split - horizon          # gap so no training label looks into the test period
    X_tr, y_tr = X.iloc[:train_end], y.iloc[:train_end]
    X_te, y_te = X.iloc[split:], y.iloc[split:]

    if y_tr.nunique() < 2 or y_te.nunique() < 2:
        st.warning("The data has only one kind of outcome in the train or test part. Try another setting.")
        return

    models = make_models(depth, trees, c_svm, balanced)

    results, probs, preds = {}, {}, {}

    with st.spinner("Training the four models..."):
        for name, model in models.items():
            model.fit(X_tr, y_tr)
            p = model.predict_proba(X_te)[:, 1]
            yhat = (p >= 0.5).astype(int)
            probs[name], preds[name] = p, yhat
            results[name] = {
                "Accuracy": accuracy_score(y_te, yhat),
                "Precision": precision_score(y_te, yhat, zero_division=0),
                "Recall": recall_score(y_te, yhat, zero_division=0),
                "F1": f1_score(y_te, yhat, zero_division=0),
                "ROC-AUC": roc_auc_score(y_te, p),
            }

    table = pd.DataFrame(results).T
    baseline = max(y_te.mean(), 1 - y_te.mean())

    # ------------------------------------------------ set-up in words
    st.subheader("1. What was tested")

    st.write(
        f"- **Data:** {len(X):,} trading days of {bank} with 9 indicators each "
        f"(recent returns, distance from moving averages, RSI, volatility, volume, MACD).\n"
        f"- **Training days:** {len(X_tr):,}, from {X_tr.index[0]:%d %b %Y} to {X_tr.index[-1]:%d %b %Y}.\n"
        f"- **Test days:** {len(X_te):,}, from {X_te.index[0]:%d %b %Y} to {X_te.index[-1]:%d %b %Y}. "
        f"The models never saw these.\n"
        f"- **Answer to predict:** 1 = price is higher after {horizon} day(s), 0 = not higher. "
        f"In the test period it was higher on **{y_te.mean() * 100:.0f}%** of days."
    )

    m1, m2 = st.columns(2)
    m1.metric(
        "Simple baseline accuracy",
        f"{baseline * 100:.1f}%",
        help="What you get by always guessing the more common outcome. A model must beat this to be useful."
    )
    m2.metric("Test days", f"{len(X_te):,}")

    # ------------------------------------------------ scorecard
    st.subheader("2. Scorecard on unseen days")

    st.dataframe(
        (table * 100).round(1).rename(columns={"ROC-AUC": "ROC-AUC (x100)"}).style.highlight_max(axis=0, color="#1F5F4F"),
        use_container_width=True
    )

    fig = go.Figure()
    for metric in ["Accuracy", "Recall", "F1", "ROC-AUC"]:
        fig.add_trace(go.Bar(name=metric, x=list(table.index), y=table[metric]))
    fig.add_hline(y=baseline, line_dash="dash", line_color="#8A93AA",
                  annotation_text="Baseline accuracy", annotation_position="top left")
    fig.update_layout(
        barmode="group", height=360, yaxis_range=[0, 1],
        paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)",
        legend=dict(orientation="h", y=-0.15)
    )
    st.plotly_chart(fig, use_container_width=True)

    # ------------------------------------------------ verdict in words
    best = table["ROC-AUC"].idxmax()
    best_auc = table.loc[best, "ROC-AUC"]
    best_acc = table.loc[best, "Accuracy"]

    if best_auc < 0.55:
        strength = "no model separates up days from down days much better than a coin toss"
    elif best_auc < 0.65:
        strength = f"**{best}** shows a weak pattern (ROC-AUC {best_auc:.2f})"
    else:
        strength = f"**{best}** shows a clearer pattern (ROC-AUC {best_auc:.2f})"

    beats = (
        f"its accuracy of {best_acc * 100:.1f}% beats the {baseline * 100:.1f}% baseline"
        if best_acc > baseline else
        f"its accuracy of {best_acc * 100:.1f}% does not beat the {baseline * 100:.1f}% baseline"
    )

    st.info(
        f"**In plain words:** for {bank}, {strength}, and {beats}. "
        "Predicting share-price direction is hard because prices react to news nobody can see in advance, "
        "so modest scores are normal. Treat the output as one input, not as a trading instruction."
    )

    # ------------------------------------------------ ROC
    left, right = st.columns(2)

    with left:
        fig_roc = go.Figure()
        for name in models:
            fpr, tpr, _ = roc_curve(y_te, probs[name])
            fig_roc.add_trace(go.Scatter(
                x=fpr, y=tpr, name=f"{name} ({table.loc[name, 'ROC-AUC']:.2f})",
                line=dict(color=MODEL_COLOURS[name], width=2)
            ))
        fig_roc.add_trace(go.Scatter(
            x=[0, 1], y=[0, 1], name="Coin toss", line=dict(color="#8A93AA", dash="dash")
        ))
        fig_roc.update_layout(
            title="ROC curves (closer to the top-left is better)",
            xaxis_title="False alarm rate", yaxis_title="Hit rate",
            height=360, paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)",
            legend=dict(orientation="h", y=-0.25)
        )
        st.plotly_chart(fig_roc, use_container_width=True)

    with right:
        pick = st.selectbox("Look closer at", list(models.keys()), index=list(models.keys()).index(best))
        cm = confusion_matrix(y_te, preds[pick], labels=[0, 1])
        tn, fp, fn, tp = cm.ravel()
        cm_df = pd.DataFrame(
            cm, index=["Really down / flat", "Really up"], columns=["Said down", "Said up"]
        )
        st.dataframe(cm_df, use_container_width=True)
        st.write(
            f"Of the **{tp + fn}** days the price really went up, **{pick}** caught **{tp}** "
            f"and missed **{fn}**. Of the **{tn + fp}** days it did not go up, it correctly said "
            f"down on **{tn}** and raised a false alarm on **{fp}**."
        )

    # ------------------------------------------------ what drives the models
    st.subheader("3. Which indicators mattered")

    forest = models["Random Forest"]
    importance = pd.Series(forest.feature_importances_, index=X.columns).sort_values()

    logit = models["Logistic Regression"][-1]
    coefs = pd.Series(logit.coef_[0], index=X.columns).sort_values()

    a, b = st.columns(2)

    with a:
        fig_i = go.Figure(go.Bar(x=importance.values, y=importance.index, orientation="h",
                                 marker_color=MODEL_COLOURS["Random Forest"]))
        fig_i.update_layout(title="Random Forest: share of the decision", height=360,
                            paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)")
        st.plotly_chart(fig_i, use_container_width=True)

    with b:
        fig_c = go.Figure(go.Bar(
            x=coefs.values, y=coefs.index, orientation="h",
            marker_color=["#2EE6B6" if v > 0 else "#FF6B6B" for v in coefs.values]
        ))
        fig_c.update_layout(title="Logistic Regression: green raises, red lowers the chance of up",
                            height=360, paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)")
        st.plotly_chart(fig_c, use_container_width=True)

    top = importance.index[-1]
    st.write(
        f"The Random Forest relies most on **{top}**. Importance shows what the model used, "
        "not what causes price moves. The Logistic Regression chart also shows direction: "
        "a green bar means a higher value of that indicator went with a higher chance of an up move."
    )

    with st.expander("Decision Tree rules (the first levels)"):
        st.code(export_text(models["Decision Tree"], feature_names=list(X.columns), max_depth=3))
        st.caption("Read each block as: if the condition is true, follow the first branch; otherwise the second. "
                   "'class: 1' means the model says up.")

    # ------------------------------------------------ latest prediction
    st.subheader("4. What the models say today")

    latest_row = features.iloc[[-1]]
    final_models = make_models(depth, trees, c_svm, balanced)
    today_probs = {}

    for name, model in final_models.items():
        model.fit(X, y)          # refit on every labelled day for the freshest view
        today_probs[name] = float(model.predict_proba(latest_row)[0, 1])

    cols = st.columns(4)
    for col, (name, p) in zip(cols, today_probs.items()):
        col.metric(name, f"{p * 100:.0f}% up", lean_word(p))

    ups = sum(p >= 0.60 for p in today_probs.values())
    downs = sum(p <= 0.40 for p in today_probs.values())
    avg = np.mean(list(today_probs.values()))

    if ups >= 3:
        summary = f"{ups} of 4 models lean up, so the models are broadly positive on {bank}"
    elif downs >= 3:
        summary = f"{downs} of 4 models lean down, so the models are broadly cautious on {bank}"
    else:
        summary = f"the models disagree or are close to 50:50 on {bank}, so there is no clear message"

    st.success(
        f"**In plain words:** as of {features.index[-1]:%d %b %Y}, {summary} "
        f"(average chance of a higher price after {horizon} day(s): {avg * 100:.0f}%). "
        "A 55% chance is only a slight tilt, so weigh it together with the other pages."
    )

    # ------------------------------------------------ teaching notes
    with st.expander("How each model works, in simple words"):
        st.markdown(
            "- **Logistic Regression:** gives every indicator a weight, adds them up and turns the total into a probability. "
            "Simple and easy to explain.\n"
            "- **Decision Tree:** asks a chain of yes/no questions, such as 'is RSI above 60?', until it reaches a verdict. "
            "Easy to read, but can memorise noise if grown too deep.\n"
            "- **Random Forest:** grows many different trees on random parts of the data and lets them vote. "
            "More stable than one tree.\n"
            "- **SVM (Support Vector Machine):** looks for the boundary that separates up days from down days with the widest gap. "
            "The RBF kernel lets that boundary bend. Indicators are scaled first so none dominates.\n\n"
            "**Scores:** *Accuracy* is the share of right answers. *Precision* is how often an 'up' call was right. "
            "*Recall* is how many real up days were caught. *F1* blends precision and recall. "
            "*ROC-AUC* measures how well the model ranks up days above other days: 0.5 is a coin toss, 1.0 is perfect.\n\n"
            "**Why the test is time-ordered:** shuffling would let the model learn from days after the ones it is tested on, "
            "which is impossible in real life and makes results look too good."
        )

    st.caption("Educational illustration using past prices only. Not investment advice.")
