import { useEffect, useState } from "react";
import { Link, NavLink, useNavigate, useParams } from "react-router-dom";
import { api, clearSession, downloadFile } from "../api";

const NAV = [
  ["home", "Home"],
  ["catalog", "Catalog"],
  ["library", "Library"],
  ["assistant", "Assistant"],
  ["account", "Account"],
  ["about", "About"],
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
  const [session, setSession] = useState(null);
  const [summary, setSummary] = useState(null);
  const [plan, setPlan] = useState(null);
  const [error, setError] = useState("");

  const links = session?.role === "admin"
    ? [...NAV.slice(0, 4), ["desk", "Desk"], ...NAV.slice(4)]
    : NAV;
  const active = links.some(([id]) => id === section) ? section : "home";

  async function refresh() {
    const [me, catalog, agent] = await Promise.all([
      api("/api/me"),
      api("/api/catalog/summary"),
      api("/api/agent/plan"),
    ]);
    setSession(me);
    setSummary(catalog);
    setPlan(agent);
    return me;
  }

  useEffect(() => {
    let ignore = false;
    refresh()
      .catch((err) => {
        if (ignore) return;
        if (err.status === 401) {
          clearSession();
          navigate("/login", { replace: true });
          return;
        }
        setError(err.message);
      });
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
          {links.map(([id, label]) => (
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
        {session && active === "catalog" && <Catalog session={session} onChanged={refresh} />}
        {session && active === "library" && <Library guest={guest} />}
        {session && active === "assistant" && <Assistant plan={plan} guest={guest} />}
        {session && active === "desk" && <Desk onChanged={refresh} />}
        {session && active === "account" && <Account session={session} onLogout={logout} />}
        {session && active === "about" && <About />}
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
          <strong className="word">Open</strong>
          <figcaption>the shelf is ready</figcaption>
        </figure>
      </div>
      <div className="doors">
        <Link to="/app/catalog"><small>01</small><strong>Catalog</strong><span>Search the shared shelf.</span></Link>
        <Link to="/app/library"><small>02</small><strong>Library</strong><span>{guest ? "Guests do not keep books." : "Saved books and favorites."}</span></Link>
        <Link to="/app/assistant"><small>03</small><strong>Assistant</strong><span>It asks before it saves.</span></Link>
      </div>
    </div>
  );
}

function Catalog({ session, onChanged }) {
  const guest = session.kind === "guest";
  const [query, setQuery] = useState("");
  const [category, setCategory] = useState("");
  const [categories, setCategories] = useState([]);
  const [books, setBooks] = useState([]);
  const [selected, setSelected] = useState(null);
  const [notice, setNotice] = useState("");
  const [error, setError] = useState("");

  async function load(nextQuery = query, nextCategory = category) {
    const data = await api(`/api/books?q=${encodeURIComponent(nextQuery)}&category=${encodeURIComponent(nextCategory)}`);
    setBooks(data.books);
    setCategories(data.categories);
  }

  useEffect(() => {
    load().catch((err) => setError(err.message));
  }, []);

  async function openBook(book) {
    setNotice("");
    setError("");
    try {
      setSelected(await api(`/api/books/${book.id}`));
    } catch (err) {
      setError(err.message);
    }
  }

  async function download(book) {
    setNotice("");
    setError("");
    try {
      await downloadFile(`/api/books/${book.id}/file`, `${book.title}.txt`);
      await onChanged();
      setNotice("Downloaded. The number left has been updated.");
    } catch (err) {
      setError(err.message);
    }
  }

  async function keep(path, book) {
    setNotice("");
    setError("");
    try {
      await api(path, { method: "POST", body: JSON.stringify({ book_id: book.id }) });
      setNotice(path.includes("favorites") ? "Saved to favorites." : "Saved to your library.");
    } catch (err) {
      setError(err.message);
    }
  }

  return (
    <div className="poster">
      <p className="kicker">Catalog</p>
      <h2>The shared shelf.</h2>
      <form className="filters" onSubmit={(event) => { event.preventDefault(); load().catch((err) => setError(err.message)); }}>
        <input value={query} onChange={(event) => setQuery(event.target.value)} placeholder="Title or author" />
        <select value={category} onChange={(event) => { const next = event.target.value; setCategory(next); load(query, next).catch((err) => setError(err.message)); }}>
          <option value="">Every category</option>
          {categories.map((item) => <option key={item}>{item}</option>)}
        </select>
        <button className="primary slim" type="submit">Search</button>
      </form>
      {error && <p className="error">{error}</p>}
      {notice && <p className="notice">{notice}</p>}
      <p className="whisper">{books.length === 1 ? "1 book" : `${books.length} books`}</p>
      <div className="split">
        <ul className="books index">
          {books.map((book) => (
            <li key={book.id}>
              <button type="button" onClick={() => openBook(book)}>
                <strong>{book.title}</strong>
                <span>{book.author}</span>
                <em>{book.category}</em>
              </button>
            </li>
          ))}
          {!books.length && <li className="empty">No books match that search.</li>}
        </ul>
        {selected && (
          <article className="detail">
            <p className="kicker">{selected.category}</p>
            <h3>{selected.title}</h3>
            <p>{selected.author}</p>
            <p className="whisper">{selected.description}</p>
            <div className="actions">
              <button className="primary slim" type="button" onClick={() => download(selected)}>Download</button>
              {!guest && <button className="secondary slim" type="button" onClick={() => keep("/api/library", selected)}>Save</button>}
              {!guest && <button className="secondary slim" type="button" onClick={() => keep("/api/favorites", selected)}>Favorite</button>}
            </div>
          </article>
        )}
      </div>
    </div>
  );
}

function Library({ guest }) {
  const [saved, setSaved] = useState([]);
  const [favorites, setFavorites] = useState([]);
  const [error, setError] = useState("");

  useEffect(() => {
    if (guest) return;
    Promise.all([api("/api/library"), api("/api/favorites")])
      .then(([library, marks]) => {
        setSaved(library.books);
        setFavorites(marks.books);
      })
      .catch((err) => setError(err.message));
  }, [guest]);

  if (guest) {
    return (
      <div className="poster">
        <p className="kicker">My Library</p>
        <h2>This visit keeps nothing.</h2>
        <p className="whisper wide">Create an account to keep favorites, and to let the assistant save a book after you confirm.</p>
        <Link className="textlink" to="/register" onClick={() => clearSession()}>Create an account</Link>
      </div>
    );
  }

  return (
    <div className="poster">
      <p className="kicker">My Library</p>
      <h2>{saved.length ? "Saved with this account." : "Nothing saved yet."}</h2>
      {error && <p className="error">{error}</p>}
      <BookGroup label="Library" books={saved} />
      <BookGroup label="Favorites" books={favorites} />
    </div>
  );
}

function BookGroup({ label, books }) {
  return (
    <section className="group">
      <h3>{label}</h3>
      {books.length ? (
        <ul className="books plain">
          {books.map((book) => (
            <li key={book.id}><strong>{book.title}</strong><span>{book.author}</span></li>
          ))}
        </ul>
      ) : <p className="whisper">None yet.</p>}
    </section>
  );
}

function Assistant({ plan, guest }) {
  const [message, setMessage] = useState("");
  const [turns, setTurns] = useState([]);
  const [books, setBooks] = useState([]);
  const [pending, setPending] = useState(null);
  const [notice, setNotice] = useState("");
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);

  async function ask(event) {
    event.preventDefault();
    const text = message.trim();
    if (!text || busy) return;
    setError("");
    setNotice("");
    setPending(null);
    setBusy(true);
    try {
      const data = await api("/api/agent/ask", {
        method: "POST",
        body: JSON.stringify({ message: text, history: turns }),
      });
      setTurns((current) => [...current, { role: "user", text }, { role: "assistant", text: data.reply }]);
      setBooks(data.books || []);
      setPending(data.pending_save || null);
      setMessage("");
    } catch (err) {
      setError(err.message);
    } finally {
      setBusy(false);
    }
  }

  async function save() {
    if (!pending) return;
    setError("");
    try {
      await api("/api/agent/save", {
        method: "POST",
        body: JSON.stringify({ book_id: pending.id, confirmed: true }),
      });
      setPending(null);
      setNotice("Saved to your library.");
    } catch (err) {
      setError(err.message);
    }
  }

  return (
    <div className="poster">
      <p className="kicker">Assistant</p>
      <h2>The librarian stays in the room.</h2>
      <p className="whisper wide">{plan?.rule}</p>
      <div className="thread">
        {turns.map((turn, index) => (
          <p key={index} className={turn.role === "user" ? "turn mine" : "turn"}>
            {turn.text}
          </p>
        ))}
      </div>
      <form className="filters" onSubmit={ask}>
        <input value={message} onChange={(event) => setMessage(event.target.value)} placeholder="Ask about a book on this shelf" />
        <button className="primary slim" type="submit" disabled={busy}>{busy ? "Checking the shelf" : "Ask"}</button>
      </form>
      {error && <p className="error">{error}</p>}
      {notice && <p className="notice">{notice}</p>}
      <ul className="books">
        {books.map((book) => (
          <li key={book.id}>
            <strong>{book.title}</strong>
            <span>{book.author}</span>
          </li>
        ))}
      </ul>
      {!guest && pending && (
        <div className="confirm">
          <p>Save {pending.title} to your library?</p>
          <div className="actions">
            <button className="primary slim" type="button" onClick={save}>Yes, save it</button>
            <button className="secondary slim" type="button" onClick={() => setPending(null)}>Not now</button>
          </div>
        </div>
      )}
    </div>
  );
}

function Desk({ onChanged }) {
  const empty = { title: "", author: "", category: "Novel", description: "", published_year: "" };
  const [form, setForm] = useState(empty);
  const [editing, setEditing] = useState(null);
  const [books, setBooks] = useState([]);
  const [finder, setFinder] = useState("");
  const [notice, setNotice] = useState("");
  const [error, setError] = useState("");
  const [record, setRecord] = useState(null);
  const shown = books.filter((book) => `${book.title} ${book.author}`.toLowerCase().includes(finder.trim().toLowerCase())).slice(0, 8);

  async function load() {
    const [data, stats] = await Promise.all([api("/api/books?q="), api("/api/admin/stats")]);
    setBooks(data.books);
    setRecord(stats);
  }

  useEffect(() => {
    load().catch((err) => setError(err.message));
  }, []);

  function update(field, value) {
    setForm((current) => ({ ...current, [field]: value }));
  }

  async function submit(event) {
    event.preventDefault();
    setError("");
    setNotice("");
    const body = {
      title: form.title,
      author: form.author,
      category: form.category,
      description: form.description,
      published_year: form.published_year ? Number(form.published_year) : null,
    };
    try {
      if (editing) {
        await api(`/api/admin/books/${editing}`, { method: "PUT", body: JSON.stringify(body) });
        setNotice("Book updated.");
      } else {
        await api("/api/admin/books", { method: "POST", body: JSON.stringify(body) });
        setNotice("Book added.");
      }
      setForm(empty);
      setEditing(null);
      await load();
      await onChanged();
    } catch (err) {
      setError(err.message);
    }
  }

  return (
    <div className="poster">
      <p className="kicker">Librarian desk</p>
      <h2>{editing ? "Correct a book." : "Add a book."}</h2>
      {record && (
        <div className="record">
          <div><strong>{record.books}</strong><span>books</span></div>
          <div><strong>{record.members}</strong><span>members</span></div>
          <div><strong>{record.downloads}</strong><span>downloads</span></div>
          <div className="wide">
            <span>Most taken</span>
            {record.top_books.length ? (
              <ul>
                {record.top_books.map((book) => (
                  <li key={book.title}>{book.title} · {book.downloads}</li>
                ))}
              </ul>
            ) : <p>No downloads yet.</p>}
          </div>
        </div>
      )}
      <form className="desk" onSubmit={submit}>
        <input value={form.title} onChange={(event) => update("title", event.target.value)} placeholder="Title" required />
        <input value={form.author} onChange={(event) => update("author", event.target.value)} placeholder="Author" required />
        <input value={form.category} onChange={(event) => update("category", event.target.value)} placeholder="Category" required />
        <input value={form.published_year} onChange={(event) => update("published_year", event.target.value)} placeholder="Year" />
        <textarea value={form.description} onChange={(event) => update("description", event.target.value)} placeholder="Short description" />
        <button className="primary slim" type="submit">{editing ? "Save changes" : "Add to the shelf"}</button>
      </form>
      {error && <p className="error">{error}</p>}
      {notice && <p className="notice">{notice}</p>}
      <input className="finder" value={finder} onChange={(event) => setFinder(event.target.value)} placeholder="Find a book to correct" />
      <ul className="books">
        {shown.map((book) => (
          <li key={book.id}>
            <button type="button" onClick={() => { setEditing(book.id); setForm({ title: book.title, author: book.author, category: book.category, description: book.description || "", published_year: book.published_year || "" }); }}>
              <strong>{book.title}</strong>
              <span>{book.author}</span>
            </button>
          </li>
        ))}
      </ul>
      {!shown.length && <p className="whisper">No book matches that search.</p>}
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
        <div><dt>Downloads</dt><dd>{session.downloads_remaining} left of {session.download_limit}</dd></div>
      </dl>
      <button className="primary slim" type="button" onClick={onLogout}>Log out</button>
    </div>
  );
}

function About() {
  return (
    <div className="poster about">
      <p className="kicker">About</p>
      <h2>Why Atrium</h2>
      <p>An atrium is the open hall in the middle of a building, the room the other rooms open into. The name comes from that. Atrium is one library with two doors, the phone and the website, and both doors open into the same accounts and the same shelf.</p>
      <p>Its purpose is a public reading room. A guest may take 5 books in one visit. A member may take 10 on the account. The assistant stands inside the hall and uses this shelf, and it asks before it saves a book.</p>
    </div>
  );
}
