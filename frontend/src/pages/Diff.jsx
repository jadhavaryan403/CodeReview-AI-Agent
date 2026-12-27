import { DiffEditor } from "@monaco-editor/react";
import { useEffect, useRef, useState } from "react";
import { Link, useParams } from "react-router-dom";
import { api, message } from "../api";

const languageFor = (path = "") => ({ js: "javascript", jsx: "javascript", ts: "typescript", tsx: "typescript", py: "python", html: "html", css: "css", json: "json", md: "markdown", java: "java", go: "go", rs: "rust" }[path.split(".").pop()?.toLowerCase()] || "plaintext");

export default function Diff() {
  const { id } = useParams();
  const [data, setData] = useState();
  const [issues, setIssues] = useState([]);
  const [path, setPath] = useState("");
  const [question, setQuestion] = useState("");
  const [answer, setAnswer] = useState("");
  const [asking, setAsking] = useState(false);
  const editor = useRef();

  useEffect(() => {
    api.get(`/reviews/${id}/diffs`).then((response) => {
      setData(response.data);
      setPath(response.data.files[0]?.path || "");
    }).catch((reason) => setAnswer(message(reason)));
    api.get(`/reviews/${id}/issues`).then((response) => setIssues(response.data)).catch(() => {});
  }, [id]);

  async function ask(event) {
    event.preventDefault();
    if (!question.trim()) return;
    setAsking(true);
    setAnswer("");
    try {
      setAnswer((await api.post(`/reviews/${id}/chat`, { question: question.trim() })).data.answer);
    } catch (reason) { setAnswer(message(reason)); }
    finally { setAsking(false); }
  }

  if (!data) return <div className="loading-state"><div><div className="spinner" />Loading pull request diff…</div></div>;
  const file = data.files.find((item) => item.path === path);
  const { pr } = data;
  const fileIssues = issues.filter((item) => item.file_path === path);

  return <div>
    <div className="diff-header"><p className="eyebrow">CODE REVIEW WORKSPACE</p><h1 className="page-title">{pr.pr_title}</h1><div className="diff-meta"><span>{pr.author}</span><span>·</span><span>{pr.head_branch} → {pr.base_branch}</span><span>·</span><span>{data.files.length} changed {data.files.length === 1 ? "file" : "files"}</span><span>·</span><a className="text-link" href={pr.pr_url} target="_blank" rel="noreferrer">Open on GitHub ↗</a><Link className="text-link" to={`/reviews/${id}`}>View report →</Link></div></div>
    <div className="diff-layout">
      <section>
        <div className="card diff-main-card"><div className="diff-filebar"><select className="form-control" aria-label="Choose changed file" value={path} onChange={(event) => setPath(event.target.value)}>{data.files.map((item) => <option key={item.path} value={item.path}>{item.path}</option>)}</select><span className="muted" style={{ fontSize: 9 }}>{fileIssues.length ? `${fileIssues.length} review finding${fileIssues.length === 1 ? "" : "s"}` : "Pull request changes"}</span></div>
          {file?.available ? <div className="diff-editor"><DiffEditor height="58vh" theme="vs-dark" language={languageFor(path)} original={file.original} modified={file.modified} options={{ readOnly: true, minimap: { enabled: false }, renderSideBySide: true, scrollBeyondLastLine: false, fontSize: 12, automaticLayout: true, padding: { top: 12 } }} onMount={(instance) => { editor.current = instance; }} /></div> : <div className="empty-state" style={{ minHeight: 230 }}><div><div className="empty-icon">⌁</div>Full source is not available for this file.<br />You can still explore its review findings.</div></div>}
        </div>
        <section className="card chat-card"><h2 className="chat-title">✦ Ask about this review</h2><form className="chat-form" onSubmit={ask}><input className="form-control" placeholder="Ask a question about the code changes…" value={question} onChange={(event) => setQuestion(event.target.value)} /><button className="button-primary" disabled={!question.trim() || asking}>{asking ? "Thinking…" : "Ask"}<span>→</span></button></form>{answer && <div className="chat-answer">{answer}</div>}</section>
      </section>
      <aside className="diff-sidebar">
        <section className="card diff-side-card"><h3>Pull request details</h3><div className="report-meta" style={{ marginBottom: 9 }}><span>{pr.head_branch}</span><span>→</span><span>{pr.base_branch}</span></div><p className="diff-pr-description">{pr.pr_description || "No description was provided for this pull request."}</p><p className="issue-location">Commit {pr.head_sha}</p></section>
        <section className="card diff-side-card"><h3>Suggested fixes <span className="issue-count">{fileIssues.length}</span></h3>{fileIssues.length ? fileIssues.map((item, index) => <div className="suggestion-item" key={`${item.start_line}-${index}`}><button onClick={() => editor.current?.getModifiedEditor().revealLineInCenter(item.start_line)}>Line {item.start_line} ↗</button><p>{item.title}</p><pre className="code-block suggested-code">{item.suggested_code || item.suggestion}</pre></div>) : <div className="empty-state" style={{ minHeight: 80 }}>No findings for this file.</div>}</section>
      </aside>
    </div>
  </div>;
}
