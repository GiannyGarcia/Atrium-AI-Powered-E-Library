"""Download the Project Gutenberg text for each catalog id."""

import time
import urllib.request
from pathlib import Path

import db

FOLDER = db.ROOT / "texts"
AGENT = "AtriumLibrary/1.0 (educational; contact: gianneilvingarcia@gmail.com)"
MIRROR = "https://mirror.csclub.uwaterloo.ca/gutenberg"


def mirror_folder(gutenberg_id: int) -> str:
    text = str(gutenberg_id)
    if len(text) == 1:
        return text
    return "/".join(text[:-1]) + "/" + text


def urls(gutenberg_id: int) -> list[str]:
    folder = mirror_folder(gutenberg_id)
    return [
        f"{MIRROR}/{folder}/{gutenberg_id}-0.txt",
        f"{MIRROR}/{folder}/{gutenberg_id}.txt",
        f"https://www.gutenberg.org/cache/epub/{gutenberg_id}/pg{gutenberg_id}.txt",
    ]


def fetch_one(gutenberg_id: int) -> bool:
    target = FOLDER / f"{gutenberg_id}.txt"
    if target.is_file() and target.stat().st_size > 400:
        return True
    for url in urls(gutenberg_id):
        request = urllib.request.Request(url, headers={"User-Agent": AGENT})
        try:
            with urllib.request.urlopen(request, timeout=40) as response:
                raw = response.read()
        except Exception:
            continue
        if raw.startswith(b"\xef\xbb\xbf"):
            raw = raw[3:]
        head = raw[:4000].lower()
        if raw.lstrip().startswith(b"<") or b"gutenberg" not in head:
            continue
        target.write_bytes(raw)
        return True
    return False


def main() -> None:
    FOLDER.mkdir(parents=True, exist_ok=True)
    ids = []
    with db.connect() as conn:
        rows = conn.execute("SELECT gutenberg_id FROM books WHERE gutenberg_id IS NOT NULL").fetchall()
    ids = [row["gutenberg_id"] for row in rows]
    saved = 0
    missing = []
    for gutenberg_id in ids:
        if fetch_one(gutenberg_id):
            saved += 1
        else:
            missing.append(gutenberg_id)
        time.sleep(0.25)
        print(f"{saved} saved, {len(missing)} missing", flush=True)
    print("done", saved, "of", len(ids))
    if missing:
        print("missing", ",".join(str(item) for item in missing))


if __name__ == "__main__":
    main()
