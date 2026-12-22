
# BankPulse

An interactive Streamlit dashboard for analysing four Indian private-sector banks: **Federal Bank, IDFC First Bank, Yes Bank and HDFC Bank**. It was built by Group 8 for the Financial Analytics course (faculty: Dr. Neha Chhabra Roy) and is a fork of [SVG02/fin-app-tutorial](https://github.com/SVG02/fin-app-tutorial).

**Live app:** https://fin-app-tutorial-rdv9twfe4appppnqdmvhaeko-80012500117.streamlit.app/

Price data comes from Yahoo Finance (`yfinance`) using the NSE tickers `FEDERALBNK.NS`, `IDFCFIRSTB.NS`, `YESBANK.NS` and `HDFCBANK.NS`.

## What the app does

The sidebar stays open and lists every page. The home page shows a scrolling price banner, a card for each bank (price, daily change, 30-day sparkline, 52-week range) and a market-mood summary.

| Page | What it shows |
| --- | --- |
| Home | Live banner, bank cards, market pulse, page guide |
| Portfolio Analysis | Weights with sliders, return, volatility, Sharpe ratio, max drawdown |
| GARCH Modelling | Volatility forecast for a chosen bank |
| Algorithmic Trading | Rule-based strategy backtest for a chosen bank |
| Moving Averages | Short and long moving-average crossover analysis |
| Financial Analytics | Risk summary table and drawdown chart |
| Data Wrangling | Check, clean and prepare the price data |
| Distributed Lag Models | How bank returns react to Nifty 50, Nifty Bank, USD/INR, Brent crude and India VIX (distributed lag and Koyck) |
| Portfolio Optimiser | Minimum-risk, maximum-Sharpe and mean-reversion portfolios, efficient frontier, rebalancing test |
| Markov & Goal Programming | State-transition chains and pre-emptive vs non-pre-emptive goal-programming portfolios |
| Strategy Lab | RSI, MACD, volume and SMA rules with a consensus signal |
| Decision Tree & Random Forest | Next-day direction prediction with Logistic Regression, Decision Tree and Random Forest |
| Bank Reliability | Scores how trustworthy each bank's trading signals are |

Pages beyond the first six are optional. If a module file is missing, `app.py` skips that page instead of crashing.

## Project structure

```
app.py                      Main entry point, navigation and home page
requirements.txt            Python packages
.streamlit/config.toml      Dark theme (violet accent)
modules/                    One file per page, each with a render() function
  portfolio.py, garch.py, algorithmic_trading.py, moving_averages.py, analytics.py
  data_wrangling.py, distributed_lag.py, portfolio_optimizer.py
  markov_goal.py, algo_lab.py, tree_models.py, reliability.py
utils/
  data.py                   BANKS dictionary and cached Yahoo Finance downloads
  ui_extras.py              Banner, bank cards, market pulse and custom styling
```

## Run it locally

1. Install Python 3.10 or newer.
2. Clone the repository and open the folder:

   ```bash
   git clone https://github.com/<your-username>/fin-app-tutorial.git
   cd fin-app-tutorial
   ```

3. (Optional) create a virtual environment:

   ```bash
   python -m venv venv
   source venv/bin/activate        # Windows: venv\Scripts\activate
   ```

4. Install the packages and start the app:

   ```bash
   pip install -r requirements.txt
   streamlit run app.py
   ```

The app opens at http://localhost:8501. An internet connection is needed because prices are downloaded from Yahoo Finance.

## Deploy on Streamlit Community Cloud

1. Push the code to your GitHub repository.
2. Go to https://share.streamlit.io and choose **New app**.
3. Select the repository and branch, set the main file to `app.py`, and deploy.

Any later `git push` redeploys the app automatically.

## Notes and limitations

- Results use historical prices and are for coursework only. They are not investment advice.
- Max-Sharpe and similar portfolios are in-sample, so they favour whichever bank performed best in the chosen window.
- The slides use a 7% risk-free rate and SMA 12/26. Set the same values in the app when comparing with the presentation.
- Yahoo Finance may rate-limit or return empty data at times. Wait a minute and refresh.

## Team

Group 8: Srishti Sarda (E048), Preet Parihar (E030), Tushar Vaswani (E057), Apeksha Chaudhary (G011), Aditya Hirani (G007), Swarangi Gulalkari (G056).

## Credits and licence

Based on [SVG02/fin-app-tutorial](https://github.com/SVG02/fin-app-tutorial). See the `LICENSE` file for licence terms.
