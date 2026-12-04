from __future__ import annotations

import os
from datetime import date
from decimal import Decimal
from typing import Optional

import numpy as np
import pandas as pd
import streamlit as st
from scipy.optimize import minimize
from sqlalchemy import (
    Boolean, Date, DateTime, ForeignKey, Integer, Numeric, String, Text,
    UniqueConstraint, create_engine, func, select
)
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column, sessionmaker

st.set_page_config(page_title="QuantVest | PSX Edition", page_icon="📈", layout="wide")

try:
    STREAMLIT_DATABASE_URL = st.secrets.get("DATABASE_URL", "")
except Exception:
    STREAMLIT_DATABASE_URL = ""
DATABASE_URL = os.getenv("DATABASE_URL") or STREAMLIT_DATABASE_URL or "sqlite:///quantvest.db"
connect_args = {"check_same_thread": False} if DATABASE_URL.startswith("sqlite") else {}
engine = create_engine(DATABASE_URL, pool_pre_ping=True, connect_args=connect_args)
SessionLocal = sessionmaker(bind=engine, expire_on_commit=False)

class Base(DeclarativeBase):
    pass

class Instrument(Base):
    __tablename__ = "instruments"
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    symbol: Mapped[str] = mapped_column(String(24), unique=True, index=True)
    name: Mapped[str] = mapped_column(String(200))
    sector: Mapped[Optional[str]] = mapped_column(String(120), nullable=True)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True)

class Portfolio(Base):
    __tablename__ = "portfolios"
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    name: Mapped[str] = mapped_column(String(120))
    base_currency: Mapped[str] = mapped_column(String(3), default="PKR")

class LedgerEntry(Base):
    __tablename__ = "ledger_entries"
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    portfolio_id: Mapped[int] = mapped_column(ForeignKey("portfolios.id"), index=True)
    instrument_id: Mapped[Optional[int]] = mapped_column(ForeignKey("instruments.id"), nullable=True)
    event_type: Mapped[str] = mapped_column(String(24))
    trade_date: Mapped[date] = mapped_column(Date, index=True)
    quantity_delta: Mapped[Decimal] = mapped_column(Numeric(24, 6), default=0)
    cash_delta: Mapped[Decimal] = mapped_column(Numeric(24, 6))
    fees: Mapped[Decimal] = mapped_column(Numeric(24, 6), default=0)
    tax: Mapped[Decimal] = mapped_column(Numeric(24, 6), default=0)
    reference: Mapped[Optional[str]] = mapped_column(String(120), nullable=True)
    notes: Mapped[Optional[str]] = mapped_column(Text, nullable=True)

class DailyPrice(Base):
    __tablename__ = "daily_prices"
    __table_args__ = (UniqueConstraint("instrument_id", "price_date", name="uq_price_instrument_date"),)
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    instrument_id: Mapped[int] = mapped_column(ForeignKey("instruments.id"), index=True)
    price_date: Mapped[date] = mapped_column(Date, index=True)
    close: Mapped[Decimal] = mapped_column(Numeric(24, 8))
    source: Mapped[str] = mapped_column(String(80))
    retrieved_at: Mapped[object] = mapped_column(DateTime(timezone=True), server_default=func.now())

Base.metadata.create_all(engine)

def money(value):
    return f"PKR {float(value):,.2f}"

def instruments(db):
    return db.scalars(select(Instrument).where(Instrument.is_active.is_(True)).order_by(Instrument.symbol)).all()

def portfolios(db):
    return db.scalars(select(Portfolio).order_by(Portfolio.id.desc())).all()

def snapshot(db, portfolio_id):
    rows = db.scalars(select(LedgerEntry).where(LedgerEntry.portfolio_id == portfolio_id).order_by(LedgerEntry.trade_date, LedgerEntry.id)).all()
    cash = sum((Decimal(x.cash_delta) for x in rows), Decimal("0"))
    quantities = {}
    for row in rows:
        if row.instrument_id:
            quantities[row.instrument_id] = quantities.get(row.instrument_id, Decimal("0")) + Decimal(row.quantity_delta)
    holdings, market_value, complete = [], Decimal("0"), True
    for iid, qty in quantities.items():
        ins = db.get(Instrument, iid)
        px = db.scalar(select(DailyPrice).where(DailyPrice.instrument_id == iid).order_by(DailyPrice.price_date.desc()).limit(1))
        value = qty * Decimal(px.close) if px else None
        if value is None:
            complete = False
        else:
            market_value += value
        holdings.append({"Symbol": ins.symbol, "Shares": float(qty), "Latest close (PKR)": float(px.close) if px else None,
                         "Price date": px.price_date.isoformat() if px else "Missing", "Market value (PKR)": float(value) if value is not None else None})
    return cash, holdings, market_value if complete else None, cash + market_value if complete else None, complete, len(rows)

def price_matrix(db, symbols, start=None, end=None):
    data = []
    for symbol in symbols:
        ins = db.scalar(select(Instrument).where(Instrument.symbol == symbol.upper().strip()))
        if not ins:
            raise ValueError(f"Unknown PSX symbol: {symbol}")
        q = select(DailyPrice).where(DailyPrice.instrument_id == ins.id)
        if start: q = q.where(DailyPrice.price_date >= start)
        if end: q = q.where(DailyPrice.price_date <= end)
        for p in db.scalars(q):
            data.append({"Date": p.price_date, "Symbol": ins.symbol, "Close": float(p.close)})
    if not data:
        raise ValueError("No saved price history found. Add verified closing prices first.")
    frame = pd.DataFrame(data).pivot(index="Date", columns="Symbol", values="Close").sort_index()
    missing = set(symbols) - set(frame.columns)
    if missing: raise ValueError("Missing price history: " + ", ".join(sorted(missing)))
    frame = frame[list(symbols)].dropna()
    if len(frame) < 2: raise ValueError("At least two aligned price observations are required.")
    return frame

def return_metrics(returns, risk_free_rate=0.12):
    r = returns.dropna().astype(float)
    if len(r) < 2: raise ValueError("At least two return observations are required.")
    daily_rf = (1 + risk_free_rate) ** (1 / 252) - 1
    wealth = (1 + r).cumprod()
    drawdown = wealth / wealth.cummax() - 1
    var = float(np.quantile(r, 0.05))
    return {
        "Observations": len(r),
        "Annualized return": float((1 + r).prod() ** (252 / len(r)) - 1),
        "Annualized volatility": float(r.std(ddof=1) * np.sqrt(252)),
        "Sharpe ratio": float((r.mean() - daily_rf) / r.std(ddof=1) * np.sqrt(252)) if r.std(ddof=1) else None,
        "Maximum drawdown": float(drawdown.min()),
        "Historical VaR 95% (daily)": var,
        "Historical CVaR 95% (daily)": float(r[r <= var].mean()),
    }

def optimize_portfolio(frame, risk_free_rate, min_weight, max_weight):
    returns = frame.pct_change().dropna()
    if len(returns) < 30:
        raise ValueError("Optimizer requires at least 30 aligned daily return observations.")
    n = len(frame.columns)
    if n * min_weight > 1 or n * max_weight < 1:
        raise ValueError("Weight limits are infeasible for this number of stocks.")
    mu = returns.mean().to_numpy() * 252
    cov = returns.cov().to_numpy() * 252
    variance = lambda w: float(w @ cov @ w)
    constraints = [{"type": "eq", "fun": lambda w: np.sum(w) - 1}]
    bounds = [(min_weight, max_weight)] * n
    initial = np.repeat(1 / n, n)
    min_var = minimize(variance, initial, method="SLSQP", bounds=bounds, constraints=constraints)
    max_sharpe = minimize(lambda w: -((w @ mu - risk_free_rate) / np.sqrt(max(variance(w), 1e-16))),
                          initial, method="SLSQP", bounds=bounds, constraints=constraints)
    if not min_var.success or not max_sharpe.success:
        raise ValueError("Optimization did not converge. Check the data and weight constraints.")
    def result(w):
        return pd.DataFrame({"PSX symbol": frame.columns, "Weight": w, "Expected annual return": [float(w @ mu)] * n})
    return returns, result(min_var.x), result(max_sharpe.x), float((max_sharpe.x @ mu - risk_free_rate) / np.sqrt(variance(max_sharpe.x)))

def main():
    st.markdown("<h1 style='margin-bottom:0'>📈 QuantVest</h1>", unsafe_allow_html=True)
    st.caption("PSX Edition · Portfolio research, risk analytics & mean-variance optimization · Currency: PKR")
    st.info("Market prices are user-supplied. No live PSX feed, investment execution, or broker connection is enabled.")
    with SessionLocal() as db:
        tab_dash, tab_instruments, tab_portfolio, tab_ledger, tab_prices, tab_optimizer, tab_risk = st.tabs(
            ["Dashboard", "PSX Instruments", "Portfolios", "Ledger", "Price History", "Optimizer", "Risk & Backtest"])

        with tab_instruments:
            st.subheader("PSX instrument master")
            with st.form("add_instrument", clear_on_submit=True):
                c1, c2, c3 = st.columns(3)
                symbol = c1.text_input("Ticker symbol", placeholder="e.g. ENGRO")
                name = c2.text_input("Company name")
                sector = c3.text_input("Sector (optional)")
                submitted = st.form_submit_button("Add instrument")
            if submitted:
                sym = symbol.strip().upper()
                if not sym or not name.strip(): st.error("Symbol and company name are required.")
                elif db.scalar(select(Instrument).where(Instrument.symbol == sym)): st.error("This symbol already exists.")
                else:
                    db.add(Instrument(symbol=sym, name=name.strip(), sector=sector.strip() or None)); db.commit()
                    st.success(f"{sym} added.")
            data = [{"Symbol": x.symbol, "Company": x.name, "Sector": x.sector or "—"} for x in instruments(db)]
            st.dataframe(pd.DataFrame(data), use_container_width=True, hide_index=True) if data else st.caption("No instruments yet. Add your first PSX ticker above.")

        with tab_portfolio:
            st.subheader("Your portfolios")
            with st.form("create_portfolio", clear_on_submit=True):
                pname = st.text_input("Portfolio name", placeholder="My PSX Portfolio")
                create = st.form_submit_button("Create portfolio")
            if create:
                if pname.strip():
                    db.add(Portfolio(name=pname.strip())); db.commit(); st.success("Portfolio created.")
                else: st.error("Enter a portfolio name.")
            ps = portfolios(db)
            if ps:
                for p in ps:
                    st.write(f"**{p.name}** · Portfolio #{p.id} · {p.base_currency}")
            else: st.caption("Create a portfolio to begin recording deposits and trades.")

        ps = portfolios(db)
        selected = st.selectbox("Active portfolio", ps, format_func=lambda p: f"{p.name} (#{p.id})", key="active_portfolio") if ps else None

        with tab_dash:
            st.subheader("Portfolio overview")
            if not selected:
                st.warning("Create a portfolio in the Portfolios tab to get started.")
            else:
                cash, holdings, mv, total, complete, count = snapshot(db, selected.id)
                a,b,c,d = st.columns(4)
                a.metric("Cash balance", money(cash))
                b.metric("Market value", money(mv) if mv is not None else "Incomplete")
                c.metric("Total portfolio value", money(total) if total is not None else "Incomplete")
                d.metric("Ledger entries", count)
                if not complete: st.warning("Valuation is incomplete because one or more holdings have no saved price.")
                st.markdown("**Current holdings**")
                st.dataframe(pd.DataFrame(holdings), use_container_width=True, hide_index=True) if holdings else st.caption("No holdings recorded yet.")
                st.caption("Valuation uses the latest saved close for each holding; it is not a live quote.")

        with tab_ledger:
            st.subheader("Append an auditable ledger entry")
            if not selected:
                st.warning("Create a portfolio first.")
            else:
                insts = instruments(db)
                with st.form("ledger_entry", clear_on_submit=True):
                    c1,c2,c3 = st.columns(3)
                    event = c1.selectbox("Event", ["deposit","withdrawal","buy","sell","fee","tax","dividend","split","adjustment"])
                    trade_date = c2.date_input("Trade date", value=date.today())
                    ticker = c3.selectbox("PSX symbol (if applicable)", ["—"] + [x.symbol for x in insts])
                    c4,c5,c6 = st.columns(3)
                    qty = c4.number_input("Quantity change", value=0.0, format="%.6f")
                    cash_delta = c5.number_input("Cash change (PKR)", value=0.0, format="%.2f")
                    fees = c6.number_input("Fees (PKR)", min_value=0.0, value=0.0)
                    tax = st.number_input("Tax (PKR)", min_value=0.0, value=0.0)
                    reference = st.text_input("Reference (optional)")
                    notes = st.text_input("Notes (optional)")
                    save = st.form_submit_button("Append ledger entry")
                if save:
                    symbol = None if ticker == "—" else ticker
                    ins = db.scalar(select(Instrument).where(Instrument.symbol == symbol)) if symbol else None
                    error = None
                    if event in ("buy","sell") and (not ins or qty == 0): error = "A buy/sell needs a symbol and non-zero quantity."
                    elif qty and not ins: error = "A quantity change requires a symbol."
                    elif event == "buy" and (qty <= 0 or cash_delta >= 0): error = "Buy requires positive shares and negative cash change."
                    elif event == "sell" and (qty >= 0 or cash_delta <= 0): error = "Sell requires negative shares and positive cash change."
                    elif event == "deposit" and cash_delta <= 0: error = "Deposit must increase cash."
                    elif event == "withdrawal" and cash_delta >= 0: error = "Withdrawal must reduce cash."
                    elif event in ("fee","tax") and cash_delta >= 0: error = "Fee/tax must reduce cash."
                    elif event == "dividend" and cash_delta <= 0: error = "Dividend must increase cash."
                    elif event == "split" and cash_delta != 0: error = "Split must not change cash."
                    prior = db.scalars(select(LedgerEntry).where(LedgerEntry.portfolio_id == selected.id)).all()
                    cash_before = sum((Decimal(x.cash_delta) for x in prior), Decimal("0"))
                    if not error and cash_before + Decimal(str(cash_delta)) < 0: error = "Insufficient cash. Record a deposit first."
                    if not error and ins and qty:
                        shares_before = sum((Decimal(x.quantity_delta) for x in prior if x.instrument_id == ins.id), Decimal("0"))
                        if shares_before + Decimal(str(qty)) < 0: error = "This entry would create a negative holding."
                    if error: st.error(error)
                    else:
                        db.add(LedgerEntry(portfolio_id=selected.id, instrument_id=ins.id if ins else None,
                            event_type=event, trade_date=trade_date, quantity_delta=Decimal(str(qty)),
                            cash_delta=Decimal(str(cash_delta)), fees=Decimal(str(fees)), tax=Decimal(str(tax)),
                            reference=reference.strip() or None, notes=notes.strip() or None))
                        db.commit(); st.success("Entry appended. Existing ledger entries are not edited or deleted.")
                rows = db.scalars(select(LedgerEntry).where(LedgerEntry.portfolio_id == selected.id).order_by(LedgerEntry.trade_date.desc(), LedgerEntry.id.desc())).all()
                ledger_data = []
                for x in rows:
                    ins = db.get(Instrument, x.instrument_id) if x.instrument_id else None
                    ledger_data.append({"Date": x.trade_date, "Event": x.event_type, "Symbol": ins.symbol if ins else "—",
                        "Quantity Δ": float(x.quantity_delta), "Cash Δ (PKR)": float(x.cash_delta), "Fees": float(x.fees), "Tax": float(x.tax),
                        "Reference": x.reference or "", "Notes": x.notes or ""})
                st.dataframe(pd.DataFrame(ledger_data), use_container_width=True, hide_index=True) if ledger_data else st.caption("Ledger is empty.")

        with tab_prices:
            st.subheader("Verified daily closing prices")
            insts = instruments(db)
            if not insts: st.warning("Add PSX instruments first.")
            else:
                with st.form("save_price", clear_on_submit=True):
                    c1,c2,c3 = st.columns(3)
                    ticker = c1.selectbox("Instrument", [x.symbol for x in insts])
                    px_date = c2.date_input("Price date", value=date.today())
                    close = c3.number_input("Closing price (PKR)", min_value=0.0001, value=100.0, format="%.4f")
                    source = st.text_input("Source / reference", placeholder="Official PSX report, broker statement, etc.")
                    save_px = st.form_submit_button("Save price")
                if save_px:
                    if len(source.strip()) < 2: st.error("Enter the source for auditability.")
                    else:
                        ins = db.scalar(select(Instrument).where(Instrument.symbol == ticker))
                        old = db.scalar(select(DailyPrice).where(DailyPrice.instrument_id == ins.id, DailyPrice.price_date == px_date))
                        if old: old.close = Decimal(str(close)); old.source = source.strip()
                        else: db.add(DailyPrice(instrument_id=ins.id, price_date=px_date, close=Decimal(str(close)), source=source.strip()))
                        db.commit(); st.success(f"Saved {ticker} close at PKR {close:,.4f}.")
                all_px = db.scalars(select(DailyPrice).order_by(DailyPrice.price_date.desc()).limit(500)).all()
                st.dataframe(pd.DataFrame([{"Date":x.price_date,"Symbol":db.get(Instrument,x.instrument_id).symbol,
                    "Close (PKR)":float(x.close),"Source":x.source} for x in all_px]), use_container_width=True, hide_index=True) if all_px else st.caption("No prices saved yet.")

        with tab_optimizer:
            st.subheader("Markowitz mean-variance optimizer")
            st.caption("Long-only allocation · sample covariance · 252-session annualization · uses only stored aligned prices.")
            insts = instruments(db)
            symbols = st.multiselect("Select at least two PSX symbols", [x.symbol for x in insts], key="opt_symbols")
            c1,c2,c3 = st.columns(3)
            rf = c1.number_input("Annual risk-free rate", min_value=0.0, max_value=1.0, value=0.12, step=0.01)
            min_w = c2.number_input("Minimum weight", min_value=0.0, max_value=1.0, value=0.0, step=0.01)
            max_w = c3.number_input("Maximum weight", min_value=0.01, max_value=1.0, value=1.0, step=0.05)
            if st.button("Run Markowitz optimizer", type="primary", key="run_optimizer"):
                try:
                    frame = price_matrix(db, symbols)
                    returns, low, high, sharpe = optimize_portfolio(frame, rf, min_w, max_w)
                    st.write("**Minimum variance allocation**"); st.dataframe(low, use_container_width=True, hide_index=True)
                    st.write("**Maximum Sharpe allocation**"); st.dataframe(high, use_container_width=True, hide_index=True)
                    st.metric("Maximum Sharpe ratio", f"{sharpe:.3f}")
                    st.caption(f"Based on {len(returns)} aligned daily return observations. Results are model estimates, not recommendations.")
                except Exception as exc: st.error(str(exc))

        with tab_risk:
            st.subheader("Single-stock risk and equal-weight backtest")
            insts = instruments(db)
            symbols = [x.symbol for x in insts]
            if not symbols: st.caption("Add instruments and verified price history to begin.")
            else:
                ticker = st.selectbox("Risk analysis symbol", symbols)
                if st.button("Calculate risk metrics"):
                    try:
                        frame = price_matrix(db, [ticker])
                        stats = return_metrics(frame[ticker].pct_change())
                        c1,c2,c3 = st.columns(3)
                        c1.metric("Annualized return", f"{stats['Annualized return']:.2%}")
                        c2.metric("Annualized volatility", f"{stats['Annualized volatility']:.2%}")
                        c3.metric("Sharpe ratio", f"{stats['Sharpe ratio']:.3f}" if stats["Sharpe ratio"] is not None else "N/A")
                        st.json({k:(round(v,5) if isinstance(v,float) else v) for k,v in stats.items()})
                    except Exception as exc: st.error(str(exc))
                st.divider()
                st.markdown("**Equal-weight historical illustration**")
                back_symbols = st.multiselect("Backtest symbols", symbols, key="back_symbols")
                start = st.date_input("Start date", value=date(2024,1,1), key="bt_start")
                end = st.date_input("End date", value=date.today(), key="bt_end")
                if st.button("Run equal-weight backtest"):
                    try:
                        if len(back_symbols) < 2: raise ValueError("Select at least two symbols.")
                        if end <= start: raise ValueError("End date must be after start date.")
                        frame = price_matrix(db, back_symbols, start, end)
                        daily = frame.pct_change().dropna().mean(axis=1)
                        stats = return_metrics(daily)
                        st.json({k:(round(v,5) if isinstance(v,float) else v) for k,v in stats.items()})
                        curve = (1 + daily).cumprod().rename("Growth of PKR 1")
                        st.line_chart(curve)
                        st.caption("Illustrative equal-weight daily-return series; excludes rebalancing, fees, taxes, slippage, corporate actions and PSX rule simulation.")
                    except Exception as exc: st.error(str(exc))

    st.divider()
    st.caption("QuantVest PSX Edition · Research and education tool · Not investment advice · No trade execution")

if __name__ == "__main__":
    main()
