import { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import { Bar, BarChart, CartesianGrid, ResponsiveContainer, Tooltip, XAxis, YAxis } from "recharts";
import { api, message } from "../api";

const rows = (values) => Object.entries(values || {}).map(([name, value]) => ({ name: name.replaceAll("_", " "), value }));

export default function Dashboard() {
  const [data, setData] = useState();
  const [error, setError] = useState("");

  useEffect(() => {
    api.get("/analytics/dashboard").then((response) => setData(response.data)).catch((reason) => setError(message(reason)));
  }, []);

  if (!data && !error) return <div className="loading-state"><div><div className="spinner" />Preparing your workspace…</div></div>;

  const score = data?.average_score;
  const metrics = [
    ["Total reviews", data?.total_reviews ?? 0, "◷", "purple", "Across all repositories"],
    ["Issues detected", data?.total_issues ?? 0, "⌁", "blue", "Findings from your reviews"],
    ["Critical & high", data?.serious ?? 0, "⚑", "orange", "Worth addressing first"],
    ["Average score", score ?? "—", "✦", "green", "Estimated code quality"],
  ];
  const tooltip = ({ active, payload, label }) => active && payload?.length ? <div className="chart-tooltip"><strong>{label}</strong><span>{payload[0].value} reviews</span></div> : null;
  const chart = (title, subtitle, chartRows, color = "#7868ec") => (
    <section className="card chart-card">
      <h2>{title}</h2><p className="chart-subtitle">{subtitle}</p>
      {chartRows?.length ? <div className="chart-wrap"><ResponsiveContainer width="100%" height="100%">
        <BarChart data={chartRows} margin={{ top: 8, right: 4, left: -22, bottom: 0 }}>
          <CartesianGrid vertical={false} stroke="#eef0f5" />
          <XAxis dataKey="name" axisLine={false} tickLine={false} tick={{ fill: "#98a2b3", fontSize: 9 }} interval={0} />
          <YAxis allowDecimals={false} axisLine={false} tickLine={false} tick={{ fill: "#a3acba", fontSize: 9 }} />
          <Tooltip content={tooltip} cursor={{ fill: "#f7f6ff" }} />
          <Bar dataKey="value" fill={color} radius={[5, 5, 0, 0]} maxBarSize={38} />
        </BarChart>
      </ResponsiveContainer></div> : <div className="empty-state"><div><div className="empty-icon">⌁</div>Not enough data yet</div></div>}
    </section>
  );

  return <div>
    <div className="page-heading">
      <div><p className="eyebrow">YOUR CODEBASE AT A GLANCE</p><h1>Overview</h1><p className="page-subtitle">A clear picture of quality across your recent code reviews.</p></div>
      <Link to="/new" className="button-primary"><span>＋</span> Start a review</Link>
    </div>
    {error && <div className="alert-error" style={{ marginBottom: 16 }}>{error}</div>}
    <div className="stats-grid">{metrics.map(([label, value, icon, tone, note]) => <article className="card stat-card" key={label}>
      <div className="stat-top"><span>{label}</span><span className={`stat-icon ${tone}`}>{icon}</span></div>
      <div className="stat-value">{value}</div><div className="stat-foot">{note}</div>
    </article>)}</div>
    {data && <div className="dashboard-grid">
      {chart("Issues by category", "Where review findings are showing up", rows(data.by_category))}
      {chart("Severity breakdown", "Findings grouped by impact", rows(data.by_severity), "#4e9bd7")}
      <div className="trend-card">{chart("Quality trend", "Score across your recent reviews", (data.trend || []).map((value, index) => ({ name: `Review ${index + 1}`, value })), "#37a982")}</div>
    </div>}
  </div>;
}
