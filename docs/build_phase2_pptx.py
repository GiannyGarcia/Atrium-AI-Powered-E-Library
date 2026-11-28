"""Build the five-slide Phase 2 deck for Atrium."""

import sys
from datetime import datetime, timezone
from pathlib import Path

from PIL import Image
from pptx import Presentation
from pptx.enum.text import PP_ALIGN
from pptx.util import Inches, Pt

sys.path.insert(0, str(Path(__file__).resolve().parent))
import build_phase1_pptx as base

OUTPUT = base.ROOT.parent / "Atrium-Phase2-Presentation.pptx"
IMAGES = base.ROOT / "docs" / "phase2-images"
PHONE = base.ROOT / "docs" / "phase2-phone"


def footer(slide, page):
    base.text(slide, "ATRIUM  ·  IPT102 PHASE 2", 0.45, 7.18, 6, 0.24, base.SANS, 11, base.MUTED, bold=True)
    base.text(slide, f"{page}  /  5", 11.4, 7.18, 1.5, 0.24, base.SANS, 11, base.BRASS, bold=True, align=PP_ALIGN.RIGHT)


def shot(slide, folder, name, x, y, width):
    path = folder / name
    if not path.exists():
        return 0
    with Image.open(path) as image:
        height = width * image.height / image.width
    slide.shapes.add_picture(str(path), Inches(x), Inches(y), Inches(width), Inches(height))
    return height


def build():
    prs = Presentation()
    prs.slide_width = Inches(13.333)
    prs.slide_height = Inches(7.5)
    prs.core_properties.title = "Atrium Phase 2"
    prs.core_properties.author = "Garcia, Gian Neilvin R."
    prs.core_properties.last_modified_by = "Garcia, Gian Neilvin R."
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
    slide = base.new_slide(prs)
    base.rect(slide, 0, 0, 0.12, 7.5, base.FOREST)
    base.text(slide, "01", 0.45, 0.28, 0.6, 0.28, base.SANS, 14, base.BRASS, bold=True)
    base.text(slide, "Development progress", 0.45, 0.58, 10, 0.48, base.SERIF, 32, base.INK)
    base.text(slide, "The shelf is open on the phone and on the website.", 0.45, 1.15, 12, 0.32, base.SANS, 16, base.MUTED)

    done = base.rect(slide, 0.42, 1.7, 8.15, 4.85, base.CARD, line=base.LINE, rounded=True)
    base.shape_text(
        done,
        [
            {"text": "WORKING NOW", "size": 12, "color": base.BRASS, "bold": True, "after": 8},
            {"text": "Register, sign in, guest, and log out. The same account on both.", "size": 16, "color": base.INK, "after": 6},
            {"text": "200 public-domain books. Search by title or author. Filter by category.", "size": 16, "color": base.INK, "after": 6},
            {"text": "A download is counted by the API. Guest stops at 5. Member stops at 10.", "size": 16, "color": base.INK, "after": 6},
            {"text": "Saved books and favorites stay with the member account.", "size": 16, "color": base.INK, "after": 6},
            {"text": "The assistant searches the shelf, opens a book, and asks before it saves.", "size": 16, "color": base.INK, "after": 6},
            {"text": "The librarian adds or corrects a book from the website desk.", "size": 16, "color": base.INK, "after": 0},
        ],
        margin=0.2,
    )
    waiting = base.rect(slide, 8.75, 1.7, 4.1, 4.85, base.FOREST, rounded=True)
    base.shape_text(
        waiting,
        [
            {"text": "STILL AHEAD", "size": 12, "color": base.BRASS_SOFT, "bold": True, "after": 10},
            {"text": "Gemini replies", "font": base.SERIF, "size": 20, "color": base.CREAM, "after": 8},
            {"text": "Compare and recommend", "font": base.SERIF, "size": 20, "color": base.CREAM, "after": 8},
            {"text": "Full book files", "font": base.SERIF, "size": 20, "color": base.CREAM, "after": 8},
            {"text": "Docker, GitHub Actions, and Wasmer", "font": base.SERIF, "size": 20, "color": base.CREAM, "after": 0},
        ],
        margin=0.18,
    )
    footer(slide, "01")


def slide2(prs):
    slide = base.new_slide(prs)
    base.rect(slide, 0, 0, 0.12, 7.5, base.FOREST)
    base.text(slide, "02", 0.45, 0.24, 0.6, 0.26, base.SANS, 14, base.BRASS, bold=True)
    base.text(slide, "Android application", 0.45, 0.5, 8, 0.44, base.SERIF, 32, base.INK)
    base.text(slide, "Same shelf, same account, same limits.", 0.45, 1.02, 8, 0.3, base.SANS, 16, base.MUTED)

    screens = [
        ("Sign in", "Register, sign in, or continue as a guest. Log out ends the session."),
        ("Catalog", "Search a title or author. Category chips narrow the shelf. Open a book."),
        ("Download", "The file comes from the API. The number left drops on Home."),
        ("Library", "Saved books and favorites stay on this account, including the website."),
        ("Assistant", "Search, open the book, then Yes or Not now before it saves."),
        ("About", "The name, and the 5 and 10 download rules, in two short paragraphs."),
    ]
    for index, (title, body) in enumerate(screens):
        column = index % 2
        row = index // 2
        card = base.rect(slide, 0.42 + column * 6.4, 1.5 + row * 1.75, 6.15, 1.6, base.CARD, line=base.LINE, rounded=True)
        base.shape_text(
            card,
            [
                {"text": f"{index + 1:02d}", "size": 12, "color": base.BRASS, "bold": True, "after": 4},
                {"text": title, "font": base.SERIF, "size": 22, "color": base.INK, "after": 4},
                {"text": body, "size": 14, "color": base.MUTED, "after": 0},
            ],
            margin=0.14,
        )
    footer(slide, "02")


def slide3(prs):
    slide = base.new_slide(prs)
    base.rect(slide, 0, 0, 0.12, 7.5, base.FOREST)
    base.text(slide, "03", 0.4, 0.16, 0.5, 0.22, base.SANS, 13, base.BRASS, bold=True)
    base.text(slide, "Website", 0.9, 0.12, 8, 0.34, base.SERIF, 28, base.INK)
    base.text(slide, "Catalog, filter, assistant, and the librarian desk.", 0.9, 0.48, 11, 0.24, base.SANS, 15, base.MUTED)
    names = [("catalog.png", "Catalog"), ("filter.png", "Category filter"), ("assistant.png", "Assistant"), ("desk.png", "Librarian desk")]
    sample = IMAGES / "catalog.png"
    image_height = 2.35
    if sample.exists():
        with Image.open(sample) as image:
            image_width = image_height * image.width / image.height
    else:
        image_width = 3.7
    gap_x, gap_y = 0.22, 0.42
    origin_x = (13.333 - (image_width * 2 + gap_x)) / 2
    origin_y = 0.9
    for index, (name, caption) in enumerate(names):
        column, row = index % 2, index // 2
        x = origin_x + column * (image_width + gap_x)
        y = origin_y + row * (image_height + gap_y)
        shot(slide, IMAGES, name, x, y, image_width)
        base.text(slide, caption, x, y + image_height + 0.02, image_width, 0.22, base.SANS, 12, base.FOREST, bold=True)
    footer(slide, "03")


def slide4(prs):
    slide = base.new_slide(prs)
    base.rect(slide, 0, 0, 0.12, 7.5, base.FOREST)
    base.text(slide, "04", 0.45, 0.26, 0.6, 0.26, base.SANS, 14, base.BRASS, bold=True)
    base.text(slide, "Backend and assistant", 0.45, 0.52, 10, 0.46, base.SERIF, 32, base.INK)
    base.text(slide, "Both apps talk only to the API. The API talks to the shelf.", 0.45, 1.05, 12, 0.28, base.SANS, 15, base.MUTED)

    data = base.rect(slide, 0.4, 1.55, 4.15, 4.9, base.FOREST, rounded=True)
    base.shape_text(
        data,
        [
            {"text": "DATABASE", "size": 12, "color": base.BRASS_SOFT, "bold": True, "after": 8},
            {"text": "SQLite", "font": base.SERIF, "size": 28, "color": base.CREAM, "after": 8},
            {"text": "200 books loaded", "size": 16, "color": base.CREAM, "after": 4},
            {"text": "Users and sessions", "size": 16, "color": base.CREAM, "after": 4},
            {"text": "Library and favorites", "size": 16, "color": base.CREAM, "after": 4},
            {"text": "One row for each download", "size": 16, "color": base.CREAM, "after": 10},
            {"text": "PostgreSQL when this moves to Wasmer.", "size": 14, "color": base.BRASS_SOFT, "after": 0},
        ],
        margin=0.2,
    )
    calls = base.rect(slide, 4.75, 1.55, 8.1, 4.9, base.CARD, line=base.LINE, rounded=True)
    base.shape_text(
        calls,
        [
            {"text": "WHAT THE ASSISTANT ACTUALLY DOES", "size": 12, "color": base.BRASS, "bold": True, "after": 10},
            {"text": "1   Search the shelf", "font": base.SERIF, "size": 22, "color": base.INK, "after": 2},
            {"text": "The first call returns real titles from this catalog.", "size": 15, "color": base.MUTED, "after": 10},
            {"text": "2   Open one book", "font": base.SERIF, "size": 22, "color": base.INK, "after": 2},
            {"text": "The second call reads that record before anything is saved.", "size": 15, "color": base.MUTED, "after": 10},
            {"text": "3   Ask, then save", "font": base.SERIF, "size": 22, "color": base.INK, "after": 2},
            {"text": "Nothing is kept unless the reader chooses Yes.", "size": 15, "color": base.MUTED, "after": 8},
            {"text": "Gemini is not writing replies yet.", "size": 15, "color": base.INK, "after": 0},
        ],
        margin=0.22,
    )
    footer(slide, "04")


def slide5(prs):
    slide = base.new_slide(prs)
    base.rect(slide, 0, 0, 0.12, 7.5, base.FOREST)
    base.text(slide, "05", 0.45, 0.24, 0.6, 0.26, base.SANS, 14, base.BRASS, bold=True)
    base.text(slide, "Testing and what is left", 0.45, 0.5, 10, 0.44, base.SERIF, 32, base.INK)

    tested = base.rect(slide, 0.4, 1.2, 6.3, 3.35, base.FOREST, rounded=True)
    base.shape_text(
        tested,
        [
            {"text": "TESTING", "size": 12, "color": base.BRASS_SOFT, "bold": True, "after": 8},
            {"text": "13 API tests passed.", "size": 18, "color": base.CREAM, "after": 6},
            {"text": "Search, category filter, the guest limit of 5, a member save, a favorite, the assistant confirm, and the librarian desk.", "size": 15, "color": base.CREAM, "after": 6},
            {"text": "I also walked the website: sign in, filter, assistant, and the desk.", "size": 15, "color": base.CREAM, "after": 0},
        ],
        margin=0.18,
    )
    left = base.rect(slide, 6.9, 1.2, 5.95, 3.35, base.CARD, line=base.LINE, rounded=True)
    base.shape_text(
        left,
        [
            {"text": "BEFORE DECEMBER 5", "size": 12, "color": base.BRASS, "bold": True, "after": 8},
            {"text": "Replies from Gemini.", "size": 16, "color": base.INK, "after": 4},
            {"text": "Compare two books and recommend from the shelf.", "size": 16, "color": base.INK, "after": 4},
            {"text": "The download file is still a catalog card, not the full book.", "size": 16, "color": base.INK, "after": 4},
            {"text": "Docker, GitHub Actions, and Wasmer.", "size": 16, "color": base.INK, "after": 0},
        ],
        margin=0.16,
    )
    github = base.rect(slide, 0.4, 4.75, 12.45, 1.7, base.FOREST_DEEP, rounded=True)
    base.shape_text(
        github,
        [
            {"text": "GITHUB", "size": 12, "color": base.BRASS_SOFT, "bold": True, "after": 6},
            {"text": "github.com/GiannyGarcia/Atrium-AI-Powered-E-Library", "font": base.SERIF, "size": 22, "color": base.CREAM, "after": 4},
            {"text": "The phone app, the website, and the API are in that repository.", "size": 15, "color": base.CREAM, "after": 0},
        ],
        margin=0.18,
    )
    footer(slide, "05")


if __name__ == "__main__":
    build()
