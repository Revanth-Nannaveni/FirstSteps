import { useState } from "react";

import { api, session, type User } from "../api";

const SAMPLE_USERS = [
  ["admin", "master data and users"],
  ["maker1", "maker for H&M, Next, George"],
  ["checker1", "checker for H&M, Next, George"],
  ["maker2", "maker for Primark, Target"],
  ["checker2", "checker for Primark, Target"],
];

/** Development sign-in by username. Real sign-in (password or SSO) replaces this before go-live. */
export default function SignInPage({ onSignedIn }: { onSignedIn: (user: User) => void }) {
  const [name, setName] = useState("");
  const [error, setError] = useState<string | null>(null);

  async function signIn(e: React.FormEvent) {
    e.preventDefault();
    session.set(name.trim().toLowerCase());
    try {
      onSignedIn(await api.me());
    } catch (err) {
      session.set(null);
      setError((err as Error).message);
    }
  }

  return (
    <div className="signin">
      <form className="card" onSubmit={signIn}>
        <div className="brand">First Steps<small>Pre-costing</small></div>
        {error && <div className="error">{error}</div>}
        <label className="field">Username
          <input autoFocus value={name} onChange={(e) => setName(e.target.value)} required />
        </label>
        <button className="primary" type="submit" style={{ marginTop: 12, width: "100%" }}>Sign in</button>
        <div className="muted small" style={{ marginTop: 16 }}>
          Development users:
          <ul>
            {SAMPLE_USERS.map(([u, what]) => (
              <li key={u}><button type="button" className="link" onClick={() => setName(u)}>{u}</button> – {what}</li>
            ))}
          </ul>
        </div>
      </form>
    </div>
  );
}
