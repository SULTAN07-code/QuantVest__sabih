# QuantVest PSX Edition

**Python + Streamlit** portfolio research app focused on Pakistan Stock Exchange equities and PKR portfolios.

## Run locally

1. Install Python 3.11 or newer.
2. In the repository root, install dependencies:
   ```bash
   python -m pip install -r requirements.txt
   ```
3. Start the app:
   ```bash
   python -m streamlit run app.py
   ```
4. Streamlit opens QuantVest in your browser.

No Docker, Node.js, Next.js, or separate FastAPI server is required.

## Deploy on Streamlit Community Cloud

1. Push this repository to GitHub.
2. In Streamlit Community Cloud, choose **Create app**.
3. Select this repository, branch `main`, and file path `app.py`.
4. Deploy. The app installs packages from root `requirements.txt`.

## Included features

- PSX instrument master (manual ticker registration)
- PKR portfolios and append-only ledger for deposits, withdrawals, buys, sells, fees, taxes, dividends, splits and adjustments
- Cash and long-only holdings checks
- Manually sourced daily closing prices with source labels
- Portfolio valuation with explicit incomplete-price handling
- Long-only Markowitz minimum-variance and maximum-Sharpe optimizer
- Annualized return/volatility, Sharpe ratio, max drawdown, historical VaR and CVaR
- Equal-weight historical backtest illustration

## Data and limitations

QuantVest does **not** bundle live PSX prices or connect to a broker. Enter only verified prices you are authorized to use. Missing price history is rejected rather than fabricated. Optimizer requires at least 30 aligned daily return observations and uses arithmetic daily returns, sample covariance and 252-session annualization. The equal-weight backtest is illustrative and does not simulate rebalancing, fees, taxes, slippage, corporate actions or PSX trading rules.

The app defaults to a local SQLite file (`quantvest.db`). Streamlit Community Cloud's app filesystem is not a reliable permanent database. For persistent cloud data, provision a managed PostgreSQL database and add a `DATABASE_URL` secret in the app's Streamlit secrets/environment configuration. Do not commit credentials or secrets.

This is a research/educational application, not investment advice. It has no authentication, multi-user isolation, or trade execution. Do not expose sensitive personal financial records in a public deployment.
