"use client";
import { useEffect, useState, FormEvent } from "react";
import { Activity, BriefcaseBusiness, Database, ShieldAlert, Wallet, RefreshCw, Plus } from "lucide-react";

const API = process.env.NEXT_PUBLIC_API_BASE_URL || "http://localhost:8000";
type Portfolio = {id:number;name:string;currency:string};
type Instrument = {id:number;symbol:string;name:string;sector?:string|null;source:string};

export default function Home() {
  const [status,setStatus]=useState("Checking API…");
  const [portfolios,setPortfolios]=useState<Portfolio[]>([]);
  const [instruments,setInstruments]=useState<Instrument[]>([]);
  const [name,setName]=useState("");
  const [symbol,setSymbol]=useState("");
  const [instrumentName,setInstrumentName]=useState("");
  const [error,setError]=useState("");
  const [busy,setBusy]=useState(false);
  const [selectedPortfolio,setSelectedPortfolio]=useState("");
  const [ledgerType,setLedgerType]=useState("deposit");
  const [ledgerDate,setLedgerDate]=useState("");
  const [ledgerCash,setLedgerCash]=useState("");
  const [ledgerSymbol,setLedgerSymbol]=useState("");
  const [ledgerQty,setLedgerQty]=useState("0");
  const [priceDate,setPriceDate]=useState("");
  const [priceClose,setPriceClose]=useState("");
  const [priceSymbol,setPriceSymbol]=useState("");
  const [priceSource,setPriceSource]=useState("");
  const [analysisSymbols,setAnalysisSymbols]=useState("");
  const [analysisResult,setAnalysisResult]=useState("");
  const [snapshot,setSnapshot]=useState<any>(null);
  async function refresh(){
    try{
      const [h,p,i]=await Promise.all([fetch(API+"/api/v1/health"),fetch(API+"/api/v1/portfolios"),fetch(API+"/api/v1/instruments")]);
      if(!h.ok||!p.ok||!i.ok) throw new Error("API returned an error response");
      setStatus("API connected · prices not connected");
      setPortfolios(await p.json()); setInstruments(await i.json()); setError("");
    }catch(e){setStatus("API unavailable");setError(e instanceof Error?e.message:"Could not reach API");}
  }
  useEffect(()=>{void refresh();},[]);
  async function submitPortfolio(e:FormEvent){
    e.preventDefault(); if(!name.trim())return; setBusy(true);setError("");
    try{const r=await fetch(API+"/api/v1/portfolios",{method:"POST",headers:{"Content-Type":"application/json"},body:JSON.stringify({name})});if(!r.ok)throw new Error(await r.text());setName("");await refresh();}
    catch(e){setError(e instanceof Error?e.message:"Portfolio could not be created");}finally{setBusy(false);}
  }
  async function submitLedger(e:FormEvent){
    e.preventDefault(); if(!selectedPortfolio||!ledgerDate||!ledgerCash)return;
    setBusy(true);setError("");
    try{
      const r=await fetch(API+`/api/v1/portfolios/${selectedPortfolio}/ledger`,{method:"POST",headers:{"Content-Type":"application/json"},body:JSON.stringify({event_type:ledgerType,trade_date:ledgerDate,cash_delta:ledgerCash,instrument_symbol:ledgerSymbol||null,quantity_delta:ledgerQty,fees:"0",tax:"0"})});
      if(!r.ok)throw new Error((await r.json()).detail||"Ledger entry rejected");
      setLedgerCash("");setLedgerQty("0");setLedgerSymbol("");await loadSnapshot();
    }catch(e){setError(e instanceof Error?e.message:"Ledger entry failed");}finally{setBusy(false);}
  }
  async function loadSnapshot(){
    if(!selectedPortfolio)return;
    try{const r=await fetch(API+`/api/v1/portfolios/${selectedPortfolio}/snapshot`);if(!r.ok)throw new Error("Snapshot unavailable");setSnapshot(await r.json());}
    catch(e){setError(e instanceof Error?e.message:"Snapshot unavailable");}
  }
  async function submitPrice(e:FormEvent){
    e.preventDefault();setBusy(true);setError("");
    try{
      const r=await fetch(API+"/api/v1/prices",{method:"POST",headers:{"Content-Type":"application/json"},body:JSON.stringify({instrument_symbol:priceSymbol,price_date:priceDate,close:priceClose,source:priceSource})});
      if(!r.ok)throw new Error((await r.json()).detail||"Price could not be saved");
      setPriceClose("");await refresh();if(selectedPortfolio)await loadSnapshot();
    }catch(e){setError(e instanceof Error?e.message:"Price import failed");}finally{setBusy(false);}
  }
  async function runAnalytics(kind:"optimizer"|"risk"){
    setBusy(true);setError("");setAnalysisResult("");
    try{
      const symbols=analysisSymbols.split(",").map(x=>x.trim().toUpperCase()).filter(Boolean);
      if(kind==="optimizer"){
        const r=await fetch(API+"/api/v1/optimizer/markowitz",{method:"POST",headers:{"Content-Type":"application/json"},body:JSON.stringify({symbols})});
        const data=await r.json();if(!r.ok)throw new Error(data.detail||"Optimizer failed");setAnalysisResult(JSON.stringify(data,null,2));
      }else{
        if(symbols.length!==1)throw new Error("Risk analysis requires exactly one ticker symbol");
        const r=await fetch(API+`/api/v1/risk/${encodeURIComponent(symbols[0])}`);const data=await r.json();if(!r.ok)throw new Error(data.detail||"Risk analysis failed");setAnalysisResult(JSON.stringify(data,null,2));
      }
    }catch(e){setError(e instanceof Error?e.message:"Analytics failed");}finally{setBusy(false);}
  }
  async function submitInstrument(e:FormEvent){
    e.preventDefault();if(!symbol.trim()||!instrumentName.trim())return;setBusy(true);setError("");
    try{const r=await fetch(API+"/api/v1/instruments",{method:"POST",headers:{"Content-Type":"application/json"},body:JSON.stringify({symbol,name:instrumentName})});if(!r.ok)throw new Error(await r.text());setSymbol("");setInstrumentName("");await refresh();}
    catch(e){setError(e instanceof Error?e.message:"Instrument could not be added");}finally{setBusy(false);}
  }
  return <main className="shell">
    <aside className="sidebar"><div className="brand"><div className="brand-mark">Q</div><div><strong>QuantVest</strong><span>PSX EDITION</span></div></div><div className="workspace-label">WORKSPACE</div><nav>{["Overview","Market Data","Instruments","Portfolios","Optimizer","Risk Lab","Backtesting","Data & Settings"].map((x,i)=><a key={x} className={i===0?"nav-item active":"nav-item"} href="#workspace"><span className="nav-dot"/>{x}</a>)}</nav><div className="sidebar-bottom"><div className="mode-indicator"><span/> DEVELOPMENT MODE</div><small>Build 0.2.0 · API core</small></div></aside>
    <section className="content"><header className="topbar"><div className="crumb">Workspace <span>/</span> <b>Overview</b></div><div className="top-actions"><div className="market-status"><i/> {status.toUpperCase()}</div><button className="icon-button" onClick={()=>void refresh()} aria-label="Refresh"><RefreshCw size={16}/></button><div className="avatar">QV</div></div></header>
    <div className="page-heading"><div><div className="eyebrow">PORTFOLIO INTELLIGENCE</div><h1>Overview</h1><p>Your PSX investment research workspace.</p></div><span className="tag">DEVELOPMENT BUILD</span></div>
    <div className="notice"><ShieldAlert size={18}/><div><b>Market data is not connected</b><span>No live prices are supplied. Add instruments and use a verified, licensed price source before running portfolio analytics.</span></div><em>NO LIVE DATA</em></div>
    {error&&<div className="error-banner" role="alert">{error}</div>}
    <div className="stats-grid"><article className="stat-card"><div className="stat-top"><span>Portfolios</span><BriefcaseBusiness size={18}/></div><strong>{portfolios.length}</strong><small>Created in this workspace</small></article><article className="stat-card"><div className="stat-top"><span>Instrument master</span><Database size={18}/></div><strong>{instruments.length}</strong><small>Manually registered symbols</small></article><article className="stat-card"><div className="stat-top"><span>Available cash</span><Wallet size={18}/></div><strong>—</strong><small>Record ledger deposits first</small></article><article className="stat-card"><div className="stat-top"><span>Market connection</span><Activity size={18}/></div><strong>Off</strong><small>No provider configured</small></article></div>
    <div className="lower-grid" id="workspace">
      <article className="panel"><div className="panel-heading"><div><h2>Create a portfolio</h2><p>Start a PKR portfolio ledger.</p></div><span className="tag">PKR</span></div><form className="inline-form" onSubmit={submitPortfolio}><input value={name} onChange={e=>setName(e.target.value)} placeholder="e.g. Long-term PSX portfolio" maxLength={120}/><button className="primary-button" disabled={busy||!name.trim()}><Plus size={14}/> Create</button></form><div className="data-list">{portfolios.length?portfolios.map(p=><div className="data-row" key={p.id}><b>{p.name}</b><span>#{p.id} · {p.currency}</span></div>):<div className="table-empty">No portfolios created yet.</div>}</div></article>
      <article className="panel"><div className="panel-heading"><div><h2>Add PSX instrument</h2><p>Manual master entry; no price is inferred.</p></div><span className="tag">MANUAL</span></div><form className="stack-form" onSubmit={submitInstrument}><input value={symbol} onChange={e=>setSymbol(e.target.value.toUpperCase())} placeholder="Ticker symbol e.g. OGDC" maxLength={24}/><input value={instrumentName} onChange={e=>setInstrumentName(e.target.value)} placeholder="Company / instrument name" maxLength={200}/><button className="primary-button" disabled={busy||!symbol.trim()||!instrumentName.trim()}><Plus size={14}/> Add instrument</button></form><div className="data-list">{instruments.slice(0,6).map(x=><div className="data-row" key={x.id}><b>{x.symbol}</b><span>{x.name}</span></div>)}{!instruments.length&&<div className="table-empty">Instrument master is empty.</div>}</div></article>
    </div>
    <div className="tools-grid">
      <article className="panel">
        <div className="panel-heading"><div><h2>Portfolio ledger</h2><p>Record deposits, withdrawals and trades. Cash signs are validated by the API.</p></div><span className="tag">APPEND ONLY</span></div>
        <select className="tool-input" value={selectedPortfolio} onChange={e=>{setSelectedPortfolio(e.target.value);setSnapshot(null);}}><option value="">Select portfolio</option>{portfolios.map(p=><option key={p.id} value={p.id}>{p.name}</option>)}</select>
        <form className="tool-form" onSubmit={submitLedger}>
          <select className="tool-input" value={ledgerType} onChange={e=>setLedgerType(e.target.value)}><option value="deposit">Deposit</option><option value="withdrawal">Withdrawal</option><option value="buy">Buy shares</option><option value="sell">Sell shares</option><option value="dividend">Dividend</option><option value="fee">Fee</option><option value="tax">Tax</option></select>
          <input className="tool-input" type="date" value={ledgerDate} onChange={e=>setLedgerDate(e.target.value)} required/>
          <input className="tool-input" placeholder="Cash movement in PKR (deposit +, buy -)" value={ledgerCash} onChange={e=>setLedgerCash(e.target.value)} required/>
          <input className="tool-input" placeholder="Ticker (required for trades)" value={ledgerSymbol} onChange={e=>setLedgerSymbol(e.target.value.toUpperCase())}/>
          <input className="tool-input" placeholder="Quantity change (buy +, sell -)" value={ledgerQty} onChange={e=>setLedgerQty(e.target.value)}/>
          <button className="primary-button" disabled={busy||!selectedPortfolio}>Append ledger entry</button>
        </form>
        <button className="secondary-button" onClick={()=>void loadSnapshot()} disabled={!selectedPortfolio}>Refresh portfolio valuation</button>
        {snapshot&&<div className="snapshot"><div><span>Cash balance</span><b>PKR {snapshot.cash_balance}</b></div><div><span>Market value</span><b>{snapshot.valuation_complete?("PKR "+snapshot.market_value):"Incomplete — missing prices"}</b></div><div><span>Total value</span><b>{snapshot.total_value===null?"—":"PKR "+snapshot.total_value}</b></div>{snapshot.holdings?.map((h:any)=><div key={h.symbol}><span>{h.symbol} · {h.quantity} shares</span><b>{h.market_value===null?"No price":"PKR "+h.market_value}</b></div>)}</div>}
      </article>
      <article className="panel">
        <div className="panel-heading"><div><h2>Verified price entry</h2><p>Manual close-price observation with source attribution.</p></div><span className="tag">NO AUTO FEED</span></div>
        <form className="tool-form" onSubmit={submitPrice}>
          <input className="tool-input" placeholder="Ticker symbol" value={priceSymbol} onChange={e=>setPriceSymbol(e.target.value.toUpperCase())} required/>
          <input className="tool-input" type="date" value={priceDate} onChange={e=>setPriceDate(e.target.value)} required/>
          <input className="tool-input" placeholder="Closing price (PKR)" value={priceClose} onChange={e=>setPriceClose(e.target.value)} required/>
          <input className="tool-input" placeholder="Source name / reference" value={priceSource} onChange={e=>setPriceSource(e.target.value)} required/>
          <button className="primary-button" disabled={busy}>Save price observation</button>
        </form>
        <div className="helper-note">Only enter data you are authorized to use. Source and date are stored with every observation.</div>
      </article>
      <article className="panel">
        <div className="panel-heading"><div><h2>Portfolio analytics</h2><p>Enter comma-separated PSX ticker symbols with stored history.</p></div><span className="tag">RESEARCH</span></div>
        <input className="tool-input" placeholder="e.g. OGDC, MEBL, HBL" value={analysisSymbols} onChange={e=>setAnalysisSymbols(e.target.value.toUpperCase())}/>
        <div className="button-row"><button className="primary-button" disabled={busy} onClick={()=>void runAnalytics("optimizer")}>Run Markowitz optimizer</button><button className="secondary-button" disabled={busy} onClick={()=>void runAnalytics("risk")}>Run risk analysis (one symbol)</button></div>
        {analysisResult&&<pre className="result-box">{analysisResult}</pre>}
      </article>
    </div>
    <footer>QuantVest PSX Edition <span>Research and decision support · Not a broker · No order execution</span></footer>
    </section></main>;
}
