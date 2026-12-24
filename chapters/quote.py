"""Brings the numbers of the chapters up to date in all other pages of the repository.

A page quotes a number of a chapter as <!--n:17:polarizability-->0.7%<!--/n-->, with the number of the chapter and the
name in its results/numbers.csv.
"""

import csv
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PAGES = [ROOT / "README.md", ROOT / "START_HERE.md", ROOT / "chapters" / "README.md", *(ROOT / "docs").rglob("*.md")]
MARK = re.compile(r"<!--n:(\d\d):(.*?)-->(.*?)<!--/n-->")


def numbers(chapter: str) -> dict:
    """The numbers of a chapter as its page shows them, by name."""
    folder = next((ROOT / "chapters").glob(f"{chapter}_*"))
    with open(folder / "results" / "numbers.csv", encoding="utf-8") as f:
        return {row["number"]: row["text"] for row in csv.DictReader(f)}


def wrong(page: Path) -> list:
    """The quotations of a page that differ from the chapters, as (chapter, name, text)."""
    found = MARK.findall(page.read_text(encoding="utf-8"))
    return [q for q in found if numbers(q[0]).get(q[1]) != q[2]]


def main():
    for page in PAGES:
        if wrong(page):
            text = page.read_text(encoding="utf-8")
            text = MARK.sub(lambda m: f"<!--n:{m[1]}:{m[2]}-->{numbers(m[1])[m[2]]}<!--/n-->", text)
            page.write_text(text, encoding="utf-8")
            print("updated", page.relative_to(ROOT))


if __name__ == "__main__":
    sys.exit(main())
