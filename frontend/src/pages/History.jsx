import { useEffect, useMemo, useState } from "react";
import { Link } from "react-router-dom";
import { api, message } from "../api";

function statusStyle(status = "") {
  const value = status.toLowerCase();
  if (value === "completed") return "badge-success";
  if (value === "partial" || value === "running" || value === "pending") return "badge-warning";
  if (value === "failed") return "badge-danger";
  return "badge-neutral";
}

export default function History() {
  const [rows, setRows] = useState([]);
  const [query, setQuery] = useState("");
  const [error, setError] = useState("");
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    api.get("/reviews").then((response) => setRows(response.data)).catch((reason) => setError(message(reason))).finally(() => setLoading(false));
  }, []);

  async function remove(id) {
    if (!window.confirm("Delete this review? This action cannot be undone.")) return;
    try {
      await api.delete(`/reviews/${id}`);
      setRows((current) => current.filter((row) => row.id !== id));
    } catch (reason) { setError(message(reason)); }
  }

  const filtered = useMemo(() => rows.filter((row) => `${row.repository_owner}/${row.repository_name} ${row.pr_title} ${row.pr_number}`.toLowerCase().includes(query.toLowerCase())), [rows, query]);

  return <div>
    <div className="page-heading"><div><p className="eyebrow">YOUR REVIEW ACTIVITY</p><h1>Review history</h1><p className="page-subtitle">Find a past pull request review and pick up where you left off.</p></div><Link to="/new" className="button-primary"><span>＋</span> New review</Link></div>
    {error && <div className="alert-error" style={{ marginBottom: 14 }}>{error}</div>}
    <div className="toolbar"><div className="search-wrap"><span className="search-glyph">⌕</span><input aria-label="Search reviews" className="form-control" placeholder="Search repository or pull request…" value={query} onChange={(event) => setQuery(event.target.value)} /></div><span className="muted" style={{ fontSize: 10 }}>{filtered.length} {filtered.length === 1 ? "review" : "reviews"}</span></div>
    {loading ? <div className="loading-state"><div><div className="spinner" />Loading reviews…</div></div> : filtered.length ? <div className="card table-card"><table className="review-table"><thead><tr><th>Pull request</th><th>Status</th><th>Reviewed</th><th aria-label="Actions" /></tr></thead><tbody>
      {filtered.map((row) => <tr key={row.id}>
        <td><Link className="repo-name" to={`/reviews/${row.id}`}>{row.repository_owner}/{row.repository_name} <span style={{ color: "#9aa3b1" }}>#{row.pr_number}</span></Link><span className="pr-title">{row.pr_title || "Untitled pull request"}</span></td>
        <td><span className={`badge ${statusStyle(row.status)}`}><span className="badge-dot" />{row.status}</span></td>
        <td>{row.created_at ? new Date(row.created_at).toLocaleDateString(undefined, { month: "short", day: "numeric", year: "numeric" }) : "—"}</td>
        <td><div className="row-actions"><Link className="icon-button" to={`/reviews/${row.id}`} aria-label="Open review" title="Open review">↗</Link><button className="icon-button" onClick={() => remove(row.id)} aria-label="Delete review" title="Delete review">×</button></div></td>
      </tr>)}
    </tbody></table></div> : <div className="card empty-card"><div className="empty-icon">⌁</div><h3>{query ? "No matching reviews" : "Your review history starts here"}</h3><p>{query ? "Try a different repository name or pull request title." : "Start with a GitHub pull request and your reviews will appear here."}</p>{!query && <Link to="/new" className="button-primary">Start your first review <span>→</span></Link>}</div>}
  </div>;
}
