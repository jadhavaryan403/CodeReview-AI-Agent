import { useState } from "react";
import { api, message } from "../api";

function BrandMark() {
  return <span className="brand-mark" aria-hidden="true"><svg viewBox="0 0 36 36" fill="none"><rect x="2" y="2" width="32" height="32" rx="10" fill="currentColor"/><path d="m12 13 5-3 7 4v8l-7 4-5-3v-6l5-3 7 4m-7-4v12" stroke="#fff" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round"/></svg></span>;
}

export default function Login() {
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [error, setError] = useState("");
  const [mode, setMode] = useState("login");
  const [busy, setBusy] = useState(false);
  const registering = mode === "register";

  async function send(event) {
    event.preventDefault();
    setError("");
    setBusy(true);
    try {
      const { data } = await api.post(`/auth/${mode}`, { email, password });
      localStorage.setItem("token", data.access_token);
      window.location.reload();
    } catch (reason) {
      setError(message(reason));
      setBusy(false);
    }
  }

  return <div className="login-page">
    <section className="login-visual">
      <div className="login-brand"><BrandMark /><span>ReviewPilot<small>AI CODE INTELLIGENCE</small></span></div>
      <div className="login-copy"><p className="eyebrow">A BETTER WAY TO REVIEW</p><h1>Ship great code.<br /><span>Skip the guesswork.</span></h1><p>Thoughtful AI-powered code reviews help your team catch the important things and move forward with confidence.</p><div className="login-points"><span>Actionable insights</span><span>Secure by design</span></div></div>
      <div className="login-foot">Your next great review starts here.</div>
    </section>
    <section className="login-panel"><form className="login-form" onSubmit={send}>
      <div className="login-mini-brand"><BrandMark /><span>ReviewPilot<small>AI CODE INTELLIGENCE</small></span></div>
      <p className="eyebrow">WELCOME {registering ? "ABOARD" : "BACK"}</p>
      <h2>{registering ? "Create your account" : "Sign in to ReviewPilot"}</h2>
      <p>{registering ? "Set up your owner account to get started." : "Your code health workspace is ready when you are."}</p>
      {error && <div className="alert-error">{error}</div>}
      <label className="form-label" htmlFor="email">Email address</label><input id="email" className="form-control" type="email" placeholder="you@company.com" value={email} onChange={(event) => setEmail(event.target.value)} autoComplete="email" required />
      <label className="form-label" htmlFor="password">Password</label><input id="password" className="form-control" type="password" placeholder={registering ? "At least 8 characters" : "Enter your password"} value={password} onChange={(event) => setPassword(event.target.value)} autoComplete={registering ? "new-password" : "current-password"} minLength={registering ? 8 : undefined} required />
      <button className="button-primary login-submit" type="submit" disabled={busy}>{busy ? "Please wait…" : registering ? "Create owner account" : "Sign in"}<span>→</span></button>
      <button className="button-secondary login-switch" type="button" onClick={() => { setError(""); setMode(registering ? "login" : "register"); }}>{registering ? "Already have an account? Sign in" : "New here? Create owner account"}</button>
      <div className="login-note">Protected access · Your code stays yours</div>
    </form></section>
  </div>;
}
