import React from "react";
import { createRoot } from "react-dom/client";
import { BrowserRouter, NavLink, Route, Routes } from "react-router-dom";
import Dashboard from "./pages/Dashboard";
import Diff from "./pages/Diff";
import History from "./pages/History";
import Login from "./pages/Login";
import NewReview from "./pages/NewReview";
import Report from "./pages/Report";
import "./index.css";

function Mark() {
  return <span className="brand-mark" aria-hidden="true"><svg viewBox="0 0 36 36" fill="none"><rect x="2" y="2" width="32" height="32" rx="10" fill="currentColor"/><path d="m12 13 5-3 7 4v8l-7 4-5-3v-6l5-3 7 4m-7-4v12" stroke="#fff" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round"/></svg></span>;
}

createRoot(document.getElementById("root")).render(
  !localStorage.getItem("token") ? <Login /> : <BrowserRouter>
    <div className="app-shell">
      <aside className="sidebar">
        <NavLink to="/" className="brand"><Mark /><span>Review<span className="brand-light">Pilot</span><small>AI CODE INTELLIGENCE</small></span></NavLink>
        <div className="nav-caption">WORKSPACE</div>
        <nav className="side-nav">
          <NavLink to="/" end><span className="nav-icon">⌂</span> Overview</NavLink>
          <NavLink to="/new"><span className="nav-icon">＋</span> New review</NavLink>
          <NavLink to="/history"><span className="nav-icon">◷</span> Review history</NavLink>
        </nav>
        <div className="sidebar-bottom">
          <div className="sidebar-tip"><span className="tip-spark">✦</span><b>Ship with confidence</b><p>Catch issues early and keep your codebase healthy.</p></div>
          <button className="logout-button" onClick={() => { localStorage.removeItem("token"); window.location.reload(); }}><span className="nav-icon">↪</span> Sign out</button>
          <div className="user-chip"><div className="avatar">R</div><div><b>Review workspace</b><small>Owner account</small></div><span className="user-dots">···</span></div>
        </div>
      </aside>
      <div className="main-column">
        <header className="topbar"><div><span className="topbar-label">WORKSPACE</span><span className="topbar-divider">/</span><span className="topbar-current">Code reviews</span></div><div className="topbar-right"><span className="status-dot" /> All systems operational <span className="topbar-avatar">R</span></div></header>
        <main className="page-content">
        <Routes>
          <Route path="/" element={<Dashboard />} />
          <Route path="/new" element={<NewReview />} />
          <Route path="/history" element={<History />} />
          <Route path="/reviews/:id" element={<Report />} />
          <Route path="/reviews/:id/diff" element={<Diff />} />
        </Routes>
        </main>
      </div>
    </div>
  </BrowserRouter>,
);
