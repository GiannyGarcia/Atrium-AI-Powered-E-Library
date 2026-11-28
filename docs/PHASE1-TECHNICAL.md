# Atrium — Phase 1 technical notes

University of Batangas · IPT102 · Individual practical examination  
Phase 1 presentation: November 7, 2026

## 1. Overview

Atrium is one public-domain E-Library with two clients:

- an Android application
- a website

Both clients call one REST API. The API owns accounts, guest sessions, the book catalog, download counts, and the agent. A reader who signs in on the phone is the same reader on the website.

Phase 1 delivers the foundation: planning, the running skeleton, authentication, navigation, the database structure, and the agent design. It does not yet load the 200 books or call the model.

The collection will be public-domain books. The reference library site is an interface reference only. Atrium does not copy that site and does not redistribute copyrighted books.

## 2. Objectives and users

| User | What they can do in the finished system |
|---|---|
| Guest | Enter without an account. 5 downloads per session. |
| Registered member | Sign in on either client. 10 downloads per account. My Library and favorites sync. |
| Librarian | Website dashboard for the catalog and download analytics. The account exists now. The dashboard is Phase 2. |

Fixed rules already represented in the API:

- 200 unique books in one shared catalog
- guest limit 5, scoped to the session
- member limit 10, scoped to the account
- the API will enforce the limit when downloads start

## 3. Technology stack

| Layer | Choice | Why |
|---|---|---|
| Android | Kotlin, Jetpack Compose | Native UI and an installable APK |
| Website | React, Vite | Account, catalog, and admin screens as components |
| API | Python, FastAPI | One JSON API both clients can explain and call |
| Database now | SQLite file `atrium/api/atrium.db` | Same tables, no extra server, works in class |
| Database at deployment | PostgreSQL managed by Wasmer | Wasmer Edge apps are stateless, so the database cannot live inside the app process |
| Agent model | Gemini, called only by the API | The chat stays inside Atrium. The key never ships in the APK or the browser bundle |
| Host | Wasmer Edge | Required host for the website and the API. Deployment is Phase 3 |
| DevOps | Git, Docker, GitHub Actions | Docker and the pipeline are part of the final submission |

## 4. Architecture

```
Android app ──┐
              ├── JSON / REST ── FastAPI ── users, sessions, books, downloads
Website ──────┘                      │
                                     └── Gemini tools (Phase 2)
                                         search_books
                                         get_book
                                         compare_books
                                         recommend_books
                                         save_to_library  (only after the reader confirms)
```

Phase 1 path that already runs:

Reader → Android or website → `/api` → SQLite session row → JSON session back to the screen.

The website in development calls `/api` on the Vite server, which proxies to `http://127.0.0.1:8000`. The Android emulator calls `http://10.0.2.2:8000`.

## 5. Database

Defined in `api/schema.sql`.

| Table | Purpose |
|---|---|
| users | Member and librarian accounts. Passwords are PBKDF2-SHA256 hashes. |
| guest_sessions | One row per guest visit. Download counts attach here later. |
| sessions | Opaque bearer tokens for members and guests. Logout deletes the row. |
| books | Catalog. Empty until Phase 2. |
| favorites | Member bookmarks. |
| library_items | Books saved by the reader or by the agent after confirmation. |
| downloads | One row per authorized download. The limit check will count these rows. |

Seeded accounts, created on first startup if missing:

- `reader@atrium.library` / `Atrium2026` — member
- `librarian@atrium.library` / `Atrium2026` — admin

## 6. API

| Method | Path | Auth | Result |
|---|---|---|---|
| GET | `/api/health` | No | Service is up, phase 1 |
| POST | `/api/auth/register` | No | Creates a member and a session |
| POST | `/api/auth/login` | No | Checks email and password |
| POST | `/api/auth/guest` | No | Opens a guest session, limit 5 |
| POST | `/api/auth/logout` | Yes | Deletes the session |
| GET | `/api/me` | Yes | Name, role, limit, remaining downloads |
| GET | `/api/catalog/summary` | Yes | Book count and the target of 200 |
| GET | `/api/agent/plan` | Yes | The five tools and the confirmation rule |

Interactive contract while the API is running: http://127.0.0.1:8000/docs

Passwords shorter than 8 characters are rejected. Duplicate emails are rejected. A wrong password does not reveal which field failed.

Logout is real: after the token is deleted, `/api/me` returns 401. The website also clears its saved token. A guest token is kept in `sessionStorage`, so closing the tab ends the browser side of that guest visit.

## 7. Clients

Website routes:

- `/login` — sign in, guest entry, demo account
- `/register` — create a member account
- `/app/home` — limits and catalog progress
- `/app/catalog` — empty shelf, shared with Android
- `/app/library` — empty until a member can save books
- `/app/assistant` — the plan from `/api/agent/plan`
- `/app/account` — identity and logout

Android (`ph.edu.ub.atrium`) repeats those flows in Jetpack Compose: sign in, register, guest, bottom navigation, and logout. The API address is editable on the sign-in screen so a device on the same network can reach the laptop.

Cleartext HTTP is enabled only so this local prototype can reach a laptop server. The Wasmer deployment will be HTTPS.

## 8. Agent design

The assistant screen is inside the app. It is not a link to Gemini or another chatbot.

When the model is connected, a request such as “find a short mystery, compare the top two, and save one” must:

1. call `search_books` on the Atrium catalog
2. call `compare_books` or `get_book` on those rows
3. ask the reader to confirm
4. call `save_to_library` only after that confirmation

Phase 1 stores this contract on the API and renders it in both clients. No model key is required yet.

## 9. Tests already run

From `atrium/api`:

```powershell
python -m pytest -q
```

The suite covers health, registration, login, logout, rejected passwords, duplicate email, guest limits, the catalog target, the five tool names, and locked catalog access.

Browser check for the presentation: registration screen, sign-in screen, guest dashboard, and member dashboard, all against this API.

## 10. What Phase 2 adds

November 21, 2026:

- 200 public-domain book records in the shared table
- search, filter, and book details on both clients
- librarian book management on the website
- download rows beginning to record activity
- the agent executing tools against real catalog rows

## 11. Known limits of this phase

- The catalog count is 0. The target of 200 is visible, the books are not loaded.
- Download limits are defined and returned. They are not yet blocking a file response, because there are no files.
- Gemini is not called.
- The website is local. Wasmer, Docker, and GitHub Actions are scheduled before the final examination.
- Publish the GitHub remote before the November 7 submission.
