import { useState } from "react";
import { Link, Navigate, useNavigate } from "react-router-dom";
import { api, getToken, saveSession } from "../api";

export function AuthPage({ mode }) {
  const navigate = useNavigate();
  const isRegister = mode === "register";
  const [name, setName] = useState("");
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);

  if (getToken()) return <Navigate to="/app/home" replace />;

  async function submit(event) {
    event.preventDefault();
    setError("");
    setBusy(true);
    try {
      const path = isRegister ? "/api/auth/register" : "/api/auth/login";
      const payload = isRegister ? { name, email, password } : { email, password };
      const result = await api(path, { method: "POST", body: JSON.stringify(payload) });
      saveSession("member", result.token);
      navigate("/app/home");
    } catch (err) {
      setError(err.message);
    } finally {
      setBusy(false);
    }
  }

  async function enterAsGuest() {
    setError("");
    setBusy(true);
    try {
      const result = await api("/api/auth/guest", { method: "POST" });
      saveSession("guest", result.token);
      navigate("/app/home");
    } catch (err) {
      setError(err.message);
    } finally {
      setBusy(false);
    }
  }

  return (
    <main className="gate">
      <section className="stage">
        <div className="oculus" aria-hidden="true" />
        <p className="kicker light">Public-domain library</p>
        <h1>Atrium</h1>
        <p className="stage-line">One shelf. A phone and a browser. The same reader on both.</p>
        <ul className="metrics">
          <li><strong>200</strong><span>books</span></li>
          <li><strong>5</strong><span>guest downloads</span></li>
          <li><strong>10</strong><span>member downloads</span></li>
        </ul>
      </section>

      <section className="sheet">
        <form onSubmit={submit}>
          <p className="kicker">{isRegister ? "New reader" : "Return"}</p>
          <h2>{isRegister ? "Create an account" : "Welcome back"}</h2>
          <p className="whisper">
            {isRegister
              ? "A member keeps a library and may take 10 books."
              : "Members sign in. Guests may take 5 books on this visit."}
          </p>

          {isRegister && (
            <label>
              Full name
              <input value={name} onChange={(event) => setName(event.target.value)} autoComplete="name" required />
            </label>
          )}
          <label>
            Email
            <input type="email" value={email} onChange={(event) => setEmail(event.target.value)} autoComplete="email" required />
          </label>
          <label>
            Password
            <input
              type="password"
              value={password}
              onChange={(event) => setPassword(event.target.value)}
              autoComplete={isRegister ? "new-password" : "current-password"}
              minLength={8}
              required
            />
          </label>

          {error && <p className="error">{error}</p>}

          <div className="actions">
            <button className="primary" type="submit" disabled={busy}>
              {isRegister ? "Create account" : "Sign in"}
            </button>
            {!isRegister && (
              <button className="secondary" type="button" onClick={enterAsGuest} disabled={busy}>
                Continue as guest
              </button>
            )}
          </div>

          <p className="switch">
            {isRegister ? (
              <>Already reading here? <Link to="/login">Sign in</Link></>
            ) : (
              <>First visit? <Link to="/register">Create an account</Link></>
            )}
          </p>
        </form>
        {!isRegister && <p className="desk">reader@atrium.library · Atrium2026</p>}
      </section>
    </main>
  );
}
