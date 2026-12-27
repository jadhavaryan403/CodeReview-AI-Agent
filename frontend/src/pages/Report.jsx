import { useEffect, useMemo, useState } from "react";
import { Link, useParams } from "react-router-dom";
import { api, message } from "../api";

const severityClass = (severity = "") => ({ critical: "badge-danger", high: "badge-danger", medium: "badge-warning", low: "badge-success", info: "badge-neutral" }[severity.toLowerCase()] || "badge-neutral");
const statusClass = (status = "") => status.toLowerCase().includes("valid") ? "badge-success" : status.toLowerCase().includes("reject") ? "badge-neutral" : "badge-purple";

export default function Report() {
  const { id } = useParams();
  const [review, setReview] = useState();
  const [report, setReport] = useState();
  const [severity, setSeverity] = useState("");
  const [picked, setPicked] = useState({});
  const [note, setNote] = useState("");
  const [working, setWorking] = useState(false);

  useEffect(() => {
    setReview(undefined);
    setReport(undefined);
    api.get(`/reviews/${id}`).then((response) => setReview(response.data)).catch((reason) => setNote(message(reason)));
    api.get(`/reviews/${id}/report`).then((response) => setReport(response.data)).catch((reason) => setNote(message(reason)));
  }, [id]);

  async function analyze() {
    setNote("");
    setWorking(true);
    try {
      setReport((await api.post(`/reviews/${id}/analyze`)).data);
      setPicked({});
    } catch (reason) { setNote(message(reason)); }
    finally { setWorking(false); }
  }

  async function publish() {
    const comments = Object.entries(picked).map(([index, body]) => ({ index: Number(index), body }));
    if (!comments.length) return;
    if (!window.confirm(`Publish ${comments.length} comment(s) to GitHub?`)) return;
    setWorking(true);
    try {
      await api.post(`/reviews/${id}/publish`, { summary: report.summary, comments, confirm: true });
      setNote("Published to GitHub.");
      setPicked({});
    } catch (reason) { setNote(message(reason)); }
    finally { setWorking(false); }
  }

  function toggle(index, issue) {
    setPicked((current) => {
      const next = { ...current };
      if (index in next) delete next[index];
      else next[index] = `${issue.title}\n\n${issue.description}\n\n${issue.suggestion}`;
      return next;
    });
  }

  const issues = report?.issues || [];
  const visibleIssues = useMemo(() => issues.map((issue, index) => ({ issue, index })).filter(({ issue }) => !severity || issue.severity === severity), [issues, severity]);
  const score = report?.quality_score;

  if (!report) return <div>
    <div className="page-heading"><div><p className="eyebrow">CODE REVIEW</p><h1>{review?.pr_title || "Review report"}</h1><p className="page-subtitle">{review ? `${review.repository_owner}/${review.repository_name} · Pull request #${review.pr_number}` : "Loading review details…"}</p></div></div>
    <div className="card" style={{ textAlign: "center", padding: 38 }}><div className="empty-icon">✦</div><h2 className="section-title">Ready for an in-depth review?</h2><p className="page-subtitle" style={{ marginBottom: 18 }}>Run the analysis to surface prioritized findings and suggested improvements.</p>{note && <p className="alert-error" style={{ maxWidth: 480, margin: "0 auto 15px" }}>{note}</p>}<button className="button-primary" onClick={analyze} disabled={working}>{working ? "Analyzing…" : "Run analysis"}<span>→</span></button></div>
  </div>;

  return <div>
    <div className="report-header">
      <div className="report-topline"><div><p className="eyebrow">REVIEW REPORT · {review?.repository_owner}/{review?.repository_name}</p><h1 className="report-title">{review?.pr_title || `Pull request #${review?.pr_number}`}</h1><div className="report-meta"><span>PR #{review?.pr_number}</span><span>·</span><span>{review?.created_at ? new Date(review.created_at).toLocaleDateString(undefined, { month: "long", day: "numeric", year: "numeric" }) : "Review"}</span><span className={`badge ${review?.status === "completed" ? "badge-success" : "badge-warning"}`}><span className="badge-dot" />{review?.status || "reviewed"}</span></div></div>
        <div className="report-actions"><Link className="button-secondary" to={`/reviews/${id}/diff`}>View pull request diff <span>↗</span></Link>{review?.pr_url && <a className="button-secondary" href={review.pr_url} target="_blank" rel="noreferrer">GitHub <span>↗</span></a>}</div></div>
      {report.summary && <p className="report-summary">{report.summary}</p>}
      <div className="report-score-row"><span className="score-number">{score ?? "—"}<span style={{ fontSize: 12, color: "#98a1b0", fontWeight: 600 }}> / 100</span></span><div className="score-track"><div className="score-fill" style={{ width: `${Math.min(100, Math.max(0, Number(score) || 0))}%` }} /></div><span className="score-label">Estimated code quality</span><span className="badge badge-purple">{issues.length} {issues.length === 1 ? "finding" : "findings"}</span></div>
    </div>

    {note && <div className={note === "Published to GitHub." ? "alert-note" : "alert-error"} style={{ marginBottom: 14 }}>{note}</div>}
    {report.errors?.map((error, index) => <div key={index} className="alert-note" style={{ marginBottom: 8 }}>{error}</div>)}
    <div className="issues-toolbar"><div><span className="issues-heading">Review findings</span><span className="issue-count">{visibleIssues.length} shown</span></div><select className="issues-filter" aria-label="Filter by severity" value={severity} onChange={(event) => setSeverity(event.target.value)}><option value="">All severities</option>{["critical", "high", "medium", "low", "info"].map((value) => <option key={value} value={value}>{value[0].toUpperCase() + value.slice(1)}</option>)}</select></div>
    {visibleIssues.length ? <div className="issue-list">{visibleIssues.map(({ issue, index }) => <article className="card issue-card" key={`${issue.file_path}-${issue.start_line}-${index}`}>
      <div className="issue-head"><input className="issue-select" type="checkbox" aria-label={`Select ${issue.title} for publishing`} checked={index in picked} onChange={() => toggle(index, issue)} /><div className="issue-main"><div className="issue-title-row"><span className="issue-title">{issue.title}</span><span className={`badge ${severityClass(issue.severity)}`}><span className="badge-dot" />{issue.severity}</span><span className={`badge ${statusClass(issue.validation_status)}`}>{issue.validation_status || "AI finding"}</span></div><p className="issue-location">{issue.category} · {issue.file_path}{issue.start_line ? `:${issue.start_line}` : ""}</p></div></div>
      <div className="issue-body"><p>{issue.description}</p>{issue.suggestion && <p><strong style={{ color: "#4e5b73" }}>Suggested improvement:</strong> {issue.suggestion}</p>}
        {issue.original_code && <><p><strong style={{ color: "#4e5b73" }}>Current code</strong></p><pre className="code-block">{issue.original_code}</pre></>}
        {issue.suggested_code && <><div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", margin: "10px 0 6px" }}><strong style={{ fontSize: 10, color: "#4e5b73" }}>Suggested code</strong><button className="button-secondary" style={{ minHeight: 27, padding: "0 9px", fontSize: 9 }} onClick={() => navigator.clipboard?.writeText(issue.suggested_code)}>Copy code</button></div><pre className="code-block suggested-code">{issue.suggested_code}</pre></>}
        {index in picked && <textarea className="issue-edit" rows={5} aria-label="Edit GitHub comment" value={picked[index]} onChange={(event) => setPicked((current) => ({ ...current, [index]: event.target.value }))} style={{ marginTop: 10 }} />}
      </div>
    </article>)}</div> : <div className="card empty-card"><div className="empty-icon">✓</div><h3>{issues.length ? "No findings at this severity" : "No findings to show"}</h3><p>{issues.length ? "Try selecting another severity filter." : "This review did not return any issues."}</p></div>}
    <p className="score-note">Quality score is an estimate based on validated findings and is not a guarantee of correctness.</p>
    {Object.keys(picked).length > 0 && <div className="report-footer"><span>{Object.keys(picked).length} finding{Object.keys(picked).length === 1 ? "" : "s"} selected <span style={{ color: "#aeb5c8" }}>· Review comments before publishing</span></span><button className="button-primary" disabled={working} onClick={publish}>{working ? "Publishing…" : "Publish to GitHub"}<span>↗</span></button></div>}
  </div>;
}
