import { useState } from "react";
import { Link, useNavigate } from "react-router-dom";
import { api, message } from "../api";

export default function NewReview() {
  const [url, setUrl] = useState("");
  const [stage, setStage] = useState("");
  const [error, setError] = useState("");
  const navigate = useNavigate();
  const valid = /^https:\/\/github\.com\/[\w-]+\/[\w.-]+\/pull\/\d+\/?$/.test(url.trim());

  async function start(event) {
    event.preventDefault();
    setError("");
    try {
      setStage("Fetching pull request details…");
      const { data } = await api.post("/reviews", { pr_url: url.trim() });
      if (!["completed", "partial"].includes(data.status)) {
        setStage("AI agents are reviewing the changes…");
        await api.post(`/reviews/${data.id}/analyze`);
      }
      navigate(`/reviews/${data.id}`);
    } catch (reason) {
      setError(message(reason));
      setStage("");
    }
  }

  return <div>
    <div className="page-heading"><div><p className="eyebrow">A FRESH PAIR OF EYES</p><h1>Start a code review</h1><p className="page-subtitle">Get thoughtful, actionable feedback on any GitHub pull request.</p></div><Link to="/history" className="button-secondary">Review history <span>→</span></Link></div>
    <div className="new-review-layout">
      <form className="card review-form-card" onSubmit={start}>
        <p className="eyebrow">PULL REQUEST</p>
        <label className="form-label" htmlFor="pr-url">GitHub pull request URL</label>
        <div className="url-field"><span className="url-mark">⌘</span><input id="pr-url" className="form-control" value={url} onChange={(event) => setUrl(event.target.value)} placeholder="https://github.com/owner/repository/pull/42" autoComplete="url" /></div>
        <p className="form-hint">Paste a public or accessible GitHub pull request link to get started.</p>
        {url && !valid && <p className="form-hint" style={{ color: "#c44f5d" }}>Enter a valid pull request URL, such as github.com/owner/repo/pull/42.</p>}
        {error && <div className="alert-error" style={{ marginTop: 16 }}>{error}</div>}
        {stage && <div className="alert-note" style={{ marginTop: 16, display: "flex", alignItems: "center", gap: 10 }}><span className="spinner" style={{ width: 16, height: 16, margin: 0, borderWidth: 2 }} />{stage}</div>}
        <div className="form-footer"><p>🔒 Your code is handled securely and secrets are redacted before analysis.</p><button className="button-primary" type="submit" disabled={!valid || !!stage}>Review pull request <span>→</span></button></div>
      </form>
      <aside className="card how-card"><span className="badge badge-purple"><span className="badge-dot" /> YOUR REVIEW, IN THREE STEPS</span><h3 style={{ marginTop: 15 }}>From pull request to clear next steps.</h3>
        <div className="step-item"><span className="step-number">01</span><div><b>Connect your PR</b><p>We fetch the pull request details and changed files from GitHub.</p></div></div>
        <div className="step-item"><span className="step-number">02</span><div><b>Run focused analysis</b><p>AI and static checks look for bugs, risks, and maintainability issues.</p></div></div>
        <div className="step-item"><span className="step-number">03</span><div><b>Review with confidence</b><p>Explore prioritized findings, suggested fixes, and the full diff.</p></div></div>
      </aside>
    </div>
  </div>;
}
