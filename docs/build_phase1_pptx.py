"""Build the five-slide Phase 1 deck for Atrium."""

from datetime import datetime, timezone
from pathlib import Path

from PIL import Image
from pptx import Presentation
from pptx.dml.color import RGBColor
from pptx.enum.shapes import MSO_SHAPE
from pptx.enum.text import MSO_ANCHOR, PP_ALIGN
from pptx.oxml.ns import qn
from pptx.util import Emu, Inches, Pt
from lxml import etree

ROOT = Path(__file__).resolve().parents[1]
IMAGES = ROOT / "docs" / "slide-images"
OUTPUT = ROOT.parent / "Atrium-Phase1-Presentation.pptx"

INK = RGBColor(0x1A, 0x18, 0x14)
MUTED = RGBColor(0x5C, 0x56, 0x4C)
PAPER = RGBColor(0xF4, 0xEF, 0xE6)
CARD = RGBColor(0xFF, 0xFC, 0xF8)
FOREST = RGBColor(0x1E, 0x33, 0x2C)
FOREST_DEEP = RGBColor(0x15, 0x26, 0x22)
BRASS = RGBColor(0x9A, 0x6B, 0x3F)
BRASS_SOFT = RGBColor(0xC4, 0xA0, 0x72)
CREAM = RGBColor(0xFF, 0xFC, 0xF7)
LINE = RGBColor(0xE4, 0xDB, 0xCC)
WHITE = RGBColor(0xFF, 0xFF, 0xFF)

SERIF = "Georgia"
SANS = "Calibri"


def paint(slide, color):
    fill = slide.background.fill
    fill.solid()
    fill.fore_color.rgb = color


def rect(slide, x, y, w, h, fill, line=None, rounded=False):
    kind = MSO_SHAPE.ROUNDED_RECTANGLE if rounded else MSO_SHAPE.RECTANGLE
    shape = slide.shapes.add_shape(kind, Inches(x), Inches(y), Inches(w), Inches(h))
    if rounded:
        try:
            shape.adjustments[0] = 0.08
        except Exception:
            pass
    shape.fill.solid()
    shape.fill.fore_color.rgb = fill
    if line is None:
        shape.line.fill.background()
    else:
        shape.line.color.rgb = line
        shape.line.width = Pt(1.25)
    try:
        shape.shadow.inherit = False
    except Exception:
        pass
    return shape


def dash(shape, color):
    shape.line.color.rgb = color
    shape.line.width = Pt(1.5)
    ln = shape._element.spPr.find(qn("a:ln"))
    for child in list(ln):
        if child.tag == qn("a:prstDash"):
            ln.remove(child)
    element = etree.SubElement(ln, qn("a:prstDash"))
    element.set("val", "dash")


def style_run(run, font, size, color, bold=False, italic=False):
    run.font.name = font
    run.font.size = Pt(size)
    run.font.color.rgb = color
    run.font.bold = bold
    run.font.italic = italic


def text(slide, content, x, y, w, h, font=SANS, size=16, color=INK, bold=False, italic=False, align=PP_ALIGN.LEFT, anchor=MSO_ANCHOR.TOP):
    shape = slide.shapes.add_textbox(Inches(x), Inches(y), Inches(w), Inches(h))
    frame = shape.text_frame
    frame.word_wrap = True
    frame.auto_size = None
    frame.vertical_anchor = anchor
    frame.margin_left = Emu(0)
    frame.margin_right = Emu(0)
    frame.margin_top = Emu(0)
    frame.margin_bottom = Emu(0)
    paragraph = frame.paragraphs[0]
    paragraph.alignment = align
    run = paragraph.add_run()
    run.text = content
    style_run(run, font, size, color, bold, italic)
    return shape


def lines(slide, items, x, y, w, h, font=SANS, size=15, color=INK, bold=False, align=PP_ALIGN.LEFT, anchor=MSO_ANCHOR.TOP, after=4):
    shape = slide.shapes.add_textbox(Inches(x), Inches(y), Inches(w), Inches(h))
    frame = shape.text_frame
    frame.word_wrap = True
    frame.auto_size = None
    frame.vertical_anchor = anchor
    frame.margin_left = Emu(0)
    frame.margin_right = Emu(0)
    frame.margin_top = Emu(0)
    frame.margin_bottom = Emu(0)
    for index, item in enumerate(items):
        paragraph = frame.paragraphs[0] if index == 0 else frame.add_paragraph()
        paragraph.alignment = align
        paragraph.space_after = Pt(after)
        value = item
        item_font, item_size, item_color, item_bold = font, size, color, bold
        if isinstance(item, dict):
            value = item["text"]
            item_font = item.get("font", font)
            item_size = item.get("size", size)
            item_color = item.get("color", color)
            item_bold = item.get("bold", bold)
        run = paragraph.add_run()
        run.text = value
        style_run(run, item_font, item_size, item_color, item_bold)
    return shape


def shape_text(shape, items, margin=0.14):
    frame = shape.text_frame
    frame.word_wrap = True
    frame.auto_size = None
    frame.margin_left = Inches(margin)
    frame.margin_right = Inches(margin)
    frame.margin_top = Inches(0.1)
    frame.margin_bottom = Inches(0.08)
    for index, item in enumerate(items):
        paragraph = frame.paragraphs[0] if index == 0 else frame.add_paragraph()
        paragraph.alignment = PP_ALIGN.LEFT
        paragraph.space_after = Pt(item.get("after", 3))
        run = paragraph.add_run()
        run.text = item["text"]
        style_run(run, item.get("font", SANS), item.get("size", 14), item.get("color", INK), item.get("bold", False))


def footer(slide, page):
    text(slide, "ATRIUM  ·  IPT102 PHASE 1", 0.45, 7.18, 6, 0.24, SANS, 11, MUTED, bold=True)
    text(slide, f"{page}  /  5", 11.4, 7.18, 1.5, 0.24, SANS, 11, BRASS, bold=True, align=PP_ALIGN.RIGHT)


def stack_card(slide, x, y, w, h, kicker, title, body):
    card = rect(slide, x, y, w, h, CARD, line=LINE, rounded=True)
    shape_text(
        card,
        [
            {"text": kicker.upper(), "size": 11, "color": BRASS, "bold": True, "after": 6},
            {"text": title, "font": SERIF, "size": 18, "color": INK, "after": 6},
            {"text": body, "size": 13, "color": MUTED, "after": 0},
        ],
    )


def new_slide(prs, color=PAPER):
    slide = prs.slides.add_slide(prs.slide_layouts[6])
    paint(slide, color)
    return slide


def picture(slide, name, x, y, width):
    path = IMAGES / name
    with Image.open(path) as image:
        height = width * image.height / image.width
    slide.shapes.add_picture(str(path), Inches(x), Inches(y), Inches(width), Inches(height))
    return height


def build():
    prs = Presentation()
    prs.slide_width = Inches(13.333)
    prs.slide_height = Inches(7.5)
    prs.core_properties.title = "Atrium Phase 1"
    prs.core_properties.subject = "IPT102"
    prs.core_properties.author = ""
    prs.core_properties.last_modified_by = ""
    prs.core_properties.comments = ""
    now = datetime.now(timezone.utc).replace(microsecond=0)
    prs.core_properties.created = now
    prs.core_properties.modified = now

    slide1(prs)
    slide2(prs)
    slide3(prs)
    slide4(prs)
    slide5(prs)
    prs.save(OUTPUT)
    print(OUTPUT)


def slide1(prs):
    slide = new_slide(prs, PAPER)
    rect(slide, 0, 0, 5.05, 7.5, FOREST)
    text(slide, "UNIVERSITY OF BATANGAS", 0.48, 0.42, 4.2, 0.28, SANS, 12, BRASS_SOFT, bold=True)
    text(slide, "IPT102  ·  FINAL PRACTICAL EXAMINATION", 0.48, 0.72, 4.2, 0.28, SANS, 12, CREAM)
    text(slide, "Atrium", 0.46, 2.15, 4.2, 0.95, SERIF, 60, CREAM)
    rect(slide, 0.5, 3.2, 1.35, 0.035, BRASS_SOFT)
    lines(
        slide,
        [
            "An online library.",
            "One Android app.",
            "One website.",
            "Same accounts on both.",
        ],
        0.48,
        3.4,
        4.15,
        1.7,
        SANS,
        18,
        CREAM,
        after=4,
    )
    text(slide, "Phase 1  ·  November 7, 2026", 0.48, 6.85, 4.2, 0.3, SANS, 13, BRASS_SOFT, bold=True)

    text(slide, "01", 5.5, 0.38, 0.7, 0.3, SANS, 14, BRASS, bold=True)
    text(slide, "Project overview", 5.5, 0.78, 7.2, 0.55, SERIF, 32, INK)

    text(slide, "WHAT IT DOES", 5.5, 1.55, 7.2, 0.24, SANS, 12, BRASS, bold=True)
    text(
        slide,
        "Atrium is a library people can open on a phone or in a browser. Signing in on one works on the other. The shelf holds 200 public-domain books.",
        5.5,
        1.85,
        7.3,
        0.8,
        SANS,
        16,
        INK,
    )

    text(slide, "WHO USES IT", 5.5, 2.75, 7.2, 0.24, SANS, 12, BRASS, bold=True)
    users = [
        ("Guest", "No account. Can enter and download up to 5 books in that visit."),
        ("Member", "Registers and logs in. Can download up to 10 books on the account."),
        ("Admin", "Manages the books from the desk on the website."),
    ]
    y = 3.25
    for title, body in users:
        card = rect(slide, 5.5, y, 7.3, 0.72, CARD, line=LINE, rounded=True)
        shape_text(
            card,
            [
                {"text": title, "size": 15, "color": FOREST, "bold": True, "after": 1},
                {"text": body, "size": 13, "color": MUTED, "after": 0},
            ],
            margin=0.12,
        )
        y += 0.82

    text(
        slide,
        "200 different books     Guest mode: 5 downloads     Member mode: 10 downloads",
        5.5,
        5.9,
        7.3,
        0.55,
        SANS,
        15,
        FOREST,
        bold=True,
    )


def slide2(prs):
    slide = new_slide(prs)
    rect(slide, 0, 0, 0.12, 7.5, FOREST)
    text(slide, "02", 0.45, 0.28, 0.6, 0.28, SANS, 14, BRASS, bold=True)
    text(slide, "Technology stack", 0.45, 0.58, 8, 0.48, SERIF, 32, INK)
    text(slide, "What I used, and why.", 0.45, 1.12, 10, 0.32, SANS, 16, MUTED)

    cards = [
        ("Android framework", "Kotlin, Jetpack Compose", "Builds the phone app so it can be installed."),
        ("Web framework", "React and Vite", "Builds the pages people open in a browser."),
        ("Frontend", "Responsive pages", "The site works on a laptop and on a smaller screen."),
        ("Backend", "Python, FastAPI", "One API. The phone and the website both use it."),
        ("Database", "SQLite for now", "Saves users, books, and downloads. PostgreSQL when it is on Wasmer."),
        ("AI model", "Gemini", "The assistant stays inside Atrium. Replies from Gemini come later."),
        ("Development tools", "Git, Docker, GitHub Actions", "Git is in use. Docker and GitHub Actions come with the online copy."),
        ("Host", "Wasmer", "The site runs on this computer now. Wasmer is where it goes online."),
    ]
    width = 3.05
    height = 2.35
    gap_x = 0.14
    gap_y = 0.14
    left = 0.42
    top = 1.6
    for index, (kicker, title, body) in enumerate(cards):
        column = index % 4
        row = index // 4
        stack_card(
            slide,
            left + column * (width + gap_x),
            top + row * (height + gap_y),
            width,
            height,
            kicker,
            title,
            body,
        )
    footer(slide, "02")


def slide3(prs):
    slide = new_slide(prs)
    rect(slide, 0, 0, 0.12, 7.5, FOREST)
    text(slide, "03", 0.45, 0.26, 0.6, 0.26, SANS, 14, BRASS, bold=True)
    text(slide, "System architecture", 0.45, 0.52, 8, 0.46, SERIF, 32, INK)
    text(slide, "Filled boxes are working. Gemini replies are the part still waiting.", 0.45, 1.05, 10, 0.28, SANS, 15, MUTED)

    clients = rect(slide, 0.4, 1.6, 3.15, 4.55, FOREST, rounded=True)
    shape_text(
        clients,
        [
            {"text": "THE TWO APPS", "size": 12, "color": BRASS_SOFT, "bold": True, "after": 10},
            {"text": "Android app", "font": SERIF, "size": 22, "color": CREAM, "after": 2},
            {"text": "Kotlin and Jetpack Compose", "size": 13, "color": BRASS_SOFT, "after": 14},
            {"text": "Website", "font": SERIF, "size": 22, "color": CREAM, "after": 2},
            {"text": "React and Vite", "size": 13, "color": BRASS_SOFT, "after": 16},
            {"text": "They only talk to the API.", "size": 14, "color": CREAM, "after": 0},
        ],
        margin=0.18,
    )

    arrow1 = slide.shapes.add_shape(MSO_SHAPE.RIGHT_ARROW, Inches(3.7), Inches(3.45), Inches(0.55), Inches(0.28))
    arrow1.fill.solid()
    arrow1.fill.fore_color.rgb = BRASS
    arrow1.line.fill.background()

    api = rect(slide, 4.4, 1.6, 4.15, 4.55, CARD, line=LINE, rounded=True)
    shape_text(
        api,
        [
            {"text": "REST API  ·  WORKING", "size": 12, "color": BRASS, "bold": True, "after": 6},
            {"text": "FastAPI", "font": SERIF, "size": 26, "color": FOREST, "after": 10},
            {"text": "Accounts, guest, and logout", "size": 15, "color": INK, "after": 4},
            {"text": "Search, book details, downloads", "size": 15, "color": INK, "after": 4},
            {"text": "Library and favorites", "size": 15, "color": INK, "after": 4},
            {"text": "Assistant search, open, and save", "size": 15, "color": INK, "after": 0},
        ],
        margin=0.18,
    )

    arrow2 = slide.shapes.add_shape(MSO_SHAPE.RIGHT_ARROW, Inches(8.7), Inches(2.45), Inches(0.5), Inches(0.26))
    arrow2.fill.solid()
    arrow2.fill.fore_color.rgb = BRASS
    arrow2.line.fill.background()
    arrow3 = slide.shapes.add_shape(MSO_SHAPE.RIGHT_ARROW, Inches(8.7), Inches(4.85), Inches(0.5), Inches(0.26))
    arrow3.fill.solid()
    arrow3.fill.fore_color.rgb = BRASS
    arrow3.line.fill.background()

    data = rect(slide, 9.35, 1.55, 3.55, 2.15, FOREST_DEEP, rounded=True)
    shape_text(
        data,
        [
            {"text": "DATABASE", "size": 11, "color": BRASS_SOFT, "bold": True, "after": 4},
            {"text": "200 books loaded", "font": SERIF, "size": 20, "color": CREAM, "after": 2},
            {"text": "SQLite on this computer", "size": 13, "color": CREAM, "after": 2},
            {"text": "PostgreSQL when it is on Wasmer", "size": 13, "color": BRASS_SOFT, "after": 0},
        ],
        margin=0.14,
    )

    agent = rect(slide, 9.35, 3.9, 3.55, 2.25, PAPER, line=BRASS, rounded=True)
    dash(agent, BRASS)
    shape_text(
        agent,
        [
            {"text": "ASSISTANT  ·  ON THIS SHELF", "size": 11, "color": BRASS, "bold": True, "after": 4},
            {"text": "Search and open work", "font": SERIF, "size": 18, "color": INK, "after": 2},
            {"text": "Save asks the reader first", "size": 13, "color": INK, "after": 2},
            {"text": "Gemini replies come later", "size": 13, "color": MUTED, "after": 0},
        ],
        margin=0.14,
    )

    text(
        slide,
        "The phone and the website send every request to the API. The API reads the database. Gemini will be called from the API when replies are added.",
        0.45,
        6.35,
        12.4,
        0.6,
        SANS,
        15,
        INK,
    )
    footer(slide, "03")


def slide4(prs):
    slide = new_slide(prs)
    rect(slide, 0, 0, 0.12, 7.5, FOREST)
    text(slide, "04", 0.4, 0.18, 0.5, 0.24, SANS, 13, BRASS, bold=True)
    text(slide, "Sign in and first screens", 0.95, 0.14, 9.5, 0.36, SERIF, 28, INK)
    text(slide, "Register, sign in, continue as guest, then log out. The Android app does the same thing.", 0.95, 0.5, 11.8, 0.26, SANS, 15, MUTED)

    shots = [
        ("register.png", "Registration"),
        ("login.png", "Login"),
        ("guest.png", "Guest mode"),
        ("member.png", "Member dashboard"),
    ]
    image_height = 2.42
    with Image.open(IMAGES / "login.png") as sample:
        image_width = image_height * sample.width / sample.height
    gap_x = 0.28
    gap_y = 0.46
    origin_x = (13.333 - (image_width * 2 + gap_x)) / 2
    origin_y = 0.98
    for index, (name, caption) in enumerate(shots):
        column = index % 2
        row = index // 2
        x = origin_x + column * (image_width + gap_x)
        y = origin_y + row * (image_height + gap_y)
        picture(slide, name, x, y, image_width)
        text(slide, caption, x, y + image_height + 0.02, image_width, 0.22, SANS, 12, FOREST, bold=True)
    footer(slide, "04")


def slide5(prs):
    slide = new_slide(prs)
    rect(slide, 0, 0, 0.12, 7.5, FOREST)
    text(slide, "05", 0.45, 0.24, 0.6, 0.26, SANS, 14, BRASS, bold=True)
    text(slide, "Development progress", 0.45, 0.5, 8, 0.44, SERIF, 32, INK)

    done = rect(slide, 0.4, 1.15, 6.35, 3.55, CARD, line=LINE, rounded=True)
    shape_text(
        done,
        [
            {"text": "DONE SO FAR", "size": 12, "color": BRASS, "bold": True, "after": 8},
            {"text": "Phone and website share one menu and one account.", "size": 15, "color": INK, "after": 4},
            {"text": "Register, login, logout, and guest mode.", "size": 15, "color": INK, "after": 4},
            {"text": "200 books, search, and a counted download.", "size": 15, "color": INK, "after": 4},
            {"text": "Library, favorites, and a librarian desk.", "size": 15, "color": INK, "after": 4},
            {"text": "The assistant searches this shelf and asks before it saves.", "size": 15, "color": INK, "after": 0},
        ],
        margin=0.16,
    )

    tested = rect(slide, 6.9, 1.15, 5.95, 1.65, FOREST, rounded=True)
    shape_text(
        tested,
        [
            {"text": "TESTING", "size": 12, "color": BRASS_SOFT, "bold": True, "after": 6},
            {"text": "12 API tests passed, including the download limit and a confirmed save.", "size": 14, "color": CREAM, "after": 3},
            {"text": "I also walked the website: guest, member, search, download, and logout.", "size": 14, "color": CREAM, "after": 0},
        ],
        margin=0.14,
    )

    hard = rect(slide, 6.9, 2.95, 5.95, 1.75, CARD, line=LINE, rounded=True)
    shape_text(
        hard,
        [
            {"text": "CHALLENGES", "size": 12, "color": BRASS, "bold": True, "after": 4},
            {"text": "Wasmer needs PostgreSQL, so the public site is not up yet.", "size": 13, "color": INK, "after": 2},
            {"text": "A download is counted, and the file is a catalog card.", "size": 13, "color": INK, "after": 2},
            {"text": "Gemini does not write replies yet.", "size": 13, "color": INK, "after": 0},
        ],
        margin=0.14,
    )

    phase = rect(slide, 0.4, 4.85, 12.45, 1.15, FOREST_DEEP, rounded=True)
    shape_text(
        phase,
        [
            {"text": "STILL AHEAD  ·  BEFORE DECEMBER 5", "size": 12, "color": BRASS_SOFT, "bold": True, "after": 4},
            {"text": "Category filter on the phone, compare and recommend, Gemini replies, and Wasmer.", "size": 16, "color": CREAM, "after": 0},
        ],
        margin=0.16,
    )

    text(
        slide,
        "GitHub: github.com/GiannyGarcia/Atrium-AI-Powered-E-Library",
        0.45,
        6.2,
        12.3,
        0.55,
        SANS,
        16,
        INK,
    )
    footer(slide, "05")


if __name__ == "__main__":
    build()
