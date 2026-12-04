# QuantVest PSX Edition

Separate PSX-focused portfolio analytics application: Next.js + TypeScript, FastAPI/Python and PostgreSQL.

## Local start
1. Install Docker Desktop.
2. Copy `.env.example` to `.env`.
3. Change the local database password and make the DATABASE_URL password match.
4. Run `docker compose up --build`.
5. Open http://localhost:3000 and API docs at http://localhost:8000/docs.

## API implemented
All routes are under `/api/v1`: `GET/POST /instruments`, `GET/POST /portfolios`, `GET /portfolios/{id}/snapshot`, `GET/POST /portfolios/{id}/ledger`, `POST /prices`, `POST /optimizer/markowitz`, `GET /risk/{symbol}`, and `POST /backtest/buy-and-hold`.

The API stores instrument master records, portfolio metadata, append-only ledger events and dated price observations with source labels. It computes portfolio cash/holdings snapshots, long-only Markowitz minimum-variance and maximum-Sharpe allocations, historical VaR/CVaR, volatility, Sharpe, drawdown and an equal-weight buy-and-hold backtest.

## Data integrity and limitations
No PSX market-data vendor is configured and no price history is bundled. Import only observations from a source you are authorized to use; preserve its source label. Missing data is rejected or marks valuation incomplete; prices are never invented. Backtest currently does not implement rebalancing despite future extension needs, and excludes fees, taxes, slippage, corporate actions and PSX trading-rule simulation. Ledger is append-only through the API but not yet a full double-entry or tax-lot accounting engine. No authentication/authorization, Alembic migrations, audited TWR/XIRR, whole-share allocation, broker integration, production hardening or independent financial validation exists. Keep this development service local/private; do not expose unauthenticated endpoints to the internet. Development startup uses SQLAlchemy create_all; production requires reviewed migrations.
