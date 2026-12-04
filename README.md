# QuantVest PSX Edition

A separate PSX-focused portfolio research application built with **Next.js + TypeScript**, **FastAPI/Python**, and **PostgreSQL**.

## Start locally

1. Install Docker Desktop and start it.
2. Copy `.env.example` to `.env`.
3. Change the placeholder database password in `.env` and make the `DATABASE_URL` password match.
4. From the repository root, run `docker compose up --build`.
5. Open:
   - Web app: http://localhost:3000
   - API documentation: http://localhost:8000/docs
   - Health endpoint: http://localhost:8000/api/v1/health

Stop with `docker compose down`. Use `docker compose down -v` only if you intentionally want to erase the local database volume.

## Implemented API

All routes are under `/api/v1`:

| Method | Route | Purpose |
|---|---|---|
| GET / POST | `/instruments` | List and manually register PSX instruments |
| GET / POST | `/portfolios` | List and create PKR portfolios |
| GET | `/portfolios/{id}/snapshot` | Cash, holdings and valuation completeness |
| GET / POST | `/portfolios/{id}/ledger` | Append/list portfolio ledger events |
| POST | `/prices` | Store a sourced closing-price observation |
| POST | `/optimizer/markowitz` | Long-only min-variance and max-Sharpe allocations |
| GET | `/risk/{symbol}` | Historical risk/return metrics |
| POST | `/backtest/buy-and-hold` | Equal-weight buy-and-hold historical illustration |

See [docs/OPERATIONS.md](docs/OPERATIONS.md) for request semantics, calculations and limitations.

## Data integrity

No PSX market-data provider is configured and no price history is bundled. Import only observations you are authorized to use and retain their source labels. Missing history is rejected; missing latest holding prices make portfolio valuation incomplete rather than inventing a value.

The ledger is append-only through the API and uses decimal database fields. It is not yet a full double-entry, tax-lot or audited performance accounting engine. Analytics assume 252 trading sessions; optimizer uses arithmetic daily returns and sample covariance. Backtesting currently excludes rebalancing, fees, taxes, slippage, corporate actions and PSX trading-rule simulation.

## Important security status

This remains a **local development build**. It has no authentication/authorization or user isolation; do not expose it to the public internet. Development schema bootstrap uses SQLAlchemy `create_all`; production requires reviewed Alembic migrations, security hardening, backups, monitoring, data licensing validation and independent financial QA. No broker integration or trade execution is present.
