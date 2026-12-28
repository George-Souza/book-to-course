#!/usr/bin/env python3
"""Book -> course pipeline: deterministic stages (no LLM here).

Stages driven by this script:
  extract   PDF -> extracted/book.md (+ page markers), meta.json, structure/toc.json (from bookmarks)
  split     structure/toc.json -> chapters/NN-slug.md and other/NN-slug.md
  validate  check a generated lesson folder (sections, flashcards TSV)
  figure    render a PDF page (optionally clipped) to PNG for a lesson

LLM stages (syllabus, lessons) run inside Claude Code via .claude/commands/.

Usage:
  .venv/bin/python pipeline.py extract  <book_dir> [--force]
  .venv/bin/python pipeline.py split    <book_dir>
  .venv/bin/python pipeline.py validate <lesson_dir>
  .venv/bin/python pipeline.py figure   <book_dir> <pdf_page> <out.png> [--clip x0,y0,x1,y1]
"""
from __future__ import annotations

import argparse
import json
import re
import shutil
import subprocess
import sys
import unicodedata
from datetime import datetime
from pathlib import Path

import pymupdf
import pymupdf4llm

PAGE_MARK = "<!-- page: {} -->"
PAGE_MARK_RE = re.compile(r"<!-- page: (\d+) -->")
MIN_CHARS_PER_PAGE = 200      # below this a page is considered image-only
SCANNED_RATIO = 0.5           # if more than half the sampled pages are image-only -> OCR


# ---------------------------------------------------------------- helpers
def find_pdf(book_dir: Path) -> Path:
    pdfs = [p for p in book_dir.glob("*.pdf") if p.name != "ocr.pdf"]
    if len(pdfs) != 1:
        sys.exit(f"Expected exactly one PDF in {book_dir}, found {len(pdfs)}")
    return pdfs[0]


def slugify(text: str, maxlen: int = 60) -> str:
    text = unicodedata.normalize("NFKD", text).encode("ascii", "ignore").decode()
    text = re.sub(r"[^a-zA-Z0-9]+", "-", text).strip("-").lower()
    return text[:maxlen].rstrip("-") or "untitled"


def needs_ocr(doc: pymupdf.Document) -> tuple[bool, float]:
    n = doc.page_count
    sample = range(0, n, max(1, n // 40))  # ~40 pages spread over the book
    empty = sum(1 for i in sample if len(doc[i].get_text().strip()) < MIN_CHARS_PER_PAGE)
    ratio = empty / len(sample)
    return ratio > SCANNED_RATIO, ratio


def run_ocr(pdf: Path, out: Path, lang: str) -> Path:
    if not shutil.which("ocrmypdf"):
        sys.exit(
            "This PDF looks scanned (no text layer) and ocrmypdf is not installed.\n"
            "Install it with:  sudo apt install ocrmypdf tesseract-ocr tesseract-ocr-por\n"
            "then rerun extract."
        )
    print(f"Running OCR ({lang}) -> {out} ... this can take a while", flush=True)
    subprocess.run(
        ["ocrmypdf", "--skip-text", "--deskew", "-l", lang, "--jobs", "4", str(pdf), str(out)],
        check=True,
    )
    return out


# Running headers/footers such as "**Scalability | 11**", "**12 | Chapter 1: ...**", "**1**"
FOOTER_RES = [
    re.compile(r"^\s*\**\s*\d{1,4}\s*\**\s*$"),
    re.compile(r"^\s*\**[^|*\n]{1,80}\|\s*\d{1,4}\s*\**\s*$"),
    re.compile(r"^\s*\**\d{1,4}\s*\|[^|*\n]{1,80}\**\s*$"),
]
# Line-break hyphenation: "suc‐ cessful" (U+2010 / soft hyphen followed by a space)
HYPHEN_RE = re.compile(r"(\w)[‐­]\s+(\w)")


def clean_page(text: str) -> str:
    lines = text.splitlines()
    # only strip footer-like lines near the top or bottom of the page
    nonblank = [i for i, l in enumerate(lines) if l.strip()]
    edge = set(nonblank[:2] + nonblank[-2:])
    lines = [l for i, l in enumerate(lines) if not (i in edge and any(r.match(l) for r in FOOTER_RES))]
    text = "\n".join(lines)
    text = HYPHEN_RE.sub(r"\1\2", text)
    text = re.sub(r"\n{3,}", "\n\n", text)
    return text.strip()


# ---------------------------------------------------------------- extract
def cmd_extract(book_dir: Path, force: bool, lang: str) -> None:
    pdf = find_pdf(book_dir)
    ext_dir = book_dir / "extracted"
    struct_dir = book_dir / "structure"
    book_md = ext_dir / "book.md"
    if book_md.exists() and not force:
        print(f"{book_md} exists, skipping (use --force to redo)")
    else:
        ext_dir.mkdir(exist_ok=True)
        doc = pymupdf.open(pdf)
        scanned, ratio = needs_ocr(doc)
        method = "text-layer"
        src = pdf
        if scanned:
            src = run_ocr(pdf, ext_dir / "ocr.pdf", lang)
            method = f"ocrmypdf({lang})"
            doc = pymupdf.open(src)
        print(f"Extracting {doc.page_count} pages from {src.name} [{method}] ...", flush=True)
        chunks = pymupdf4llm.to_markdown(doc, page_chunks=True, show_progress=False)
        parts = []
        for i, ch in enumerate(chunks, start=1):
            parts.append(PAGE_MARK.format(i))
            parts.append(clean_page(ch["text"]))
        book_md.write_text("\n\n".join(parts) + "\n", encoding="utf-8")
        meta = {
            "source_pdf": pdf.name,
            "extracted_from": src.name,
            "method": method,
            "image_only_page_ratio": round(ratio, 3),
            "pages": doc.page_count,
            "title": (doc.metadata or {}).get("title") or pdf.stem,
            "extracted_at": datetime.now().isoformat(timespec="seconds"),
            "tool": f"pymupdf4llm {pymupdf4llm.__version__}",
        }
        (ext_dir / "meta.json").write_text(json.dumps(meta, indent=2, ensure_ascii=False))
        print(f"Wrote {book_md} ({book_md.stat().st_size // 1024} KiB)")

    # TOC from PDF bookmarks
    toc_path = struct_dir / "toc.json"
    if toc_path.exists() and not force:
        print(f"{toc_path} exists, skipping")
        return
    doc = pymupdf.open(pdf)
    toc = doc.get_toc(simple=True)
    struct_dir.mkdir(exist_ok=True)
    if not toc:
        print(
            "\nNO BOOKMARKS in this PDF. structure/toc.json must be built from the printed\n"
            "table of contents (the /book-ingest command does this with Claude), then run split."
        )
        return
    entries = [{"level": l, "title": t.strip(), "page": p} for l, t, p in toc]
    toc_path.write_text(json.dumps({"source": "pdf-bookmarks", "page_count": doc.page_count,
                                    "entries": entries}, indent=2, ensure_ascii=False))
    print(f"Wrote {toc_path} ({len(entries)} bookmark entries)")


# ---------------------------------------------------------------- split
CHAPTER_RE = re.compile(r"^\s*(chapter|cap[ií]tulo|chap\.?)\s*(\d+)\b|^\s*(\d+)[.:\s]", re.I)
PART_RE = re.compile(r"^\s*(part|parte)\b", re.I)


def classify(title: str) -> tuple[str, int | None]:
    if PART_RE.match(title):
        return "part", None
    m = CHAPTER_RE.match(title)
    if m:
        return "chapter", int(m.group(2) or m.group(3))
    return "other", None


def page_markdown(book_md: str) -> dict[int, str]:
    pages: dict[int, str] = {}
    pieces = PAGE_MARK_RE.split(book_md)
    # pieces = [pre, num, text, num, text, ...]
    for num, text in zip(pieces[1::2], pieces[2::2]):
        pages[int(num)] = text.strip()
    return pages


def cmd_split(book_dir: Path) -> None:
    toc = json.loads((book_dir / "structure" / "toc.json").read_text())
    entries = toc["entries"]
    last_page = toc["page_count"]
    pages = page_markdown((book_dir / "extracted" / "book.md").read_text(encoding="utf-8"))

    for e in entries:
        e["kind"], e["number"] = classify(e["title"])
    chapter_levels = sorted({e["level"] for e in entries if e["kind"] == "chapter"})
    unit_level = chapter_levels[0] if chapter_levels else 1

    # units = every entry at the chapter level or above (parts, front/back matter, chapters)
    units = [e for e in entries if e["level"] <= unit_level]
    for idx, u in enumerate(units):
        nxt = units[idx + 1]["page"] if idx + 1 < len(units) else last_page + 1
        u["end_page"] = max(u["page"], nxt - 1)

    chapters_dir, other_dir = book_dir / "chapters", book_dir / "other"
    for d in (chapters_dir, other_dir):
        d.mkdir(exist_ok=True)

    out_units = []
    for ordinal, u in enumerate(units, start=1):
        start, end = u["page"], u["end_page"]
        # subsections nested under this unit (for lesson structure)
        subs = [
            {"level": e["level"] - u["level"], "title": e["title"], "page": e["page"]}
            for e in entries
            if e["level"] > u["level"] and start <= e["page"] <= end and e is not u
        ]
        title_clean = re.sub(r"^\s*(chapter|cap[ií]tulo)\s*\d+[.:]?\s*", "", u["title"], flags=re.I)
        if u["kind"] == "chapter":
            fname = f"{u['number']:02d}-{slugify(title_clean)}.md"
            path = chapters_dir / fname
        else:
            fname = f"{ordinal:02d}-{slugify(u['title'])}.md"
            path = other_dir / fname
        body = "\n\n".join(f"{PAGE_MARK.format(p)}\n\n{pages.get(p, '')}" for p in range(start, end + 1))
        header = f"<!-- source: {u['title']} | pdf pages {start}-{end} -->\n\n"
        path.write_text(header + body + "\n", encoding="utf-8")
        out_units.append({
            "ordinal": ordinal, "kind": u["kind"], "number": u["number"], "title": u["title"],
            "title_clean": title_clean, "start_page": start, "end_page": end,
            "file": str(path.relative_to(book_dir)), "words": len(body.split()), "sections": subs,
        })

    # parts: attach the chapters that follow each part
    current_part = None
    for u in out_units:
        if u["kind"] == "part":
            current_part = u["title"]
        elif u["kind"] == "chapter":
            u["part"] = current_part

    toc["units"] = out_units
    (book_dir / "structure" / "toc.json").write_text(json.dumps(toc, indent=2, ensure_ascii=False))
    n_ch = sum(1 for u in out_units if u["kind"] == "chapter")
    print(f"Split into {n_ch} chapters + {len(out_units) - n_ch} other units")
    for u in out_units:
        tag = f"ch{u['number']:02d}" if u["kind"] == "chapter" else u["kind"][:5]
        print(f"  {tag:6} p{u['start_page']:>4}-{u['end_page']:<4} {u['words']:>6}w  {u['file']}")


# ---------------------------------------------------------------- validate
REQUIRED = {
    "lesson.md": ["## Learning objectives", "## Key concepts", "## Summary"],
    "exercises.md": ["## "],
    "answers.md": ["## "],
}


def cmd_validate(lesson_dir: Path) -> None:
    problems: list[str] = []
    for fname, heads in REQUIRED.items():
        f = lesson_dir / fname
        if not f.exists():
            problems.append(f"missing {fname}")
            continue
        txt = f.read_text(encoding="utf-8")
        for h in heads:
            if h not in txt:
                problems.append(f"{fname}: missing heading '{h.strip()}'")

    ex, an = lesson_dir / "exercises.md", lesson_dir / "answers.md"
    if ex.exists() and an.exists():
        ids = lambda t: set(re.findall(r"^\*\*(\d+\.\d+)\*\*", t, re.M))
        e_ids, a_ids = ids(ex.read_text()), ids(an.read_text())
        if not e_ids:
            problems.append("exercises.md: no exercises numbered like **1.1**")
        if e_ids - a_ids:
            problems.append(f"answers.md: no answer for {sorted(e_ids - a_ids)}")

    fc = lesson_dir / "flashcards.txt"
    n_cards = 0
    if not fc.exists():
        problems.append("missing flashcards.txt")
    else:
        for ln, line in enumerate(fc.read_text(encoding="utf-8").splitlines(), start=1):
            if not line.strip() or line.startswith("#"):
                continue
            cols = line.split("\t")
            if len(cols) != 3:
                problems.append(f"flashcards.txt:{ln}: expected 3 tab-separated columns, got {len(cols)}")
            elif not cols[0].strip() or not cols[1].strip():
                problems.append(f"flashcards.txt:{ln}: empty front/back")
            else:
                n_cards += 1
        if n_cards < 10:
            problems.append(f"flashcards.txt: only {n_cards} cards (expected >= 10)")

    for img in re.findall(r"!\[[^\]]*\]\(([^)]+)\)", (lesson_dir / "lesson.md").read_text()
                          if (lesson_dir / "lesson.md").exists() else ""):
        if not (lesson_dir / img).exists():
            problems.append(f"lesson.md: image not found: {img}")

    if problems:
        print("VALIDATION FAILED:")
        for p in problems:
            print("  -", p)
        sys.exit(1)
    print(f"OK: {lesson_dir} ({n_cards} flashcards)")


# ---------------------------------------------------------------- figure
def cmd_figure(book_dir: Path, page: int, out: Path, clip: str | None) -> None:
    doc = pymupdf.open(find_pdf(book_dir))
    pg = doc[page - 1]
    rect = pymupdf.Rect(*map(float, clip.split(","))) if clip else None
    pix = pg.get_pixmap(dpi=150, clip=rect)
    out.parent.mkdir(parents=True, exist_ok=True)
    pix.save(out)
    print(f"Wrote {out} ({pix.width}x{pix.height}); page size {pg.rect}")


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    p = sub.add_parser("extract"); p.add_argument("book_dir", type=Path)
    p.add_argument("--force", action="store_true"); p.add_argument("--lang", default="eng")
    p = sub.add_parser("split"); p.add_argument("book_dir", type=Path)
    p = sub.add_parser("validate"); p.add_argument("lesson_dir", type=Path)
    p = sub.add_parser("figure"); p.add_argument("book_dir", type=Path)
    p.add_argument("page", type=int); p.add_argument("out", type=Path); p.add_argument("--clip")
    a = ap.parse_args()
    if a.cmd == "extract":
        cmd_extract(a.book_dir, a.force, a.lang)
    elif a.cmd == "split":
        cmd_split(a.book_dir)
    elif a.cmd == "validate":
        cmd_validate(a.lesson_dir)
    elif a.cmd == "figure":
        cmd_figure(a.book_dir, a.page, a.out, a.clip)


if __name__ == "__main__":
    main()
