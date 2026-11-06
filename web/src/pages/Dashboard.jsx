import { useEffect, useState } from "react";
import { Link, NavLink, useNavigate, useParams } from "react-router-dom";
import { api, clearSession } from "../api";

const NAV = [
  ["home", "Home"],
  ["catalog", "Catalog"],
  ["library", "Library"],
  ["assistant", "Assistant"],
  ["account", "Account"],
];

const SPINES = [
  ["78%", "#1C1712"], ["100%", "#D4532B"], ["86%", "#2F4A3C"], ["64%", "#C4A574"],
  ["94%", "#3C2A24"], ["72%", "#8C3B2A"], ["88%", "#1C1712"], ["60%", "#D4532B"],
  ["96%", "#2F4A3C"], ["70%", "#A68456"], ["84%", "#3C2A24"], ["92%", "#1C1712"],
  ["66%", "#8C3B2A"], ["90%", "#2F4A3C"], ["74%", "#C4A574"], ["98%", "#1C1712"],
  ["68%", "#D4532B"], ["86%", "#3C2A24"],
];

function greeting() {
  const hour = new Date().getHours();
  if (hour < 12) return "Good morning";
  if (hour < 18) return "Good afternoon";
  return "Good evening";
}

export function Dashboard() {
  const { section } = useParams();
  const navigate = useNavigate();
  const active = NAV.some(([id]) => id === section) ? section : "home";
  const [session, setSession] = useState(null);
  const [summary, setSummary] = useState(null);
  const [plan, setPlan] = useState(null);
  const [error, setError] = useState("");

  useEffect(() => {
    let ignore = false;
    async function load() {
      try {
        const [me, catalog, agent] = await Promise.all([
          api("/api/me"),
          api("/api/catalog/summary"),
          api("/api/agent/plan"),
        ]);
        if (!ignore) {
          setSession(me);
          setSummary(catalog);
          setPlan(agent);
        }
      } catch (err) {
        if (err.status === 401) {
          clearSession();
          navigate("/login", { replace: true });
          return;
        }
        if (!ignore) setError(err.message);
      }
    }
    load();
    return () => {
      ignore = true;
    };
  }, [navigate]);

  async function logout() {
    try {
      await api("/api/auth/logout", { method: "POST" });
    } catch {
      // Close the browser session even if the server already dropped it.
    }
    clearSession();
    navigate("/login", { replace: true });
  }

  const guest = session?.kind === "guest";

  return (
    <div className="room">
      <header className="mast">
        <Link to="/app/home" className="wordmark">Atrium</Link>
        <nav>
          {NAV.map(([id, label]) => (
            <NavLink key={id} to={`/app/${id}`} className={active === id ? "active" : ""}>
              {label}
            </NavLink>
          ))}
        </nav>
        <p className="who">
          <span>{guest ? "Guest" : session?.role === "admin" ? "Librarian" : "Member"}</span>
          <strong>{session?.name || "…"}</strong>
        </p>
      </header>

      <main>
        {error && <p className="error">{error}</p>}
        {!session && !error && <p className="whisper">Opening the room…</p>}
        {session && active === "home" && <Home session={session} summary={summary} greetingText={greeting()} />}
        {session && active === "catalog" && <Catalog summary={summary} />}
        {session && active === "library" && <Library guest={guest} />}
        {session && active === "assistant" && <Assistant plan={plan} />}
        {session && active === "account" && <Account session={session} onLogout={logout} />}
      </main>
    </div>
  );
}

function Home({ session, summary, greetingText }) {
  const guest = session.kind === "guest";
  return (
    <div className="poster">
      <p className="kicker">{guest ? "Guest mode" : "Member"}</p>
      <h2>{guest ? "Five books, then this visit ends." : `${greetingText}, ${session.name}.`}</h2>
      {guest && (
        <p className="whisper wide">No account, no saved shelf. Downloads on a guest visit stop at five.</p>
      )}
      <div className="figures">
        <figure>
          <strong>{summary ? summary.book_count : "–"}</strong>
          <figcaption>of 200 books</figcaption>
        </figure>
        <figure>
          <strong>{session.downloads_remaining}</strong>
          <figcaption>{guest ? "left this visit" : "left on this account"}</figcaption>
        </figure>
        <figure>
          <strong className="word">Quiet</strong>
          <figcaption>assistant, waiting inside</figcaption>
        </figure>
      </div>
      <div className="doors">
        <Link to="/app/catalog"><small>01</small><strong>Catalog</strong><span>One shelf for both apps.</span></Link>
        <Link to="/app/library"><small>02</small><strong>Library</strong><span>{guest ? "Guests do not keep books." : "Favorites live here."}</span></Link>
        <Link to="/app/assistant"><small>03</small><strong>Assistant</strong><span>It asks before it saves.</span></Link>
      </div>
    </div>
  );
}

function Catalog({ summary }) {
  const count = summary?.book_count ?? 0;
  const target = summary?.target ?? 200;
  return (
    <div className="poster">
      <p className="kicker">Catalog</p>
      <h2>The shelf is set for {target}.</h2>
      <p className="whisper wide">One shelf. {count} of {target} public-domain books are on it. Search opens with the collection.</p>
      <div className="shelf" aria-hidden="true">
        {SPINES.map(([height, color], index) => (
          <i key={index} style={{ height, background: color }} />
        ))}
      </div>
    </div>
  );
}

function Library({ guest }) {
  return (
    <div className="poster">
      <p className="kicker">My Library</p>
      <h2>{guest ? "This visit keeps nothing." : "Nothing saved yet."}</h2>
      <p className="whisper wide">
        {guest
          ? "Create an account to keep favorites, and to let the assistant save a book after you confirm."
          : "Books you mark, and books you confirm for the assistant, stay with this account on the phone too."}
      </p>
      {guest && (
        <Link className="textlink" to="/register" onClick={() => clearSession()}>
          Create an account
        </Link>
      )}
    </div>
  );
}

function Assistant({ plan }) {
  return (
    <div className="poster">
      <p className="kicker">Assistant</p>
      <h2>The librarian stays in the room.</h2>
      <p className="whisper wide">{plan?.rule}</p>
      <ol className="ritual">
        {(plan?.tools || []).map((tool, index) => (
          <li key={tool.name}>
            <em>{String(index + 1).padStart(2, "0")}</em>
            <div>
              <strong>{tool.name}</strong>
              <span>{tool.purpose}</span>
            </div>
          </li>
        ))}
      </ol>
    </div>
  );
}

function Account({ session, onLogout }) {
  const guest = session.kind === "guest";
  const access = guest ? "Guest mode" : session.role === "admin" ? "Librarian" : "Member";
  return (
    <div className="poster">
      <p className="kicker">Account</p>
      <h2>{session.name}</h2>
      <dl className="identity">
        <div><dt>Access</dt><dd>{access}</dd></div>
        <div><dt>Email</dt><dd>{session.email || "None for a guest"}</dd></div>
        <div><dt>Downloads</dt><dd>{session.download_limit} per {session.limit_scope}</dd></div>
      </dl>
      <button className="primary slim" type="button" onClick={onLogout}>Log out</button>
    </div>
  );
}
