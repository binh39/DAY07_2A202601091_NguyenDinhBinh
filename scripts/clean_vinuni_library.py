#!/usr/bin/env python3
"""Remove WordPress navigation noise from the fetched VinUni Library corpus.

Run this after ``fetch_public_pages.py``.  The cleaner deliberately operates on
known document IDs and stable text markers so that it fails loudly if a source
page changes instead of silently producing a misleading corpus.
"""

from __future__ import annotations

import re
from pathlib import Path


CORPUS_DIR = Path("data/vinuni_library")

# Inclusive start/end markers for the useful article body in each fetched page.
BODY_MARKERS = {
    "library-access-services-policy": (
        "TABLE OF CONTENTS",
        "To appeal a fine, email: [email protected] (decided case by case).",
    ),
    "undergraduate-library-services": (
        "Borrowing:",
        "Appeals will be handled on a case to case basis.",
    ),
    "faculty-library-services": (
        "Borrowing:",
        "Cost to replacement parts will be determined by the library staff.",
    ),
    "library-faq": (
        "1. What are Library operating hours?",
        "Please click here to read the instructions for finding electronic resources such as eBooks and databases.",
    ),
    "library-room-booking": (
        "Book a library Study Room",
        "–          Click Send to finish the booking",
    ),
    "library-course-reserve": (
        "Your instructor uses course reserves to provide you with access to selected readings",
        "Please review our library course material policy in advance.",
    ),
    "library-hours-access": (
        "1) Hours:",
        "Vinhomes Ocean Park, Gia Lam District, Hanoi.",
    ),
    "library-fines-damages": (
        "Patrons will be charged fines for overdue materials/equipment",
        "Appeals will be handled on a case-by-case basis.",
    ),
}

FORCED_HEADINGS = {
    "library-room-booking": {
        "Book a library Study Room": "Booking rules",
        "No": "Room inventory",
    },
}


def split_front_matter(text: str) -> tuple[str, str, str]:
    match = re.match(r"\A(---\n.*?\n---\n\n# ([^\n]+)\n\n)(.*)\Z", text, re.DOTALL)
    if not match:
        raise ValueError("missing expected YAML front matter and H1 title")
    return match.group(1), match.group(2), match.group(3)


def find_line(lines: list[str], marker: str, start: int = 0) -> int:
    def canonical(value: str) -> str:
        return " ".join(value.lstrip("# ").rstrip(":").split())

    normalized_marker = canonical(marker)
    for index in range(start, len(lines)):
        if normalized_marker in canonical(lines[index]):
            return index
    raise ValueError(f"marker not found: {marker!r}")


def is_heading(line: str) -> bool:
    if len(line) > 110:
        return False
    return bool(
        line.endswith(":")
        or re.match(r"^(?:[IVX]+\.|\d+(?:\.\d+)*[.)])\s+", line)
        or re.match(r"^\d+\.\s+.+\?$", line)
        or line in {"TABLE OF CONTENTS", "Conditions", "Descriptions", "STEPS TO BOOK THE ROOMS IN OUTLOOK"}
    )


def clean_body(doc_id: str, body: str, start_marker: str, end_marker: str) -> str:
    # The fetcher preserves semantic block boundaries as newlines. Empty menu
    # lines are discarded here; paragraphs remain separate for chunking.
    lines = [" ".join(line.split()) for line in body.splitlines() if line.strip()]
    replacement_start = FORCED_HEADINGS.get(doc_id, {}).get(start_marker)
    try:
        start = find_line(lines, start_marker)
    except ValueError:
        if not replacement_start:
            raise
        start = find_line(lines, replacement_start)
    end = find_line(lines, end_marker, start) + 1
    selected = lines[start:end]

    rendered: list[str] = []
    for line in selected:
        forced = FORCED_HEADINGS.get(doc_id, {}).get(line)
        if forced:
            rendered.extend([f"## {forced}", ""])
        elif is_heading(line):
            rendered.extend([f"## {line.rstrip(':')}", ""])
        else:
            rendered.extend([line, ""])
    return "\n".join(rendered).rstrip() + "\n"


def main() -> int:
    for doc_id, markers in BODY_MARKERS.items():
        path = CORPUS_DIR / f"{doc_id}.md"
        if not path.is_file():
            raise FileNotFoundError(path)
        prefix, _title, body = split_front_matter(path.read_text(encoding="utf-8"))
        cleaned = clean_body(doc_id, body, *markers)
        path.write_text(prefix + cleaned, encoding="utf-8")
        print(f"Cleaned {path} ({len(cleaned)} body characters)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
