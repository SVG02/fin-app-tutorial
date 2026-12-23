import re
import urllib.request
import xml.etree.ElementTree as ET
from datetime import datetime, timezone
from email.utils import parsedate_to_datetime
from urllib.parse import quote

import numpy as np
import pandas as pd
import streamlit as st
import yfinance as yf

from utils.data import get_multiple_stock_data, BANKS

# ============================================================
# ########## MAKE CHANGES HERE: NEWS AND OUTLOOK SETTINGS ##########
# ============================================================

HEADLINES_PER_BANK = 8
MIN_HEADLINES_FOR_TONE = 3          # fewer headlines than this: news is left out of the outlook

POSITIVE_WORDS = [
    "surge", "jump", "gain", "rally", "rise", "rises", "profit", "growth", "upgrade", "beat",
    "record", "strong", "outperform", "boost", "approval", "dividend", "high", "improve",
    "recovery", "wins", "soar", "bullish", "expansion", "raises",
]
NEGATIVE_WORDS = [
    "fall", "falls", "drop", "decline", "slump", "loss", "fraud", "penalty", "fine", "downgrade",
    "miss", "weak", "probe", "default", "npa", "crash", "cut", "concern", "delay", "slide",
    "plunge", "bearish", "risk", "warning", "lawsuit", "resign", "outage",
]

# ============================================================
# ########## END CUSTOMIZATION ZONE ##########
# ============================================================


# =========================================================== news

def _clean(text):
    return re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", text or "")).strip()


def _from_yahoo(ticker):
    """Handles both the old and the new layout of yfinance news."""
    out = []
    try:
        raw = yf.Ticker(ticker).news or []
    except Exception:
        return out

    for n in raw:
        c = n.get("content") if isinstance(n.get("content"), dict) else None

        if c:
            title = c.get("title")
            link = (c.get("canonicalUrl") or c.get("clickThroughUrl") or {}).get("url")
            source = (c.get("provider") or {}).get("displayName", "Yahoo Finance")
            when = pd.to_datetime(c.get("pubDate"), utc=True, errors="coerce")
        else:
            title = n.get("title")
            link = n.get("link")
            source = n.get("publisher", "Yahoo Finance")
            ts = n.get("providerPublishTime")
            when = pd.to_datetime(ts, unit="s", utc=True, errors="coerce") if ts else pd.NaT

        if title:
            out.append({"title": _clean(title), "link": link, "source": source, "when": when})

    return out


def _from_google(bank):
    out = []
    query = quote(f'"{bank}" India bank when:14d')
    url = f"https://news.google.com/rss/search?q={query}&hl=en-IN&gl=IN&ceid=IN:en"

    try:
        req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
        with urllib.request.urlopen(req, timeout=8) as resp:
            root = ET.fromstring(resp.read())
    except Exception:
        return out

    for item in root.iter("item"):
        title = _clean(item.findtext("title"))
        source = _clean(item.findtext("source")) or "Google News"

        # Google appends " - Source" to the headline
        if " - " in title:
            title = title.rsplit(" - ", 1)[0]

        try:
            when = pd.Timestamp(parsedate_to_datetime(item.findtext("pubDate"))).tz_convert("UTC")
        except Exception:
            when = pd.NaT

        if title:
            out.append({"title": title, "link": item.findtext("link"), "source": source, "when": when})

    return out


@st.cache_data(ttl=900)
def fetch_news(bank, ticker):
    items = _from_yahoo(ticker) + _from_google(bank)

    seen, unique = set(), []
    for it in items:
        key = re.sub(r"[^a-z0-9]", "", it["title"].lower())[:60]
        if key and key not in seen:
            seen.add(key)
            unique.append(it)

    unique.sort(key=lambda it: it["when"] if pd.notna(it["when"]) else pd.Timestamp("1970-01-01", tz="UTC"), reverse=True)
    return unique[:HEADLINES_PER_BANK]


def tone(title):
    words = set(re.findall(r"[a-z]+", title.lower()))
    pos = len(words & set(POSITIVE_WORDS))
    neg = len(words & set(NEGATIVE_WORDS))
    if pos > neg:
        return "positive"
    if neg > pos:
        return "negative"
    return "neutral"


def ago(when):
    if pd.isna(when):
        return ""
    delta = datetime.now(timezone.utc) - when.to_pydatetime()
    hours = delta.total_seconds() / 3600
    if hours < 1:
        return "just now"
    if hours < 24:
        return f"{int(hours)} h ago"
    if hours < 24 * 7:
        return f"{int(hours // 24)} d ago"
    return f"{when:%d %b %Y}"


# =========================================================== outlook

def rsi_last(px, n=14):
    d = px.diff()
    up = d.clip(lower=0).ewm(alpha=1 / n, adjust=False).mean()
    dn = (-d.clip(upper=0)).ewm(alpha=1 / n, adjust=False).mean()
    return float((100 - 100 / (1 + up / dn.replace(0, np.nan))).iloc[-1])


def analyse(px, peer_vol, headlines):
    """Turn prices and headlines into scored, plain-language findings."""
    last = float(px.iloc[-1])
    sma20, sma50 = float(px.rolling(20).mean().iloc[-1]), float(px.rolling(50).mean().iloc[-1])
    ret_3m = last / float(px.iloc[-63]) - 1 if len(px) > 63 else np.nan
    ret_1m = last / float(px.iloc[-22]) - 1 if len(px) > 22 else np.nan
    rsi = rsi_last(px)
    vol = float(px.pct_change().std() * np.sqrt(252))
    high = float(px.max())
    below_high = last / high - 1

    findings, score = [], 0

    # trend
    if last > sma50 and sma20 > sma50:
        score += 1
        findings.append(("positive", f"**Trend is up.** The price (₹{last:,.1f}) is above its 50-day average "
                                      f"(₹{sma50:,.1f}) and the 20-day average is above the 50-day average."))
    elif last < sma50 and sma20 < sma50:
        score -= 1
        findings.append(("negative", f"**Trend is down.** The price (₹{last:,.1f}) is below its 50-day average "
                                      f"(₹{sma50:,.1f}) and the 20-day average is also below it."))
    else:
        findings.append(("neutral", f"**Trend is mixed.** The price (₹{last:,.1f}) and its 20-day and 50-day "
                                     f"averages (₹{sma20:,.1f} and ₹{sma50:,.1f}) do not point the same way."))

    # momentum
    if not np.isnan(ret_3m):
        if ret_3m > 0.05:
            score += 1
            findings.append(("positive", f"**Momentum is good.** The stock gained {ret_3m * 100:.1f}% over the last 3 months."))
        elif ret_3m < -0.05:
            score -= 1
            findings.append(("negative", f"**Momentum is weak.** The stock lost {abs(ret_3m) * 100:.1f}% over the last 3 months."))
        else:
            findings.append(("neutral", f"**Momentum is flat.** The stock moved {ret_3m * 100:+.1f}% over the last 3 months."))

    # RSI
    if rsi > 70:
        score -= 1
        findings.append(("negative", f"**Looks stretched.** RSI is {rsi:.0f} (above 70), which often means the price "
                                      "has risen too fast and may cool off."))
    elif rsi < 30:
        score += 1
        findings.append(("positive", f"**Looks oversold.** RSI is {rsi:.0f} (below 30), which often means the price "
                                      "has fallen sharply and may bounce."))
    else:
        findings.append(("neutral", f"**RSI is normal.** At {rsi:.0f} it sits between 30 and 70, so the price is "
                                     "neither stretched nor oversold."))

    # risk
    if vol > 1.25 * peer_vol:
        score -= 1
        findings.append(("negative", f"**Risk is high.** Yearly volatility is {vol * 100:.0f}%, well above the "
                                      f"average of the four banks ({peer_vol * 100:.0f}%)."))
    elif vol < 0.8 * peer_vol:
        score += 1
        findings.append(("positive", f"**Risk is low.** Yearly volatility is {vol * 100:.0f}%, below the "
                                      f"average of the four banks ({peer_vol * 100:.0f}%)."))
    else:
        findings.append(("neutral", f"**Risk is average.** Yearly volatility is {vol * 100:.0f}%, close to the "
                                     f"four-bank average of {peer_vol * 100:.0f}%."))

    # distance from the 1-year high
    if below_high > -0.05:
        score += 1
        findings.append(("positive", f"**Near its yearly high.** The price is only {abs(below_high) * 100:.1f}% below its 1-year high."))
    elif below_high < -0.20:
        score -= 1
        findings.append(("negative", f"**Far from its yearly high.** The price is {abs(below_high) * 100:.1f}% below its 1-year high."))
    else:
        findings.append(("neutral", f"**Moderately below its yearly high.** The price is {abs(below_high) * 100:.1f}% below its 1-year high."))

    # news
    tones = [tone(h["title"]) for h in headlines]
    n_pos, n_neg = tones.count("positive"), tones.count("negative")

    if len(tones) >= MIN_HEADLINES_FOR_TONE:
        net = (n_pos - n_neg) / len(tones)
        if net >= 0.3:
            score += 1
            findings.append(("positive", f"**News tone is positive.** {n_pos} of the {len(tones)} latest headlines sound positive "
                                          f"and {n_neg} sound negative."))
        elif net <= -0.3:
            score -= 1
            findings.append(("negative", f"**News tone is negative.** {n_neg} of the {len(tones)} latest headlines sound negative "
                                          f"and {n_pos} sound positive."))
        else:
            findings.append(("neutral", f"**News tone is balanced.** Of the {len(tones)} latest headlines, "
                                         f"{n_pos} sound positive and {n_neg} negative."))
    else:
        findings.append(("neutral", "**News could not be scored.** Too few recent headlines were found, so news is left out of the outlook."))

    return {
        "score": score, "findings": findings, "last": last, "ret_1m": ret_1m, "ret_3m": ret_3m,
        "rsi": rsi, "vol": vol, "tones": tones,
    }


def outlook(score):
    if score >= 2:
        return (
            "Leaning positive", "success",
            "Most signals are favourable right now. That describes the recent past, not a promise, "
            "so keep position sizes sensible and watch for the trend breaking."
        )
    if score <= -2:
        return (
            "Leaning cautious", "warning",
            "Most signals are weak right now. A careful approach, such as waiting for the trend and "
            "momentum to improve before adding, fits these signals better."
        )
    return (
        "Neutral", "info",
        "Signals are mixed, so there is no clear lean either way. Waiting for a clearer trend is reasonable."
    )


def show_outlook(kind, text):
    {"success": st.success, "warning": st.warning, "info": st.info}[kind](text)


# =========================================================== page

def render():

    st.title("News and Recommendation")

    st.write(
        "Latest headlines for each bank, followed by a plain-words outlook built from the price trend, "
        "momentum, risk and the tone of the news. Every point is explained in a sentence, so you can see "
        "exactly why a bank gets its outlook."
    )

    try:
        prices = get_multiple_stock_data(list(BANKS.values()), "1y")
    except Exception as e:
        st.error(f"Could not load prices: {e}")
        return

    ticker_to_name = {v: k for k, v in BANKS.items()}
    prices = prices.rename(columns=ticker_to_name)

    banks = [b for b in BANKS if b in prices.columns and prices[b].dropna().shape[0] > 70]

    if not banks:
        st.warning("Not enough price data to build an outlook.")
        return

    peer_vol = float(np.mean([prices[b].dropna().pct_change().std() * np.sqrt(252) for b in banks]))

    news, analysis = {}, {}

    with st.spinner("Fetching the latest headlines..."):
        for b in banks:
            news[b] = fetch_news(b, BANKS[b])
            analysis[b] = analyse(prices[b].dropna(), peer_vol, news[b])

    # ------------------------------------------------ summary
    st.subheader("Outlook at a glance")

    rows = []
    for b in banks:
        a = analysis[b]
        label, _, _ = outlook(a["score"])
        rows.append({
            "Bank": b,
            "Outlook": label,
            "Signal score (-6 to +6)": a["score"],
            "Price (₹)": round(a["last"], 2),
            "1 month (%)": round(a["ret_1m"] * 100, 1) if not np.isnan(a["ret_1m"]) else np.nan,
            "3 months (%)": round(a["ret_3m"] * 100, 1) if not np.isnan(a["ret_3m"]) else np.nan,
            "Yearly volatility (%)": round(a["vol"] * 100, 1),
        })

    table = pd.DataFrame(rows).sort_values("Signal score (-6 to +6)", ascending=False).set_index("Bank")
    st.dataframe(table, use_container_width=True)

    strongest, weakest = table.index[0], table.index[-1]

    if table.loc[strongest, "Signal score (-6 to +6)"] == table.loc[weakest, "Signal score (-6 to +6)"]:
        st.write("**In plain words:** all four banks show similar signal strength right now.")
    else:
        st.write(
            f"**In plain words:** **{strongest}** has the strongest signals of the four banks right now "
            f"(score {table.loc[strongest, 'Signal score (-6 to +6)']:+d}), and **{weakest}** has the weakest "
            f"(score {table.loc[weakest, 'Signal score (-6 to +6)']:+d})."
        )

    st.caption(
        "Score = six checks, each worth +1, 0 or -1: trend, 3-month momentum, RSI, risk compared with the other banks, "
        "distance from the 1-year high, and news tone. +2 or more is 'leaning positive', -2 or less is 'leaning cautious'."
    )

    # ------------------------------------------------ per bank
    st.subheader("Bank by bank")

    tabs = st.tabs(banks)

    for tab, b in zip(tabs, banks):
        with tab:
            a = analysis[b]
            label, kind, meaning = outlook(a["score"])

            show_outlook(kind, f"**{b}: {label}** (score {a['score']:+d})  \n{meaning}")

            st.markdown("**Why this outlook**")
            icons = {"positive": "🟢", "negative": "🔴", "neutral": "⚪"}
            for sentiment, sentence in a["findings"]:
                st.markdown(f"{icons[sentiment]} {sentence}")

            st.markdown("**Latest news**")

            if not news[b]:
                st.caption("No headlines could be loaded right now (the news source may be busy). Try again in a few minutes.")
            else:
                for h, t in zip(news[b], a["tones"] if len(a["tones"]) == len(news[b]) else [tone(x["title"]) for x in news[b]]):
                    icon = icons[t]
                    meta = " · ".join(x for x in [h["source"], ago(h["when"])] if x)
                    title = f"[{h['title']}]({h['link']})" if h.get("link") else h["title"]
                    st.markdown(f"{icon} {title}  \n<small>{meta}</small>", unsafe_allow_html=True)

                st.caption("🟢 sounds positive · 🔴 sounds negative · ⚪ neutral. "
                           "The tone comes from counting positive and negative words in the headline, so it is only a rough guide.")

    st.warning(
        "This page is an educational summary of past prices and headlines. It is not investment advice, "
        "and a favourable outlook does not mean the price will rise."
    )
