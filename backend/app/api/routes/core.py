from collections import defaultdict
from datetime import date, datetime
from decimal import Decimal
import numpy as np
import pandas as pd
from scipy.optimize import minimize
from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field, field_validator
from sqlalchemy import create_engine, ForeignKey, String, Date, Numeric, DateTime, Text, UniqueConstraint, func
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column, sessionmaker, Session
from app.core.config import settings

engine = create_engine(settings.database_url, pool_pre_ping=True)
SessionLocal = sessionmaker(bind=engine, autoflush=False, autocommit=False)
class Base(DeclarativeBase): pass
class Instrument(Base):
    __tablename__ = "instruments"
    id: Mapped[int] = mapped_column(primary_key=True)
    symbol: Mapped[str] = mapped_column(String(24), unique=True, index=True)
    name: Mapped[str] = mapped_column(String(200))
    sector: Mapped[str | None] = mapped_column(String(120), nullable=True)
    is_active: Mapped[bool] = mapped_column(default=True)
    source: Mapped[str] = mapped_column(String(40), default="manual")
class Portfolio(Base):
    __tablename__ = "portfolios"
    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(String(120))
    base_currency: Mapped[str] = mapped_column(String(3), default="PKR")
class LedgerEntry(Base):
    __tablename__ = "ledger_entries"
    id: Mapped[int] = mapped_column(primary_key=True)
    portfolio_id: Mapped[int] = mapped_column(ForeignKey("portfolios.id"), index=True)
    instrument_id: Mapped[int | None] = mapped_column(ForeignKey("instruments.id"), nullable=True)
    event_type: Mapped[str] = mapped_column(String(24))
    trade_date: Mapped[date] = mapped_column(Date, index=True)
    quantity_delta: Mapped[Decimal] = mapped_column(Numeric(24, 6), default=0)
    cash_delta: Mapped[Decimal] = mapped_column(Numeric(24, 6))
    fees: Mapped[Decimal] = mapped_column(Numeric(24, 6), default=0)
    tax: Mapped[Decimal] = mapped_column(Numeric(24, 6), default=0)
    reference: Mapped[str | None] = mapped_column(String(120), nullable=True)
    notes: Mapped[str | None] = mapped_column(Text, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
class DailyPrice(Base):
    __tablename__ = "daily_prices"
    __table_args__ = (UniqueConstraint("instrument_id", "price_date", name="uq_price_instrument_date"),)
    id: Mapped[int] = mapped_column(primary_key=True)
    instrument_id: Mapped[int] = mapped_column(ForeignKey("instruments.id"), index=True)
    price_date: Mapped[date] = mapped_column(Date, index=True)
    close: Mapped[Decimal] = mapped_column(Numeric(24, 8))
    source: Mapped[str] = mapped_column(String(80))
    retrieved_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())

def db_session():
    db=SessionLocal()
    try: yield db
    finally: db.close()

router=APIRouter()
class InstrumentIn(BaseModel):
    symbol: str = Field(min_length=1,max_length=24)
    name: str = Field(min_length=1,max_length=200)
    sector: str | None = None
    @field_validator("symbol")
    @classmethod
    def norm(cls,v): return v.strip().upper()
class PortfolioIn(BaseModel):
    name: str = Field(min_length=1,max_length=120)
class LedgerIn(BaseModel):
    event_type: str
    trade_date: date
    cash_delta: Decimal
    instrument_symbol: str | None = None
    quantity_delta: Decimal = Decimal("0")
    fees: Decimal = Decimal("0")
    tax: Decimal = Decimal("0")
    reference: str | None = None
    notes: str | None = None
class PriceIn(BaseModel):
    instrument_symbol: str
    price_date: date
    close: Decimal = Field(gt=0)
    source: str = Field(min_length=2,max_length=80)
class OptimizeIn(BaseModel):
    symbols: list[str] = Field(min_length=2,max_length=30)
    risk_free_rate: float = Field(default=.12,ge=0,le=1)
    min_weight: float = Field(default=0,ge=0,le=1)
    max_weight: float = Field(default=1,gt=0,le=1)
class BacktestIn(BaseModel):
    symbols: list[str] = Field(min_length=2,max_length=30)
    start_date: date
    end_date: date
    @field_validator("end_date")
    @classmethod
    def dates(cls,v,info):
        if info.data.get("start_date") and v<=info.data["start_date"]: raise ValueError("end_date must follow start_date")
        return v

@router.get("/instruments")
def instruments(q:str|None=None,db:Session=Depends(db_session)):
    query=db.query(Instrument).filter(Instrument.is_active.is_(True))
    if q: query=query.filter((Instrument.symbol.ilike(f"%{q}%"))|(Instrument.name.ilike(f"%{q}%")))
    return [{"id":x.id,"symbol":x.symbol,"name":x.name,"sector":x.sector,"source":x.source} for x in query.order_by(Instrument.symbol).limit(500)]
@router.post("/instruments",status_code=201)
def add_instrument(p:InstrumentIn,db:Session=Depends(db_session)):
    if db.query(Instrument).filter_by(symbol=p.symbol).first(): raise HTTPException(409,"Symbol already exists")
    x=Instrument(symbol=p.symbol,name=p.name.strip(),sector=p.sector,source="manual"); db.add(x); db.commit(); db.refresh(x)
    return {"id":x.id,"symbol":x.symbol,"name":x.name}
@router.get("/portfolios")
def portfolios(db:Session=Depends(db_session)):
    return [{"id":p.id,"name":p.name,"currency":p.base_currency} for p in db.query(Portfolio).order_by(Portfolio.id.desc())]
@router.post("/portfolios",status_code=201)
def add_portfolio(p:PortfolioIn,db:Session=Depends(db_session)):
    x=Portfolio(name=p.name.strip()); db.add(x); db.commit(); db.refresh(x); return {"id":x.id,"name":x.name,"currency":"PKR"}
@router.post("/portfolios/{pid}/ledger",status_code=201)
def append_ledger(pid:int,p:LedgerIn,db:Session=Depends(db_session)):
    if not db.get(Portfolio,pid): raise HTTPException(404,"Portfolio not found")
    event=p.event_type.lower()
    if event not in {"deposit","withdrawal","buy","sell","fee","tax","dividend","split","adjustment"}: raise HTTPException(422,"Unsupported event type")
    inst=db.query(Instrument).filter_by(symbol=p.instrument_symbol.upper().strip()).first() if p.instrument_symbol else None
    if p.instrument_symbol and not inst: raise HTTPException(404,"Instrument missing from instrument master")
    if p.fees < 0 or p.tax < 0:
        raise HTTPException(422,"Fees and tax must be non-negative")
    if event in {"buy","sell"} and (not inst or p.quantity_delta==0):
        raise HTTPException(422,"Trade requires symbol and non-zero quantity")
    if p.quantity_delta != 0 and not inst:
        raise HTTPException(422,"A non-zero quantity change requires an instrument symbol")
    if event=="buy" and (p.quantity_delta<=0 or p.cash_delta>=0):
        raise HTTPException(422,"Buy requires positive quantity and negative cash_delta")
    if event=="sell" and (p.quantity_delta>=0 or p.cash_delta<=0):
        raise HTTPException(422,"Sell requires negative quantity and positive cash_delta")
    if event=="deposit" and p.cash_delta<=0:
        raise HTTPException(422,"Deposit cash_delta must be positive")
    if event=="withdrawal" and p.cash_delta>=0:
        raise HTTPException(422,"Withdrawal cash_delta must be negative")
    if event in {"fee","tax"} and p.cash_delta>=0:
        raise HTTPException(422,"Fee/tax cash_delta must be negative")
    if event=="dividend" and p.cash_delta<=0:
        raise HTTPException(422,"Dividend cash_delta must be positive")
    if event=="split" and p.cash_delta!=0:
        raise HTTPException(422,"Split event must not change cash")
    # Prevent accidental short positions and overdrafts in this long-only, cash-funded MVP.
    prior=db.query(LedgerEntry).filter_by(portfolio_id=pid).all()
    cash_before=sum((Decimal(x.cash_delta) for x in prior),Decimal(0))
    if cash_before + p.cash_delta < 0:
        raise HTTPException(422,"Insufficient cash; record a deposit before this event")
    if inst and p.quantity_delta:
        qty_before=sum((Decimal(x.quantity_delta) for x in prior if x.instrument_id==inst.id),Decimal(0))
        if qty_before + p.quantity_delta < 0:
            raise HTTPException(422,"Sale/adjustment would create a negative holding")
    row=LedgerEntry(portfolio_id=pid,instrument_id=inst.id if inst else None,event_type=event,trade_date=p.trade_date,
        quantity_delta=p.quantity_delta,cash_delta=p.cash_delta,fees=p.fees,tax=p.tax,reference=p.reference,notes=p.notes)
    db.add(row); db.commit(); db.refresh(row); return {"id":row.id,"message":"Appended; ledger entries are immutable through this API"}
@router.get("/portfolios/{pid}/snapshot")
def snapshot(pid:int,db:Session=Depends(db_session)):
    if not db.get(Portfolio,pid): raise HTTPException(404,"Portfolio not found")
    rows=db.query(LedgerEntry).filter_by(portfolio_id=pid).order_by(LedgerEntry.trade_date,LedgerEntry.id).all()
    cash=sum((Decimal(x.cash_delta) for x in rows),Decimal(0)); qty=defaultdict(Decimal)
    for x in rows:
        if x.instrument_id: qty[x.instrument_id]+=Decimal(x.quantity_delta)
    holdings=[]; total_market=Decimal(0); complete=True
    for iid,q in qty.items():
        ins=db.get(Instrument,iid); px=db.query(DailyPrice).filter_by(instrument_id=iid).order_by(DailyPrice.price_date.desc()).first()
        val=q*Decimal(px.close) if px else None
        if val is None: complete=False
        else: total_market+=val
        holdings.append({"symbol":ins.symbol,"quantity":str(q),"latest_close":str(px.close) if px else None,
                         "price_date":px.price_date.isoformat() if px else None,"market_value":str(val) if val is not None else None})
    return {"portfolio_id":pid,"currency":"PKR","cash_balance":str(cash),"holdings":holdings,
            "market_value":str(total_market) if complete else None,"total_value":str(cash+total_market) if complete else None,
            "valuation_complete":complete,"ledger_entries":len(rows)}
@router.get("/portfolios/{pid}/ledger")
def ledger(pid:int,db:Session=Depends(db_session)):
    if not db.get(Portfolio,pid): raise HTTPException(404,"Portfolio not found")
    return [{"id":x.id,"date":x.trade_date.isoformat(),"type":x.event_type,"instrument_id":x.instrument_id,
        "quantity_delta":str(x.quantity_delta),"cash_delta":str(x.cash_delta),"fees":str(x.fees),"tax":str(x.tax),
        "reference":x.reference,"notes":x.notes} for x in db.query(LedgerEntry).filter_by(portfolio_id=pid).order_by(LedgerEntry.trade_date,LedgerEntry.id)]
@router.post("/prices",status_code=201)
def record_price(p:PriceIn,db:Session=Depends(db_session)):
    ins=db.query(Instrument).filter_by(symbol=p.instrument_symbol.upper().strip()).first()
    if not ins: raise HTTPException(404,"Instrument not found")
    row=db.query(DailyPrice).filter_by(instrument_id=ins.id,price_date=p.price_date).first()
    if row: row.close=p.close; row.source=p.source
    else: db.add(DailyPrice(instrument_id=ins.id,price_date=p.price_date,close=p.close,source=p.source))
    db.commit(); return {"saved":True,"symbol":ins.symbol,"date":p.price_date.isoformat(),"source":p.source}

def price_matrix(db,symbols,start=None,end=None):
    symbols=[s.upper().strip() for s in symbols]
    known={x.symbol for x in db.query(Instrument).filter(Instrument.symbol.in_(symbols))}
    if set(symbols)-known: raise HTTPException(404,"Unknown symbols: "+", ".join(sorted(set(symbols)-known)))
    q=db.query(DailyPrice,Instrument.symbol).join(Instrument).filter(Instrument.symbol.in_(symbols))
    if start:q=q.filter(DailyPrice.price_date>=start)
    if end:q=q.filter(DailyPrice.price_date<=end)
    rows=[{"date":p.price_date,"symbol":s,"close":float(p.close)} for p,s in q]
    if not rows: raise HTTPException(422,"No price observations stored; import verified data first")
    frame=pd.DataFrame(rows).pivot(index="date",columns="symbol",values="close").sort_index()
    missing=set(symbols)-set(frame.columns)
    if missing: raise HTTPException(422,"Missing history: "+", ".join(sorted(missing)))
    frame=frame[symbols].dropna()
    if len(frame)<2: raise HTTPException(422,"Insufficient aligned price history")
    return frame
def metrics(r, risk_free_rate=0.12):
    r=r.dropna().astype(float)
    if len(r)<2: raise ValueError("At least two return observations required")
    vol=float(r.std(ddof=1)*np.sqrt(252)); rf=(1+risk_free_rate)**(1/252)-1
    wealth=(1+r).cumprod(); dd=wealth/wealth.cummax()-1; var=float(np.quantile(r,.05))
    return {"observations":len(r),"annualized_return":float((1+r).prod()**(252/len(r))-1),
        "annualized_volatility":vol,"sharpe_ratio":float((r.mean()-rf)/r.std(ddof=1)*np.sqrt(252)) if r.std(ddof=1)>0 else None,
        "max_drawdown":float(dd.min()),"historical_var_95":var,"historical_cvar_95":float(r[r<=var].mean())}
@router.post("/optimizer/markowitz")
def optimize(p:OptimizeIn,db:Session=Depends(db_session)):
    frame=price_matrix(db,p.symbols)
    returns=frame.pct_change().dropna()
    if len(returns)<30: raise HTTPException(422,"At least 30 aligned daily return observations required")
    n=len(p.symbols)
    if n*p.min_weight>1 or n*p.max_weight<1: raise HTTPException(422,"Infeasible weight bounds")
    mu=returns.mean().to_numpy()*252; cov=returns.cov().to_numpy()*252
    def variance(w): return float(w@cov@w)
    cons=[{"type":"eq","fun":lambda w:np.sum(w)-1}]; bounds=[(p.min_weight,p.max_weight)]*n; x0=np.repeat(1/n,n)
    a=minimize(variance,x0,method="SLSQP",bounds=bounds,constraints=cons)
    b=minimize(lambda w:-((w@mu-p.risk_free_rate)/np.sqrt(max(variance(w),1e-16))),x0,method="SLSQP",bounds=bounds,constraints=cons)
    if not a.success or not b.success: raise HTTPException(422,"Optimizer did not converge; review bounds and input data")
    def result(w): return {"weights":dict(zip(frame.columns,w.tolist())),"expected_return":float(w@mu),"volatility":float(np.sqrt(variance(w)))}
    return {"method":"Long-only Markowitz; arithmetic daily returns, sample covariance, 252 trading-day annualization",
        "observations":len(returns),"minimum_variance":result(a.x),
        "maximum_sharpe":{**result(b.x),"sharpe_ratio":float((b.x@mu-p.risk_free_rate)/np.sqrt(variance(b.x)))}}
@router.get("/risk/{symbol}")
def risk(symbol:str,lookback_days:int=756,db:Session=Depends(db_session)):
    if lookback_days<30 or lookback_days>5000: raise HTTPException(422,"lookback_days must be 30..5000")
    frame=price_matrix(db,[symbol]); r=frame[symbol.upper()].pct_change().dropna().tail(lookback_days)
    try:return {"symbol":symbol.upper(),**metrics(r)}
    except ValueError as e: raise HTTPException(422,str(e))
@router.post("/backtest/buy-and-hold")
def backtest(p:BacktestIn,db:Session=Depends(db_session)):
    frame=price_matrix(db,p.symbols,p.start_date,p.end_date); r=frame.pct_change().dropna()
    weights=np.repeat(1/len(p.symbols),len(p.symbols)); pr=r@weights; curve=(1+pr).cumprod()
    return {"strategy":"equal-weight buy-and-hold","limitations":"No rebalancing, fees, taxes, slippage, corporate actions or PSX rule simulation. No look-ahead from data after requested end date.",
        "start":frame.index.min().isoformat(),"end":frame.index.max().isoformat(),"weights":dict(zip(frame.columns,weights.tolist())),
        "metrics":metrics(pr),"equity_curve":[{"date":d.isoformat(),"growth_of_1":float(v)} for d,v in curve.items()]}
