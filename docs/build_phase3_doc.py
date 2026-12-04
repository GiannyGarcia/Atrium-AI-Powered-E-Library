"""Build the Phase 3 documentation in the same format as Phase 1."""

import sys
from pathlib import Path

from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Inches, RGBColor
from PIL import Image

sys.path.insert(0, str(Path(__file__).resolve().parent))
import build_phase1_doc as base

OUTPUT = base.ROOT.parent / "Atrium-Phase3-Documentation.docx"
WEB = base.ROOT / "docs" / "phase2-images"
PHONE = base.ROOT / "docs" / "phase2-phone"


def footer(section):
    footer_part = section.footer
    footer_part.is_linked_to_previous = False
    paragraph = footer_part.paragraphs[0]
    paragraph.alignment = WD_ALIGN_PARAGRAPH.CENTER
    base.add_text(paragraph, "Atrium  ·  IPT102  ·  Phase 3  ·  Page ", 10, color=RGBColor(0x5C, 0x56, 0x4C))
    field = OxmlElement("w:fldChar")
    field.set(qn("w:fldCharType"), "begin")
    instr = OxmlElement("w:instrText")
    instr.set(qn("xml:space"), "preserve")
    instr.text = " PAGE "
    end = OxmlElement("w:fldChar")
    end.set(qn("w:fldCharType"), "end")
    run = paragraph.add_run()
    base.set_run(run, 10, color=RGBColor(0x5C, 0x56, 0x4C))
    run._r.append(field)
    run._r.append(instr)
    run._r.append(end)


def picture(doc, folder, name, caption, width=5.6):
    path = folder / name
    if not path.exists():
        base.para(doc, caption)
        return
    with Image.open(path) as image:
        height = width * image.height / image.width
    if height > 6.2:
        width = width * 6.2 / height
    paragraph = doc.add_paragraph()
    paragraph.alignment = WD_ALIGN_PARAGRAPH.CENTER
    paragraph.add_run().add_picture(str(path), width=Inches(width))
    base.para(doc, caption, size=10, bold=True, center=True, space_after=12)


def build():
    doc = base.Document()
    section = doc.sections[0]
    section.top_margin = Inches(1)
    section.bottom_margin = Inches(0.9)
    section.left_margin = Inches(1)
    section.right_margin = Inches(1)
    section.different_first_page_header_footer = True
    footer(section)

    for _ in range(3):
        base.para(doc, "")
    base.para(doc, "University of Batangas", 14, True, True, 4)
    base.para(doc, "IPT102  ·  Final Practical Examination", 12, False, True, 18)
    base.para(doc, "Atrium", 36, True, True, 2, font="Georgia")
    base.para(doc, "AI-Powered E-Library", 18, False, True, 6, font="Georgia")
    base.para(doc, "Phase 3 Documentation", 16, True, True, 28)
    base.para(doc, "By:", 12, False, True, 2)
    base.para(doc, "Garcia, Gian Neilvin R.", 14, True, True, 18)
    base.para(doc, "December 2026", 12, False, True, 6)
    doc.add_page_break()

    base.heading(doc, "1. Purpose of the System")
    base.para(
        doc,
        "Atrium is one online library with two ways to open it: an Android application and a website. "
        "A person who registers on one can sign in on the other, because both use the same accounts and the same server. "
        "The shelf holds 200 public-domain books from Project Gutenberg.",
    )
    base.para(
        doc,
        "Phase 3 is the finished library. Both apps search, filter, open a record, and download the book text through one API. "
        "A guest may take 5 books in one visit. A member may take 10 on the account. "
        "The assistant stays inside Atrium. It searches this shelf, can compare and recommend, and it asks before it saves. "
        "Written replies come from Gemini, and only after the shelf tools have been used.",
    )
    base.subhead(doc, "1.1 Design Goals")
    base.numbers(
        doc,
        [
            "One library. The phone and the website are two doors into the same shelf.",
            "Shared accounts. Register, login, logout, and guest mode go through one API.",
            "Clear limits. A guest may take 5 books in that visit. A member may take 10 books on the account.",
            "The real text. A download sends the public-domain book, not only a catalog card.",
            "An assistant that stays inside Atrium. It uses this shelf, and it asks before it saves.",
        ],
    )

    base.heading(doc, "2. System Overview")
    base.para(doc, "Three kinds of users can enter the system.")
    base.table(
        doc,
        ["User", "What Phase 3 allows"],
        [
            ["Guest", "No account. Search, filter, and download up to 5 books for that visit. Nothing is saved."],
            ["Member", "Signs in. Downloads up to 10 books on the account. Keeps a library and favorites."],
            ["Admin", "Signs in on the website. Uses the desk to add or correct a book, and sees the shelf record."],
        ],
    )
    base.subhead(doc, "2.1 Technical Architecture")
    base.table(
        doc,
        ["Part", "Technology", "Why it was chosen"],
        [
            ["Android", "Kotlin, Jetpack Compose", "Builds the installable phone app."],
            ["Website", "React and Vite", "Builds the pages opened in a browser."],
            ["Frontend", "Responsive layout", "The site can be used on a laptop or a smaller screen."],
            ["Backend", "Python, FastAPI", "One API for both the phone and the website."],
            ["Database now", "SQLite", "Stores users, sessions, books, and downloads on this computer."],
            ["Database online", "PostgreSQL on Wasmer", "Wasmer injects DB_HOST and the other database settings. The API uses them when they are present."],
            ["AI model", "Gemini", "The assistant stays in the app. The API calls Gemini. The key stays on the server."],
            ["Development tools", "Git, Docker, GitHub Actions", "Git holds the source. Docker packages the API. GitHub Actions runs the tests."],
            ["Host", "Wasmer", "app.yaml names the app atrium and asks Wasmer for PostgreSQL."],
        ],
    )

    base.heading(doc, "3. Conceptual Framework: Embedded Assistant")
    base.para(
        doc,
        "The assistant is part of Atrium. It is not a link to Gemini, ChatGPT, or another website. "
        "A question goes to the API. The API calls Gemini with five tools: search, open, compare, recommend, and save. "
        "Save does not write anything until the reader confirms.",
    )
    base.subhead(doc, "3.1 Planned Assistant Workflow")
    base.para(doc, "A request to find a book and save it follows this order:")
    base.numbers(
        doc,
        [
            "Search the Atrium catalog. The API returns titles that are actually on the shelf.",
            "Open, compare, or recommend from those records. That is the second shelf call.",
            "Ask the reader before saving a book.",
            "Save the book only after the reader says yes.",
        ],
    )
    base.para(doc, "The five actions stored by the API are:")
    base.bullets(
        doc,
        [
            "search_books — find books by title, author, or category.",
            "get_book — open one catalog record, with a short passage when the text is on disk.",
            "compare_books — place two or three real records side by side.",
            "recommend_books — suggest other books that are already on the shelf.",
            "save_to_library — ask to save a book. The row is written only after confirmation.",
        ],
    )
    base.para(
        doc,
        "A follow-up question sends the earlier turns with the new question, so the assistant can stay on the same books. "
        "The Gemini key is read from GEMINI_API_KEY on the server. It is not stored in the phone app or in the website code.",
    )

    base.heading(doc, "4. Implementation Details")
    base.subhead(doc, "4.1 What Is Running in Phase 3")
    base.bullets(
        doc,
        [
            "Android app with Home, Catalog, Library, Assistant, Account, and About.",
            "Website with the same menu. The librarian also has the desk.",
            "One FastAPI server used by both apps. The built website is served by that same server.",
            "SQLite on this computer, with 200 book records. PostgreSQL is used when Wasmer supplies the database settings.",
            "Counted downloads. A guest stops at 5. A member stops at 10.",
            "A download sends the Gutenberg text. The file is fetched from a public mirror and kept on disk.",
            "Assistant that searches, opens, compares, recommends, and saves only after confirmation.",
            "Librarian record: book count, member count, download count, and the most-taken titles.",
        ],
    )
    base.para(doc, "The save check in api/app.py is the line that keeps a book off the shelf until the reader agrees:")
    base.para(doc, 'if not body.confirmed:', font="Consolas", size=11)
    base.para(doc, '    raise HTTPException(status_code=409, detail="Confirm before saving this book.")', font="Consolas", size=11)

    base.subhead(doc, "4.2 Accounts and Sessions")
    base.para(
        doc,
        "Registration asks for a name, an email, and a password of at least 8 characters. "
        "The same email cannot be registered twice. The password is stored as a PBKDF2-SHA256 hash, not as plain text. "
        "A successful register or login creates a session token. Logout deletes that token, so the old sign-in stops working.",
    )
    base.para(
        doc,
        "Guest mode does not create a member account. It opens a visit with a limit of 5 downloads. "
        "A member account keeps a limit of 10. The website keeps a member signed in after a refresh. "
        "A guest visit ends when that browser session ends.",
    )
    base.para(doc, "Ready accounts for the demonstration:")
    base.bullets(
        doc,
        [
            "Member: reader@atrium.library / Atrium2026",
            "Admin: librarian@atrium.library / Atrium2026",
        ],
    )

    base.subhead(doc, "4.3 Database Structure")
    base.para(doc, "The tables are defined in api/schema.sql. The PostgreSQL copy is api/schema_pg.sql.")
    base.table(
        doc,
        ["Table", "Purpose"],
        [
            ["users", "Member and admin accounts, including the password hash."],
            ["guest_sessions", "One row for each guest visit."],
            ["sessions", "Sign-in tokens. Logout deletes the row."],
            ["books", "The shared catalog. 200 Project Gutenberg records are loaded."],
            ["favorites", "Books a member marks as favorites."],
            ["library_items", "Books saved by the reader, or by the assistant after confirmation."],
            ["downloads", "One row for each counted download. The API stops a guest at 5 and a member at 10."],
        ],
    )

    base.subhead(doc, "4.4 API Endpoints")
    base.table(
        doc,
        ["Method", "Path", "Result"],
        [
            ["GET", "/api/health", "Reports that the API is running."],
            ["POST", "/api/auth/register", "Creates a member and a session."],
            ["POST", "/api/auth/login", "Checks the email and password."],
            ["POST", "/api/auth/guest", "Opens a guest visit with a limit of 5."],
            ["POST", "/api/auth/logout", "Deletes the current session."],
            ["GET", "/api/me", "Returns the signed-in person and the downloads left."],
            ["GET", "/api/catalog/summary", "Returns the book count. The loaded shelf is 200."],
            ["GET", "/api/books", "Searches by title, author, and category."],
            ["GET", "/api/books/{id}", "Returns one book."],
            ["GET", "/api/books/{id}/file", "Counts the download, then sends the book text."],
            ["GET", "/api/library", "Returns the member's saved books."],
            ["POST", "/api/library", "Saves a book for a member."],
            ["GET", "/api/favorites", "Returns the member's favorites."],
            ["POST", "/api/favorites", "Marks a favorite for a member."],
            ["POST", "/api/admin/books", "A librarian adds a book."],
            ["PUT", "/api/admin/books/{id}", "A librarian corrects a book."],
            ["GET", "/api/admin/stats", "The librarian's shelf record."],
            ["POST", "/api/agent/search", "The assistant searches the shelf."],
            ["POST", "/api/agent/book", "The assistant opens one book."],
            ["POST", "/api/agent/compare", "The assistant compares two or three records."],
            ["POST", "/api/agent/recommend", "The assistant suggests books on this shelf."],
            ["POST", "/api/agent/ask", "Sends the question to Gemini, which must use the shelf tools."],
            ["POST", "/api/agent/save", "Saves a book only when confirmed is true."],
            ["GET", "/api/agent/plan", "Returns the five assistant actions and the confirm-before-save rule."],
        ],
    )

    base.heading(doc, "5. System Architecture and Information Flow")
    base.subhead(doc, "5.1 High-Level Model")
    base.para(doc, "Android app  →  REST API  →  SQLite or PostgreSQL", font="Consolas", size=11)
    base.para(doc, "Website      →  REST API  →  SQLite or PostgreSQL", font="Consolas", size=11)
    base.para(doc, "REST API     →  shelf search, compare, recommend, and confirmed save", font="Consolas", size=11)
    base.para(doc, "REST API     →  Gemini, using only those shelf results", font="Consolas", size=11)
    base.para(
        doc,
        "The phone and the website talk only to the API. They do not open the database, and they do not call Gemini themselves. "
        "The built website is served from the same API, so the pages and /api share one address.",
    )
    base.subhead(doc, "5.2 Sign-in Sequence")
    base.numbers(
        doc,
        [
            "The reader opens the Android app or the website.",
            "The screen sends the email and password, or a guest request, to the API.",
            "The API checks the account, or creates a guest visit, and writes a session.",
            "The API returns the token and the download limit.",
            "The screen opens Home, Catalog, Library, Assistant, or Account.",
            "Logout asks the API to delete the session.",
        ],
    )
    base.subhead(doc, "5.3 What Stays Separate")
    base.bullets(
        doc,
        [
            "The two apps share the API. They do not keep separate account lists or separate shelves.",
            "A category filter on either app calls the same search. Poetry on the phone is Poetry on the website.",
            "The assistant is inside both apps. It is not a button that leaves Atrium.",
            "Every download goes through the API, so the limit cannot be skipped.",
            "The Gemini key stays on the server. It is not written into the APK or the website bundle.",
        ],
    )

    base.heading(doc, "6. Setup and Navigation")
    base.subhead(doc, "6.1 Run the API")
    base.para(doc, "From the api folder:")
    base.para(doc, "python -m uvicorn app:app --port 8000", font="Consolas", size=11)
    base.para(doc, "Start Atrium.bat keeps the API and the website running while Windows is signed in.")
    base.subhead(doc, "6.2 Run the Website")
    base.para(doc, "From the web folder:")
    base.para(doc, "npm install", font="Consolas", size=11)
    base.para(doc, "npm run dev", font="Consolas", size=11)
    base.para(
        doc,
        "Open http://localhost:5173. The same site also opens at http://127.0.0.1:5173. "
        "After npm run build, the API serves that build at http://127.0.0.1:8000.",
    )
    base.subhead(doc, "6.3 Android")
    base.para(
        doc,
        "Open the android folder in Android Studio, or build with gradlew assembleDebug. "
        "The install file for this phase is Atrium-Phase3.apk. "
        "The emulator reaches the API at http://10.0.2.2:8000. "
        "A phone on the same network can use the computer's address instead.",
    )
    base.subhead(doc, "6.4 Website Routes")
    base.bullets(
        doc,
        [
            "/login — sign in or continue as guest.",
            "/register — create a member account.",
            "/app/home — greeting, book count, and downloads left.",
            "/app/catalog — search the 200 books, filter by category, and open one.",
            "/app/library — saved books and favorites for a member.",
            "/app/assistant — ask about the shelf. The reply uses Gemini after the shelf tools run.",
            "/app/desk — librarian only. Shelf record, add a book, or correct one.",
            "/app/account — access, email, downloads left, and logout.",
            "/app/about — where the name Atrium comes from.",
        ],
    )
    base.para(doc, "Docker, from the project folder:")
    base.para(doc, "docker compose up --build", font="Consolas", size=11)
    base.para(doc, "Wasmer, after signing in:")
    base.para(doc, "wasmer deploy", font="Consolas", size=11)
    base.para(doc, "The published website is https://atrium.wasmer.app. The phone uses that same address.")

    base.heading(doc, "7. Documentation Screenshots")
    base.para(doc, "These screens are from the working website and from the Android app.")
    picture(doc, WEB, "member.png", "Figure 1. Member home. The account allows 10 downloads.")
    picture(doc, WEB, "catalog.png", "Figure 2. Catalog page. Search and category sit above the shelf.")
    picture(doc, WEB, "filter.png", "Figure 3. The shelf after Poetry is chosen.")
    picture(doc, WEB, "desk.png", "Figure 4. Librarian desk. Add or correct a book.")
    picture(doc, PHONE, "signin.png", "Figure 5. Android sign-in, with guest entry.", 2.35)
    picture(doc, PHONE, "home.png", "Figure 6. Android home for the signed-in member.", 2.35)
    picture(doc, PHONE, "filter.png", "Figure 7. Android catalog after Poetry is chosen.", 2.35)

    base.heading(doc, "8. Test Cases and Validation Log")
    base.para(doc, "The API tests were run with pytest. Result: 20 passed.")
    base.table(
        doc,
        ["No.", "Test", "Expected result", "Result"],
        [
            ["1", "Open /api/health", "The service reports that it is running.", "Pass"],
            ["2", "Register, log in, then log out", "The account opens, and the old token is rejected.", "Pass"],
            ["3", "Continue as guest", "The visit is marked guest, with a limit of 5.", "Pass"],
            ["4", "Search for Alice and filter by Poetry", "The title is found. Every Poetry result is Poetry.", "Pass"],
            ["5", "Download the same book six times as a guest", "Five succeed. The sixth is refused.", "Pass"],
            ["6", "A member saves a book and marks a favorite", "Both lists contain the book.", "Pass"],
            ["7", "Compare two shelf records", "Both titles come back.", "Pass"],
            ["8", "Recommend from a Poetry book", "The suggestions are other Poetry books.", "Pass"],
            ["9", "Ask without the Gemini key", "The request is refused. No reply is invented.", "Pass"],
            ["10", "Ask with the shelf tools", "Search runs, then the book is opened, then the reply is returned.", "Pass"],
            ["11", "Ask the assistant to save", "The book is not stored until the reader confirms.", "Pass"],
            ["12", "A member opens the shelf record", "The request is refused. The librarian receives the counts.", "Pass"],
        ],
    )
    base.para(
        doc,
        "The built website was opened in the browser at http://127.0.0.1:8000. "
        "Member sign-in reached Home and showed 200 books. The librarian desk showed the book count, the member count, the download count, and the most-taken titles.",
    )

    base.heading(doc, "9. Issues Encountered and Resolutions")
    base.bullets(
        doc,
        [
            "Issue 1: Project Gutenberg's own site returned 503 for the book files. Resolution: the texts are read from the public Waterloo mirror, then saved under api/texts.",
            "Issue 2: A catalog card is not the book. Resolution: the download sends the mirror text when it can be fetched, with the catalog card in front of it.",
            "Issue 3: The assistant must not invent a title. Resolution: Gemini is called with the shelf tools, and a question is refused when GEMINI_API_KEY is missing.",
            "Issue 4: Wasmer does not keep a database file inside the app. Resolution: app.yaml requests PostgreSQL. On this computer the API still uses SQLite.",
        ],
    )

    base.heading(doc, "10. Responsible AI Considerations")
    base.bullets(
        doc,
        [
            "The assistant uses the Atrium catalog. It does not invent a book that is not on the shelf.",
            "Gemini writes the reply only after the shelf tools return real records.",
            "Saving a book requires the reader to confirm first. A save without that answer is refused.",
            "Passwords are hashed. The database does not store the plain password.",
            "The books are public-domain works from Project Gutenberg.",
            "Account actions such as registration, login, and logout stay under the normal application, not under the assistant.",
            "The model key is an environment variable on the server. It is not committed.",
        ],
    )

    base.heading(doc, "11. Technical Reflection")
    base.para(
        doc,
        "The useful decision was to keep one API in front of the shelf. "
        "Search, category, downloads, saved books, and the assistant all go through that API, so the phone and the website cannot drift apart.",
    )
    base.para(
        doc,
        "Gemini is called from the server, not from the page. That keeps the key off the phone and lets the shelf tools run before a sentence is written. "
        "If the key is missing, the page says so. It does not fill in a fake reply.",
    )

    base.heading(doc, "12. Project File Structure")
    base.para(doc, "atrium/", font="Consolas", size=11)
    for line in [
        "├── api/",
        "│   ├── app.py",
        "│   ├── agent.py",
        "│   ├── db.py",
        "│   ├── schema.sql",
        "│   ├── schema_pg.sql",
        "│   ├── books_seed.json",
        "│   ├── fetch_texts.py",
        "│   ├── test_auth.py",
        "│   ├── test_catalog.py",
        "│   ├── test_phase3.py",
        "│   ├── requirements.txt",
        "│   └── Dockerfile",
        "├── web/",
        "│   ├── index.html",
        "│   ├── package.json",
        "│   └── src/",
        "├── android/",
        "│   └── app/src/main/",
        "├── .github/workflows/tests.yml",
        "├── app.py",
        "├── app.yaml",
        "├── docker-compose.yml",
        "└── requirements.txt",
    ]:
        base.para(doc, line, font="Consolas", size=11, space_after=0)
    base.para(doc, "")
    base.para(doc, "The important source files are:")
    base.bullets(
        doc,
        [
            "api/app.py — routes for accounts, the shelf, downloads, the desk, and the assistant.",
            "api/agent.py — the Gemini call and the five shelf tools.",
            "api/db.py — the shared tables, the download limit, and the book file.",
            "api/schema.sql and api/schema_pg.sql — the same tables for SQLite and PostgreSQL.",
            "web/src/pages/Dashboard.jsx — the website screens, including the assistant and the desk.",
            "android/app/src/main/java/ph/edu/ub/atrium/ui/AtriumApp.kt — the phone screens.",
            "app.yaml — the Wasmer app name and the PostgreSQL setting.",
        ],
    )

    base.heading(doc, "13. System Access")
    base.bullets(
        doc,
        [
            "GitHub: https://github.com/GiannyGarcia/Atrium-AI-Powered-E-Library",
            "Website: https://atrium.wasmer.app",
            "Website on this computer: http://127.0.0.1:8000",
            "Website during development: http://localhost:5173",
            "API health check: https://atrium.wasmer.app/api/health",
            "Wasmer app: https://wasmer.io/apps/giannygarcia/atrium",
            "Install file: Atrium-Phase3.apk",
            "Member demonstration account: reader@atrium.library / Atrium2026",
            "Admin demonstration account: librarian@atrium.library / Atrium2026",
            "Gemini: set GEMINI_API_KEY on the server. The key is not in the repository.",
        ],
    )
    base.para(
        doc,
        "The phone and the website use the same accounts, the same 200 books, and the same download limits. "
        "A book saved on one appears on the other because both read the same library table.",
    )

    doc.save(OUTPUT)
    print(OUTPUT)


if __name__ == "__main__":
    build()
