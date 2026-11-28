"""Build the Phase 2 documentation in the class format."""

import sys
from pathlib import Path

from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Inches, Pt, RGBColor

sys.path.insert(0, str(Path(__file__).resolve().parent))
import build_phase1_doc as base

OUTPUT = base.ROOT.parent / "Atrium-Phase2-Documentation.docx"
IMAGES = base.ROOT / "docs" / "phase2-images"


def footer(section):
    footer_part = section.footer
    footer_part.is_linked_to_previous = False
    paragraph = footer_part.paragraphs[0]
    paragraph.alignment = WD_ALIGN_PARAGRAPH.CENTER
    base.add_text(paragraph, "Atrium  ·  IPT102  ·  Phase 2  ·  Page ", 10, color=RGBColor(0x5C, 0x56, 0x4C))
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


def picture(name, caption):
    path = IMAGES / name
    if not path.exists():
        base.para(base_doc, caption)
        return
    paragraph = base_doc.add_paragraph()
    paragraph.alignment = WD_ALIGN_PARAGRAPH.CENTER
    paragraph.add_run().add_picture(str(path), width=Inches(5.8))
    base.para(base_doc, caption, size=10, bold=True, center=True, space_after=12)


base_doc = None


def build():
    global base_doc
    doc = base.Document()
    base_doc = doc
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
    base.para(doc, "Phase 2 Documentation", 16, True, True, 28)
    base.para(doc, "By:", 12, False, True, 2)
    base.para(doc, "Garcia, Gian Neilvin R.", 14, True, True, 18)
    base.para(doc, "November 2026", 12, False, True, 6)
    doc.add_page_break()

    base.heading(doc, "1. Purpose of This Phase")
    base.para(
        doc,
        "Phase 2 takes the shared accounts from Phase 1 and puts a real shelf behind them. "
        "The Android app and the website now search the same 200 books, open a record, and count a download through one API.",
    )
    base.para(
        doc,
        "A guest may take 5 books in one visit. A member may take 10 on the account. "
        "Saved books and favorites belong to the member, so both apps show the same lists. "
        "The assistant can search and open a book. It saves only after the reader says yes.",
    )

    base.heading(doc, "2. What This Phase Delivers")
    base.table(
        doc,
        ["Area", "What is working"],
        [
            ["Accounts", "Register, sign in, guest, and log out. One account on both apps."],
            ["Catalog", "200 public-domain records. Search by title or author. Filter by category."],
            ["Book detail", "Title, author, category, and a short description."],
            ["Downloads", "The API counts each file. A guest stops at 5. A member stops at 10."],
            ["Library", "A member can save a book and mark a favorite. A guest cannot."],
            ["Assistant", "Search, then open. Save only after confirmation. Two real calls on the shelf."],
            ["Librarian desk", "On the website only. Add a book or correct one."],
            ["About", "Two paragraphs on both apps: where the name comes from, and the download rules."],
        ],
    )

    base.heading(doc, "3. Users")
    base.table(
        doc,
        ["User", "What they can do"],
        [
            ["Guest", "Enter without an account. Search and download up to 5 books for that visit. Nothing is saved."],
            ["Member", "Sign in. Download up to 10 books on the account. Keep a library and favorites."],
            ["Librarian", "The member tools, plus the desk on the website."],
        ],
    )
    base.para(doc, "Demonstration accounts:")
    base.bullets(
        doc,
        [
            "Member: reader@atrium.library / Atrium2026",
            "Librarian: librarian@atrium.library / Atrium2026",
        ],
    )

    base.heading(doc, "4. Catalog, Search, and Filter")
    base.para(
        doc,
        "The books are public-domain records from Project Gutenberg. Each record stores a title, an author, a category, "
        "a short description, and the Gutenberg page for that book. The categories in use are Poetry, Drama, Children, "
        "Philosophy, History, Science, Essay, and Novel.",
    )
    base.para(
        doc,
        "On the website, the reader types a title or author, chooses a category, and the list updates. "
        "Choosing a category searches at once. The count above the list is the number of matches.",
    )
    base.para(
        doc,
        "On the phone, the same search sits under the title. The categories are chips in one row. "
        "All shows the whole shelf. A chosen chip keeps only that category. The count under the chips matches the website.",
    )

    base.heading(doc, "5. Downloads")
    base.para(
        doc,
        "A download is not a link that skips the server. The app asks the API for the file. "
        "The API writes a row in the downloads table, then sends the file. "
        "The sixth request in a guest visit is refused. The eleventh request on a member account is refused. "
        "Home shows the number left, and that number drops after a successful download.",
    )
    base.para(
        doc,
        "The file itself is a short catalog card: title, author, year, category, description, and the Gutenberg link. "
        "It is not the full novel. The full text is the remaining piece before the final presentation.",
    )

    base.heading(doc, "6. Library and Favorites")
    base.para(
        doc,
        "A member can save a book from its detail page, or mark it as a favorite. Both lists live in the database. "
        "Signing in on the phone shows the books saved on the website, and the other way around. "
        "A guest who tries to save is asked to create an account. That button clears the guest visit first, so the register screen stays open.",
    )

    base.heading(doc, "7. The Assistant")
    base.para(
        doc,
        "The assistant is inside Atrium. It is not a link to another chatbot. "
        "A question is handled as two calls, then a question back to the reader.",
    )
    base.numbers(
        doc,
        [
            "Search the shelf. The API returns real titles that match the words.",
            "Open one of those titles. The API returns that record.",
            "Ask before saving. The reader chooses Yes or Not now.",
            "Save only after Yes. The book is written to that member's library.",
        ],
    )
    base.para(
        doc,
        "Compare, recommend, and written replies are not part of this phase. Gemini is the model planned for those replies. It is not called yet.",
    )

    base.heading(doc, "8. Librarian Desk")
    base.para(
        doc,
        "The desk is a page on the website, shown only when the signed-in person is the librarian. "
        "The form adds a book, or loads an existing one so the title, author, category, or description can be corrected. "
        "A member who calls the same address is refused. The phone has no desk.",
    )

    base.heading(doc, "9. How the Two Apps Stay Together")
    base.para(doc, "Android app  →  REST API  →  SQLite", font="Consolas", size=11)
    base.para(doc, "Website      →  REST API  →  SQLite", font="Consolas", size=11)
    base.para(
        doc,
        "Neither app opens the database. The phone reaches the API on this computer at http://10.0.2.2:8000 when it runs in the emulator. "
        "The website is at http://localhost:5173 and forwards /api to http://127.0.0.1:8000.",
    )
    base.subhead(doc, "9.1 Routes Used in This Phase")
    base.table(
        doc,
        ["Method", "Path", "Result"],
        [
            ["GET", "/api/books", "Search by words and category."],
            ["GET", "/api/books/{id}", "One book."],
            ["GET", "/api/books/{id}/file", "Count the download and send the card."],
            ["GET", "/api/library", "The member's saved books."],
            ["POST", "/api/library", "Save a book for a member."],
            ["GET", "/api/favorites", "The member's favorites."],
            ["POST", "/api/favorites", "Mark a favorite."],
            ["POST", "/api/admin/books", "The librarian adds a book."],
            ["PUT", "/api/admin/books/{id}", "The librarian corrects a book."],
            ["POST", "/api/agent/search", "The assistant searches the shelf."],
            ["POST", "/api/agent/book", "The assistant opens one book."],
            ["POST", "/api/agent/save", "Save only when the reader has confirmed."],
        ],
    )

    base.heading(doc, "10. Screens")
    base.para(doc, "These are the working website. The phone follows the same path: sign in, catalog, filter, detail, download, library, and assistant.")
    picture("catalog.png", "Figure 1. The shared shelf, with search and category.")
    picture("filter.png", "Figure 2. The shelf after a category is chosen.")
    picture("assistant.png", "Figure 3. The assistant after a search on the real shelf.")
    picture("desk.png", "Figure 4. The librarian desk.")
    picture("member.png", "Figure 5. The member home, with the book count and the downloads left.")

    base.heading(doc, "11. Test Cases")
    base.para(doc, "The API tests were run with pytest. Result: 13 passed.")
    base.table(
        doc,
        ["No.", "Test", "Expected result", "Result"],
        [
            ["1", "Register, login, logout, and a wrong password", "Accounts open and close. A bad password is refused.", "Pass"],
            ["2", "Continue as guest", "The visit is marked guest, with a limit of 5.", "Pass"],
            ["3", "Search for Alice and open the record", "The title is found and the author is returned.", "Pass"],
            ["4", "Filter by Poetry", "Every returned book is Poetry.", "Pass"],
            ["5", "Download the same book six times as a guest", "Five succeed. The sixth is refused.", "Pass"],
            ["6", "A guest saves a book", "The request is refused.", "Pass"],
            ["7", "A member saves a book and marks a favorite", "Both lists contain the book.", "Pass"],
            ["8", "The assistant saves without confirmation", "The request is refused.", "Pass"],
            ["9", "The assistant opens a book and saves after Yes", "The book is stored on the account.", "Pass"],
            ["10", "A member adds a book on the desk", "The request is refused.", "Pass"],
            ["11", "The librarian adds a book", "The book is stored.", "Pass"],
        ],
    )
    base.para(doc, "The website was also walked in the browser: member sign-in, the Poetry filter, an assistant search for Dracula, and the librarian desk.")

    base.heading(doc, "12. Issues and Resolutions")
    base.bullets(
        doc,
        [
            "Issue 1: The phone catalog could search a title, but it had no category control. Resolution: the categories are chips, and choosing one asks the API for that category only.",
            "Issue 2: A long catalog list ran sideways on the website. Cause: the list used a style meant for an old decoration. Resolution: the list is a vertical index with its own scroll.",
            "Issue 3: Saving from the assistant opened a browser dialog. Resolution: the page asks in place, with Yes and Not now. The phone asks the same way.",
            "Issue 4: The download file is a catalog card. This is recorded here so the final phase can replace it with the full public-domain text.",
        ],
    )

    base.heading(doc, "13. What Remains Before December 5")
    base.numbers(
        doc,
        [
            "Connect Gemini so the assistant can answer in sentences, still using this shelf.",
            "Add compare and recommend, both limited to books that are actually loaded.",
            "Send the full public-domain text when a reader downloads a book.",
            "Package the API with Docker, run the tests in GitHub Actions, and place the site on Wasmer with PostgreSQL.",
        ],
    )

    base.heading(doc, "14. Project Files")
    for line in [
        "atrium/",
        "├── api/",
        "│   ├── app.py",
        "│   ├── db.py",
        "│   ├── schema.sql",
        "│   ├── books_seed.json",
        "│   ├── test_auth.py",
        "│   └── test_catalog.py",
        "├── web/src/",
        "├── android/app/src/main/",
        "├── docs/",
        "├── scripts/",
        "└── Start Atrium.bat",
    ]:
        base.para(doc, line, font="Consolas", size=11, space_after=0)
    base.para(doc, "")

    base.heading(doc, "15. Access")
    base.bullets(
        doc,
        [
            "GitHub: https://github.com/GiannyGarcia/Atrium-AI-Powered-E-Library",
            "Website, while this computer is signed in: http://localhost:5173",
            "API: http://127.0.0.1:8000",
            "Install file: Atrium-Phase2.apk",
            "Member: reader@atrium.library / Atrium2026",
            "Librarian: librarian@atrium.library / Atrium2026",
        ],
    )

    doc.save(OUTPUT)
    print(OUTPUT)


if __name__ == "__main__":
    build()
