import { Activity, ArrowDownRight, ArrowUpRight, BarChart3, BriefcaseBusiness, CircleDollarSign, Database, Gauge, Search, ShieldAlert, Wallet } from "lucide-react";

const stats = [
  { label: "Portfolio value", value: "—", note: "Connect or create a portfolio", icon: BriefcaseBusiness },
  { label: "Available cash", value: "—", note: "No ledger configured", icon: Wallet },
  { label: "Daily P&L", value: "—", note: "Awaiting verified prices", icon: Activity },
  { label: "Portfolio return", value: "—", note: "No performance history", icon: CircleDollarSign },
];

const nav = ["Overview", "Live Market", "Stock Research", "Portfolios", "Optimizer", "Risk Lab", "Backtesting", "Reports", "Data & Settings"];

export default function Home() {
  return (
    <main className="shell">
      <aside className="sidebar">
        <div className="brand"><div className="brand-mark">Q</div><div><strong>QuantVest</strong><span>PSX EDITION</span></div></div>
        <div className="workspace-label">WORKSPACE</div>
        <nav>{nav.map((item, i) => <a className={i === 0 ? "nav-item active" : "nav-item"} href="#" key={item}><span className="nav-dot" />{item}</a>)}</nav>
        <div className="sidebar-bottom"><div className="mode-indicator"><span /> DEVELOPMENT MODE</div><small>Build 0.1.0 · Foundation</small></div>
      </aside>

      <section className="content">
        <header className="topbar">
          <div className="crumb">Workspace <span>/</span> <b>Overview</b></div>
          <div className="top-actions"><div className="market-status"><i /> DATA NOT CONNECTED</div><button className="icon-button" aria-label="Search"><Search size={17}/></button><div className="avatar">QV</div></div>
        </header>

        <div className="page-heading">
          <div><div className="eyebrow">PORTFOLIO INTELLIGENCE</div><h1>Overview</h1><p>Your PSX investment workspace, all in one place.</p></div>
          <button className="primary-button" disabled title="Portfolio creation is scheduled for the portfolio-core phase">＋ New portfolio</button>
        </div>

        <div className="notice"><ShieldAlert size={18}/><div><b>Foundation environment</b><span>Market data is not connected. No live prices, investment returns or portfolio values are being displayed.</span></div><em>DEVELOPMENT</em></div>

        <div className="stats-grid">
          {stats.map(({label,value,note,icon:Icon}) => <article className="stat-card" key={label}><div className="stat-top"><span>{label}</span><Icon size={18}/></div><strong>{value}</strong><small>{note}</small></article>)}
        </div>

        <div className="main-grid">
          <article className="panel performance">
            <div className="panel-heading"><div><h2>Portfolio performance</h2><p>Performance history will appear after ledger and valuation are implemented.</p></div><span className="tag">NO DATA</span></div>
            <div className="empty-chart"><div className="chart-icon"><BarChart3 size={25}/></div><b>No performance series yet</b><span>Connect verified market data and record portfolio transactions to begin.</span><div className="chart-line"><i/><i/><i/><i/><i/><i/><i/></div></div>
          </article>
          <article className="panel allocation">
            <div className="panel-heading"><div><h2>Asset allocation</h2><p>Actual holdings and cash</p></div><span className="tag">NOT SET UP</span></div>
            <div className="allocation-empty"><div className="donut"><div><BriefcaseBusiness size={22}/></div></div><b>No portfolio selected</b><span>Allocation will be calculated from the auditable ledger.</span></div>
          </article>
        </div>

        <div className="lower-grid">
          <article className="panel"><div className="panel-heading"><div><h2>Market watch</h2><p>PSX instruments with verified coverage</p></div><span className="tag">DISCONNECTED</span></div><div className="table-empty"><Database size={20}/><span>Instrument universe has not been loaded.</span></div></article>
          <article className="panel"><div className="panel-heading"><div><h2>Risk snapshot</h2><p>Historical risk diagnostics</p></div><Gauge size={18}/></div><div className="risk-empty"><ArrowUpRight size={18}/><span>Risk metrics unavailable until valid return observations exist.</span></div></article>
        </div>
        <footer>QuantVest PSX Edition <span>Analytical decision support · Not a brokerage or order execution system</span></footer>
      </section>
    </main>
  );
}
