import React from "react";
import { supabase } from "./supabase";

export default function AuthGate({ children }) {
  const [session, setSession] = React.useState(null);
  const [loading, setLoading] = React.useState(true);
  const [mode, setMode] = React.useState("signin");
  const [email, setEmail] = React.useState("");
  const [password, setPassword] = React.useState("");
  const [busy, setBusy] = React.useState(false);
  const [notice, setNotice] = React.useState("");
  const [error, setError] = React.useState("");

  React.useEffect(() => {
    if (!supabase) { setLoading(false); return; }
    // Subscription includes INITIAL_SESSION and handles email-confirmation redirects,
    // refreshes, sign-out, and changes in other browser tabs.
    const { data: { subscription } } = supabase.auth.onAuthStateChange((_event, next) => {
      setSession(next);
      setLoading(false);
      setPassword("");
    });
    return () => subscription.unsubscribe();
  }, []);

  async function submit(event) {
    event.preventDefault();
    setBusy(true); setError(""); setNotice("");
    try {
      const result = mode === "signup"
        ? await supabase.auth.signUp({ email: email.trim(), password,
            options: { emailRedirectTo: `${window.location.origin}/` } })
        : await supabase.auth.signInWithPassword({ email: email.trim(), password });
      if (result.error) throw result.error;
      if (mode === "signup" && !result.data.session) {
        setNotice("Check your email for a confirmation link, then return here to sign in.");
        setPassword(""); setMode("signin");
      }
    } catch (err) { setError(err.message || "Could not sign in. Please try again."); }
    finally { setBusy(false); }
  }

  async function signOut() {
    setError("");
    // Local scope signs out this device and keeps other devices signed in.
    const { error: signOutError } = await supabase.auth.signOut({ scope: "local" });
    if (signOutError) setError(signOutError.message);
  }

  if (session) return <>
    <div className="account-bar">
      <span title={session.user.email}>{session.user.email}</span>
      <button type="button" onClick={signOut}>Sign out</button>
      {error && <span role="alert">{error}</span>}
    </div>
    {React.cloneElement(children, { key: session.user.id, user: session.user })}
  </>;

  return <main className="auth-shell">
    <section className="auth-card" aria-labelledby="auth-title">
      <div className="brand-mark">J</div>
      <p className="eyebrow">J.A.R.V.I.S</p>
      <h1 id="auth-title">{loading ? "Restoring your session…" : mode === "signup" ? "Create your account" : "Welcome back"}</h1>
      {!supabase ? <p role="alert">Add the Supabase URL and publishable key to frontend/.env, then restart Vite.</p>
        : loading ? <p role="status">Connecting to your workspace.</p>
        : <>
          <p>Your chats, projects, and memories stay with your account.</p>
          <form onSubmit={submit}>
            <label htmlFor="auth-email">Email</label>
            <input id="auth-email" type="email" autoComplete="email" required value={email}
              onChange={event => setEmail(event.target.value)} disabled={busy} />
            <label htmlFor="auth-password">Password</label>
            <input id="auth-password" type="password" minLength={mode === "signup" ? 8 : undefined}
              autoComplete={mode === "signup" ? "new-password" : "current-password"}
              required value={password} onChange={event => setPassword(event.target.value)} disabled={busy} />
            {error && <p className="auth-error" role="alert">{error}</p>}
            {notice && <p role="status">{notice}</p>}
            <button className="auth-submit" disabled={busy} type="submit">
              {busy ? "Please wait…" : mode === "signup" ? "Create account" : "Sign in"}
            </button>
          </form>
          <button className="auth-switch" type="button" disabled={busy} onClick={() => {
            setMode(mode === "signin" ? "signup" : "signin"); setError(""); setNotice(""); setPassword("");
          }}>{mode === "signin" ? "New here? Create an account" : "Already have an account? Sign in"}</button>
        </>}
    </section>
  </main>;
}
