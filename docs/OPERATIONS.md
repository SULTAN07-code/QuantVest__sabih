# QuantVest PSX Edition — Operations

## Local startup

1. Install Docker Desktop and start it.
2. Copy `.env.example` to `.env`.
3. Replace the local placeholder database password. Keep `.env` private; it is ignored by Git.
4. Run `docker compose up --build` from the repository root.
5. Open the web app at http://localhost:3000 and interactive API docs at http://localhost:8000/docs.
6. Stop with `docker compose down`. To also erase the local PostgreSQL volume, use `docker compose down -v` (this permanently deletes local database data).

The API container runs the explicit schema bootstrap before starting FastAPI. This is a development convenience, not a production migration strategy.

## Data entry

Create an instrument in `POST /api/v1/instruments`, then create a portfolio with `POST /api/v1/portfolios`.

Append ledger events at `POST /api/v1/portfolios/{id}/ledger`. Supported event types: `deposit`, `withdrawal`, `buy`, `sell`, `fee`, `tax`, `dividend`, `split`, `adjustment`.

- `cash_delta` is the signed total cash movement. For a buy it is negative; for a sale, dividend or deposit it is positive.
- `quantity_delta` is positive for buys and negative for sells.
- `fees` and `tax` are non-negative informational fields. Include their actual cash impact in `cash_delta`; do not subtract them a second time.
- Entries are append-only through the API. Correct mistakes with a separately documented adjustment; do not edit history.
- The ledger currently uses a single cash balance and quantity position per instrument. It is not yet a double-entry accounting or tax-lot engine.

Record verified closing observations through `POST /api/v1/prices`. Each observation must include the symbol, date, positive close and source label. The system does not fetch or fabricate prices.

## Analytics

- `GET /api/v1/portfolios/{id}/snapshot`: cash and latest-mark holdings. Total valuation is null when any held instrument lacks a stored close.
- `GET /api/v1/portfolios/{id}/ledger`: event history.
- `POST /api/v1/optimizer/markowitz`: long-only minimum-variance and maximum-Sharpe portfolios. Requires at least 30 aligned daily return observations.
- `GET /api/v1/risk/{symbol}`: annualized historical return/volatility, Sharpe, drawdown, historical VaR and CVaR.
- `POST /api/v1/backtest/buy-and-hold`: equal-weight buy-and-hold illustration, not a full PSX execution simulator.

Annualization assumes 252 trading sessions. Optimizer uses arithmetic daily returns and sample covariance. Outputs are mathematical estimates, not forecasts or investment advice.

## Current exclusions / production gate

No licensed PSX market-data feed, automatic corporate-action adjustment, total-return series, dividends reinvestment, broker connection, order placement, authentication, authorization, user isolation, rate limiting, audit export, tax-lot accounting, double-entry ledger, TWR/XIRR, rebalancing backtest, fees/slippage/tax simulation, effective-dated PSX market rules, or production migrations have been implemented or independently validated.

Keep this development build on localhost or a trusted private network. Do not expose it publicly: endpoints are currently unauthenticated and shared across users. Before production, implement authentication/authorization and tenant isolation, Alembic migrations, backups, monitoring, secrets management, security review, data licensing review, and independent financial QA.
