# QuantVest PSX Edition — Operations

## Local startup

1. Install Python 3.11 or newer.
2. Install packages with `python -m pip install -r requirements.txt`.
3. Run `python -m streamlit run app.py`.
4. Open the local Streamlit URL shown in the terminal.

No Docker, Node.js, Next.js, or FastAPI service is required.

## Streamlit Community Cloud

Deploy the repository's `main` branch with `app.py` as the app entry point. Dependencies are read from root `requirements.txt`.

The default database is local SQLite. For persistent hosted data, configure a managed PostgreSQL database and add `DATABASE_URL` to Streamlit app secrets. Never commit credentials.

## Data entry and accounting controls

Register PSX tickers, create a PKR portfolio, record deposits before purchases, then append ledger entries. Supported event types are deposits, withdrawals, buys, sells, fees, taxes, dividends, splits and adjustments. Buy/sell direction, cash overdrafts and negative holdings are checked.

Add manually verified closing prices with their source labels. Portfolio value is explicitly marked incomplete if any holding has no saved price.

## Analytics and limitations

The Markowitz optimizer uses long-only weights, arithmetic daily returns, sample covariance and 252-session annualization. It requires at least 30 aligned daily return observations. Risk metrics include annualized return and volatility, Sharpe ratio, maximum drawdown, historical VaR and CVaR. The equal-weight backtest is illustrative and excludes rebalancing, fees, taxes, slippage, corporate actions and PSX rule simulation.

No live PSX feed or broker execution is enabled. The app has no authentication or user isolation; do not publish sensitive financial data in a public app.
