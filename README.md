# QuantVest PSX Edition

A new, separate PSX-focused financial analytics application built with **Next.js + TypeScript**, **FastAPI**, and **PostgreSQL**.

> Development scaffold only. Market data is not connected, calculations are not production-approved, and no investment or trading functionality is certified.

## Stack
- Frontend: Next.js App Router, TypeScript
- Backend: FastAPI, Pydantic settings, SQLAlchemy 2
- Database: PostgreSQL
- Local orchestration: Docker Compose

## Quick start (Docker)
1. Install Docker Desktop.
2. Copy `.env.example` to `.env`.
3. Run `docker compose up --build`.
4. Frontend: http://localhost:3000
5. API docs: http://localhost:8000/docs
6. Health endpoint: http://localhost:8000/api/v1/health

## Local development without Docker

### Backend
```powershell
cd backend
py -3.11 -m venv .venv
.venv\Scripts\Activate.ps1
pip install -e ".[dev]"
uvicorn app.main:app --reload --port 8000
```

Set `DATABASE_URL` to a PostgreSQL connection string before using database-backed features.

### Frontend
```powershell
cd frontend
npm install
npm run dev
```
Set `NEXT_PUBLIC_API_BASE_URL=http://localhost:8000` in `frontend/.env.local`.

## Current implementation
- Responsive dark dashboard shell
- FastAPI health endpoint
- PostgreSQL connection configuration and SQLAlchemy base
- Docker Compose development environment
- Basic backend health test

## Not implemented yet
PSX provider adapters, verified market data permissions, instrument master, ledger postings, portfolio valuation, optimization, risk analytics, backtesting, authentication, authorization, reports, offline mode and AI explanations.

## Engineering rules
- Never fabricate market observations or silently replace missing data.
- Mock/demo data must be visibly labelled.
- Every financial calculation must receive deterministic fixtures and tests before being exposed as validated.
- yfinance remains disabled until usage rights, instrument coverage and data behaviour are approved.
