"""Build the Phase 1 documentation in the class format."""

from pathlib import Path

from docx import Document
from docx.enum.text import WD_ALIGN_PARAGRAPH, WD_LINE_SPACING
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Inches, Pt, RGBColor

ROOT = Path(__file__).resolve().parents[1]
IMAGES = ROOT / "docs" / "slide-images"
OUTPUT = ROOT.parent / "Atrium-Phase1-Documentation.docx"

INK = RGBColor(0x1C, 0x17, 0x12)


def shade(cell, color):
    tc_pr = cell._tc.get_or_add_tcPr()
    shd = OxmlElement("w:shd")
    shd.set(qn("w:fill"), color)
    shd.set(qn("w:val"), "clear")
    tc_pr.append(shd)


def set_run(run, size=12, bold=False, color=INK, font="Calibri"):
    run.font.name = font
    run._element.rPr.rFonts.set(qn("w:eastAsia"), font)
    run.font.size = Pt(size)
    run.bold = bold
    run.font.color.rgb = color


def add_text(paragraph, text, size=12, bold=False, color=INK, font="Calibri"):
    run = paragraph.add_run(text)
    set_run(run, size, bold, color, font)
    return run


def para(doc, text="", size=12, bold=False, center=False, space_after=8, space_before=0, font="Calibri"):
    paragraph = doc.add_paragraph()
    paragraph.alignment = WD_ALIGN_PARAGRAPH.CENTER if center else WD_ALIGN_PARAGRAPH.LEFT
    paragraph.paragraph_format.space_after = Pt(space_after)
    paragraph.paragraph_format.space_before = Pt(space_before)
    paragraph.paragraph_format.line_spacing_rule = WD_LINE_SPACING.SINGLE
    if text:
        add_text(paragraph, text, size, bold, font=font)
    return paragraph


def heading(doc, text):
    paragraph = para(doc, text, size=16, bold=True, space_before=14, space_after=8)
    return paragraph


def subhead(doc, text):
    return para(doc, text, size=13, bold=True, space_before=10, space_after=6)


def bullets(doc, items):
    for item in items:
        paragraph = doc.add_paragraph(style="List Bullet")
        paragraph.paragraph_format.space_after = Pt(3)
        add_text(paragraph, item, 12)


def numbers(doc, items):
    for index, item in enumerate(items, 1):
        para(doc, f"{index}. {item}", space_after=3)


def table(doc, headers, rows):
    grid = doc.add_table(rows=1, cols=len(headers))
    grid.style = "Table Grid"
    grid.autofit = True
    for index, header in enumerate(headers):
        cell = grid.rows[0].cells[index]
        cell.text = ""
        add_text(cell.paragraphs[0], header, 11, True, RGBColor(0xFF, 0xFF, 0xFF))
        shade(cell, "1E332C")
    for row in rows:
        cells = grid.add_row().cells
        for index, value in enumerate(row):
            cells[index].text = ""
            add_text(cells[index].paragraphs[0], value, 11)
    para(doc, "", space_after=6)
    return grid


def picture(doc, name, caption):
    path = IMAGES / name
    if not path.exists():
        para(doc, caption)
        return
    paragraph = doc.add_paragraph()
    paragraph.alignment = WD_ALIGN_PARAGRAPH.CENTER
    run = paragraph.add_run()
    run.add_picture(str(path), width=Inches(5.6))
    para(doc, caption, size=10, bold=True, center=True, space_after=12)


def footer(section):
    footer_part = section.footer
    footer_part.is_linked_to_previous = False
    paragraph = footer_part.paragraphs[0]
    paragraph.alignment = WD_ALIGN_PARAGRAPH.CENTER
    add_text(paragraph, "Atrium  ·  IPT102  ·  Phase 1  ·  Page ", 10, color=RGBColor(0x5C, 0x56, 0x4C))
    field = OxmlElement("w:fldChar")
    field.set(qn("w:fldCharType"), "begin")
    instr = OxmlElement("w:instrText")
    instr.set(qn("xml:space"), "preserve")
    instr.text = " PAGE "
    end = OxmlElement("w:fldChar")
    end.set(qn("w:fldCharType"), "end")
    run = paragraph.add_run()
    set_run(run, 10, color=RGBColor(0x5C, 0x56, 0x4C))
    run._r.append(field)
    run._r.append(instr)
    run._r.append(end)


def build():
    doc = Document()
    section = doc.sections[0]
    section.top_margin = Inches(1)
    section.bottom_margin = Inches(0.9)
    section.left_margin = Inches(1)
    section.right_margin = Inches(1)
    section.different_first_page_header_footer = True
    footer(section)

    for _ in range(3):
        para(doc, "")
    para(doc, "University of Batangas", 14, True, True, 4)
    para(doc, "IPT102  ·  Final Practical Examination", 12, False, True, 18)
    para(doc, "Atrium", 36, True, True, 2, font="Georgia")
    para(doc, "AI-Powered E-Library", 18, False, True, 6, font="Georgia")
    para(doc, "Phase 1 Documentation", 16, True, True, 28)
    para(doc, "By:", 12, False, True, 2)
    para(doc, "Garcia, Gian Neilvin R.", 14, True, True, 18)
    para(doc, "November 2026", 12, False, True, 6)
    doc.add_page_break()

    heading(doc, "1. Purpose of the System")
    para(
        doc,
        "Atrium is one online library with two ways to open it: an Android application and a website. "
        "A person who registers on one can sign in on the other, because both use the same accounts and the same server. "
        "The shelf holds 200 public-domain books from Project Gutenberg.",
    )
    para(
        doc,
        "Phase 1 covers the plan, the setup, the architecture, registration, login, guest access, logout, and the first screens. "
        "The same build now also holds the shelf, counted downloads, a member library, and an assistant that searches those books. "
        "Gemini does not write replies yet.",
    )
    subhead(doc, "1.1 Design Goals")
    numbers(
        doc,
        [
            "One library. The phone and the website are two doors into the same shelf.",
            "Shared accounts. Register, login, logout, and guest mode go through one API.",
            "Clear limits. A guest may take 5 books in that visit. A member may take 10 books on the account.",
            "An assistant that stays inside Atrium. It will not send the reader to another chatbot.",
            "Books the project is allowed to share. The 200 records come from Project Gutenberg.",
        ],
    )

    heading(doc, "2. System Overview")
    para(doc, "Three kinds of users can enter the system.")
    table(
        doc,
        ["User", "What Phase 1 allows"],
        [
            ["Guest", "No account. Enters for one visit and has a limit of 5 downloads."],
            ["Member", "Registers, logs in, and logs out. The account limit is 10 downloads."],
            ["Admin", "Signs in on the website and uses the desk to add or correct a book."],
        ],
    )
    subhead(doc, "2.1 Technical Architecture")
    table(
        doc,
        ["Part", "Technology", "Why it was chosen"],
        [
            ["Android", "Kotlin, Jetpack Compose", "Builds the installable phone app."],
            ["Website", "React and Vite", "Builds the pages opened in a browser."],
            ["Frontend", "Responsive layout", "The site can be used on a laptop or a smaller screen."],
            ["Backend", "Python, FastAPI", "One API for both the phone and the website."],
            ["Database now", "SQLite", "Stores users, sessions, books, and downloads on this computer."],
            ["Database later", "PostgreSQL on Wasmer", "Wasmer does not keep a database file inside the running app."],
            ["AI model", "Gemini", "The assistant stays in the app. Gemini replies are not connected yet."],
            ["Development tools", "Git, Docker, GitHub Actions", "Git is in use. Docker and GitHub Actions come later."],
            ["Host", "Wasmer", "The planned home for the website and the API. The prototype runs locally."],
        ],
    )

    heading(doc, "3. Conceptual Framework: Embedded Assistant")
    para(
        doc,
        "The assistant is part of Atrium. It is not a link to Gemini, ChatGPT, or another website. "
        "It can search the shelf, open a book, and save that book after the reader confirms. "
        "Compare, recommend, and written replies from Gemini are still ahead.",
    )
    subhead(doc, "3.1 Planned Assistant Workflow")
    para(doc, "A request to find a book and save it follows this order:")
    numbers(
        doc,
        [
            "Search the Atrium catalog.",
            "Open or compare the actual records that the search returned.",
            "Ask the reader before saving a book.",
            "Save the book only after the reader says yes.",
        ],
    )
    para(doc, "The five actions stored by the API are:")
    bullets(
        doc,
        [
            "search_books — find books by title, author, or category.",
            "get_book — open one catalog record.",
            "compare_books — compare two or more records.",
            "recommend_books — suggest books that are actually on the shelf.",
            "save_to_library — save a book only after confirmation.",
        ],
    )

    heading(doc, "4. Implementation Details")
    subhead(doc, "4.1 What Is Running in Phase 1")
    bullets(
        doc,
        [
            "Android app with the same menu as the website: Home, Catalog, Library, Assistant, Account, and About.",
            "Website with registration, login, guest entry, logout, and a librarian desk.",
            "One FastAPI server used by both apps.",
            "SQLite database with 200 book records.",
            "Assistant that searches the shelf, opens a book, and saves only after confirmation.",
        ],
    )
    para(doc, "A download is counted by the API. The file sent is a short catalog card with the Project Gutenberg link, not the full novel. Gemini is not called.")

    subhead(doc, "4.2 Accounts and Sessions")
    para(
        doc,
        "Registration asks for a name, an email, and a password of at least 8 characters. "
        "The same email cannot be registered twice. The password is stored as a PBKDF2-SHA256 hash, not as plain text. "
        "A successful register or login creates a session token. Logout deletes that token, so the old sign-in stops working.",
    )
    para(
        doc,
        "Guest mode does not create a member account. It opens a visit with a limit of 5 downloads. "
        "A member account keeps a limit of 10. The website keeps a member signed in after a refresh. "
        "A guest visit ends when that browser session ends.",
    )
    para(doc, "Ready accounts for the demonstration:")
    bullets(
        doc,
        [
            "Member: reader@atrium.library / Atrium2026",
            "Admin: librarian@atrium.library / Atrium2026",
        ],
    )

    subhead(doc, "4.3 Database Structure")
    para(doc, "The tables are defined in api/schema.sql.")
    table(
        doc,
        ["Table", "Purpose"],
        [
            ["users", "Member and admin accounts, including the password hash."],
            ["guest_sessions", "One row for each guest visit."],
            ["sessions", "Sign-in tokens. Logout deletes the row."],
            ["books", "The shared catalog. 200 Project Gutenberg records are loaded."],
            ["favorites", "Books a member marks as favorites."],
            ["library_items", "Books saved by the reader or, later, by the assistant after confirmation."],
            ["downloads", "One row for each counted download. The API stops a guest at 5 and a member at 10."],
        ],
    )

    subhead(doc, "4.4 API Endpoints")
    table(
        doc,
        ["Method", "Path", "Result"],
        [
            ["GET", "/api/health", "Reports that the Phase 1 API is running."],
            ["POST", "/api/auth/register", "Creates a member and a session."],
            ["POST", "/api/auth/login", "Checks the email and password."],
            ["POST", "/api/auth/guest", "Opens a guest visit with a limit of 5."],
            ["POST", "/api/auth/logout", "Deletes the current session."],
            ["GET", "/api/me", "Returns the signed-in person and the downloads left."],
            ["GET", "/api/catalog/summary", "Returns the book count. The loaded shelf is 200."],
            ["GET", "/api/books", "Searches by title, author, and category."],
            ["GET", "/api/books/{id}", "Returns one book."],
            ["GET", "/api/books/{id}/file", "Counts the download, then sends the catalog card."],
            ["GET", "/api/library", "Returns the member's saved books."],
            ["POST", "/api/library", "Saves a book for a member."],
            ["GET", "/api/favorites", "Returns the member's favorites."],
            ["POST", "/api/favorites", "Marks a favorite for a member."],
            ["POST", "/api/admin/books", "A librarian adds a book."],
            ["PUT", "/api/admin/books/{id}", "A librarian corrects a book."],
            ["POST", "/api/agent/search", "The assistant searches the shelf."],
            ["POST", "/api/agent/book", "The assistant opens one book."],
            ["POST", "/api/agent/save", "Saves a book only when confirmed is true."],
            ["GET", "/api/agent/plan", "Returns the five assistant actions and the confirm-before-save rule."],
        ],
    )

    heading(doc, "5. System Architecture and Information Flow")
    subhead(doc, "5.1 High-Level Model")
    para(doc, "Android app  →  REST API  →  SQLite database", font="Consolas", size=11)
    para(doc, "Website      →  REST API  →  SQLite database", font="Consolas", size=11)
    para(doc, "REST API     →  shelf search, open, and confirmed save", font="Consolas", size=11)
    para(doc, "REST API     →  Gemini replies   (not connected)", font="Consolas", size=11)
    para(
        doc,
        "The phone and the website talk only to the API. They do not open the database themselves. "
        "When replies are added, the API will call Gemini.",
    )
    subhead(doc, "5.2 Sign-in Sequence")
    numbers(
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
    subhead(doc, "5.3 What Stays Separate")
    bullets(
        doc,
        [
            "The two apps share the API. They do not keep separate account lists.",
            "The assistant plan is inside both apps. It is not a button that leaves Atrium.",
            "Every download goes through the API, so the limit cannot be skipped.",
        ],
    )

    heading(doc, "6. Setup and Navigation")
    subhead(doc, "6.1 Run the API")
    para(doc, "From the api folder:")
    para(doc, "python -m uvicorn app:app --reload --port 8000", font="Consolas", size=11)
    subhead(doc, "6.2 Run the Website")
    para(doc, "From the web folder:")
    para(doc, "npm install", font="Consolas", size=11)
    para(doc, "npm run dev", font="Consolas", size=11)
    para(doc, "Open http://localhost:5173. The same site also opens at http://127.0.0.1:5173. The API stays at http://127.0.0.1:8000, and the website forwards /api to that address. Start Atrium.bat keeps both running while Windows is signed in.")
    subhead(doc, "6.3 Android")
    para(
        doc,
        "Open the android folder in Android Studio, or build with gradlew assembleDebug. "
        "The debug APK is android/app/build/outputs/apk/debug/app-debug.apk. "
        "The emulator reaches the API at http://10.0.2.2:8000.",
    )
    subhead(doc, "6.4 Website Routes")
    bullets(
        doc,
        [
            "/login — sign in or continue as guest.",
            "/register — create a member account.",
            "/app/home — greeting, book count, and downloads left.",
            "/app/catalog — search the 200 books, filter by category, and open one.",
            "/app/library — saved books and favorites for a member.",
            "/app/assistant — search the shelf, open a book, and confirm a save.",
            "/app/desk — librarian only. Add or correct a book.",
            "/app/account — access, email, downloads left, and logout.",
            "/app/about — where the name Atrium comes from.",
        ],
    )

    heading(doc, "7. Documentation Screenshots")
    para(doc, "These screens are from the working website. The Android app follows the same flow.")
    picture(doc, "register.png", "Figure 1. Registration screen.")
    picture(doc, "login.png", "Figure 2. Login screen, with guest entry.")
    picture(doc, "guest.png", "Figure 3. Guest home. The visit allows 5 downloads.")
    picture(doc, "member.png", "Figure 4. Member home. The account allows 10 downloads.")
    picture(doc, "assistant.png", "Figure 5. Assistant page. The plan comes from the API.")
    picture(doc, "catalog.png", "Figure 6. Catalog page. Search and category sit above the shelf.")

    heading(doc, "8. Test Cases and Validation Log")
    para(doc, "The API tests were run with pytest. Result: 12 passed. The later six cover search, the guest download limit, library, favorites, the assistant save, and the librarian desk.")
    table(
        doc,
        ["No.", "Test", "Expected result", "Result"],
        [
            ["1", "Open /api/health", "The service reports Phase 1.", "Pass"],
            ["2", "Register a new member", "The account is created with a limit of 10.", "Pass"],
            ["3", "Log in with the correct password", "The member name and session are returned.", "Pass"],
            ["4", "Log out, then use the old token", "The token is rejected.", "Pass"],
            ["5", "Register with a short password", "The request is rejected.", "Pass"],
            ["6", "Register an email that already exists", "The request is rejected.", "Pass"],
            ["7", "Log in with the wrong password", "The request is rejected.", "Pass"],
            ["8", "Continue as guest", "The visit is marked guest, with a limit of 5.", "Pass"],
            ["9", "Open the catalog without signing in", "The request is rejected.", "Pass"],
            ["10", "Open the assistant plan while signed in", "The five tool names are returned.", "Pass"],
        ],
    )
    para(doc, "The registration, login, guest, and member screens were also opened in the browser against the running API.")

    heading(doc, "9. Issues Encountered and Resolutions")
    bullets(
        doc,
        [
            "Issue 1: The website did not open at http://127.0.0.1:5173. Cause: the development server was listening only on localhost. Resolution: the server now listens on both addresses.",
            "Issue 2: Wasmer will not keep a database file inside the app. Cause: the host does not store local files between requests. Resolution: use SQLite while developing, and PostgreSQL when the system is placed on Wasmer.",
            "Issue 3: A download limit on the screen alone could be skipped. Cause: a direct file link would not pass through the check. Resolution: the API writes a downloads row before it sends the file.",
            "Issue 4: A guest who chose Create an account was sent back to the guest home. Cause: the guest token was still saved. Resolution: that button clears the guest token before opening registration.",
        ],
    )

    heading(doc, "10. Responsible AI Considerations")
    bullets(
        doc,
        [
            "The assistant uses the Atrium catalog. It does not invent a book that is not on the shelf.",
            "Gemini is not writing replies, so the assistant cannot sound like it read a book it did not open.",
            "Saving a book will require the reader to confirm first.",
            "Passwords are hashed. The database does not store the plain password.",
            "The books must be public-domain works that the project is allowed to distribute.",
            "Account actions such as registration, login, and logout stay under the normal application, not under the assistant.",
        ],
    )

    heading(doc, "11. Technical Reflection")
    para(
        doc,
        "The useful decision was to build one API before filling the shelf. "
        "The phone and the website share a registration, a login, and a guest visit because neither one owns the accounts. "
        "The 200 books, the download rows, and the saved library all sit in that same database.",
    )
    para(
        doc,
        "The assistant can search and save. It still cannot compare two books or write a reply. "
        "That limit is deliberate: Gemini is part of the architecture, and it is not answering yet.",
    )

    heading(doc, "12. Project File Structure")
    para(doc, "atrium/", font="Consolas", size=11)
    for line in [
        "├── api/",
        "│   ├── app.py",
        "│   ├── db.py",
        "│   ├── schema.sql",
        "│   ├── books_seed.json",
        "│   ├── test_auth.py",
        "│   ├── test_catalog.py",
        "│   └── requirements.txt",
        "├── web/",
        "│   ├── index.html",
        "│   ├── package.json",
        "│   └── src/",
        "├── android/",
        "│   └── app/src/main/",
        "├── docs/",
        "├── scripts/",
        "├── README.md",
        "└── .gitignore",
    ]:
        para(doc, line, font="Consolas", size=11, space_after=0)
    para(doc, "")
    para(
        doc,
        "The GitHub repository for this phase contains the android, api, scripts, and web folders. "
        "Build folders, installed packages, and the local database file are not part of the upload.",
    )

    heading(doc, "13. System Access")
    bullets(
        doc,
        [
            "GitHub: https://github.com/GiannyGarcia/Atrium-AI-Powered-E-Library",
            "Commit: Atrium E-Library Phase 1 Commit",
            "Website, when the two local programs are running: http://localhost:5173",
            "API health check: http://127.0.0.1:8000/api/health",
            "Member demonstration account: reader@atrium.library / Atrium2026",
            "Admin demonstration account: librarian@atrium.library / Atrium2026",
        ],
    )
    para(
        doc,
        "What remains before December 5, 2026 is the category filter on the phone, compare and recommend, replies from Gemini, Docker, GitHub Actions, and the Wasmer host.",
    )

    doc.save(OUTPUT)
    print(OUTPUT)


if __name__ == "__main__":
    build()
