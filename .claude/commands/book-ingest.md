---
description: Extract a book PDF to markdown, build its TOC and split it into chapters (stages 1-2)
argument-hint: <book-folder-or-pdf>
---
Ingest the book given in: $ARGUMENTS

Paths are relative to the project root (the folder that contains `CLAUDE.md`). The pipeline lives in `pipeline/`; always run it with `pipeline/.venv/bin/python pipeline/pipeline.py`.

1. **Locate the book folder.** Books live in `Books/<slug>/` with exactly one PDF inside. If the argument is a loose PDF, create `Books/<kebab-case-slug>/` and move the PDF there (confirm the slug with the user first).
2. **Extract:** `pipeline/.venv/bin/python pipeline/pipeline.py extract Books/<slug>` (add `--lang por` for a Portuguese scanned book). Run it in the background if the book is long (~0.2 s/page for text PDFs, much slower with OCR). It reports whether OCR was needed.
3. **TOC.** If extract says there are NO BOOKMARKS:
   - Find the printed table-of-contents pages (search `extracted/book.md` for "Contents"/"Sumário" in the first ~30 pages, or read those PDF pages directly).
   - Write `structure/toc.json` as `{"source": "printed-toc", "page_count": N, "entries": [{"level": 1, "title": "Chapter 1. ...", "page": <PDF page index, 1-based>}, ...]}`. Printed page numbers differ from PDF indices: find the offset by locating one chapter heading in `book.md` (each page starts with `<!-- page: N -->`), and check it on at least two chapters.
   - Chapter titles must start with "Chapter N" or "N." so the splitter recognises them.
4. **Split:** `pipeline/.venv/bin/python pipeline/pipeline.py split Books/<slug>`.
5. **Spot-check quality.** Read the start and one middle page of 2 chapters: look for garbled text, missing headings, leftover running headers/footers, broken hyphenation, code blocks mangled. If the problems are systematic, fix `clean_page()` in `pipeline/pipeline.py` and rerun with `--force`.
6. Report to the user: extraction method, number of chapters with page ranges and word counts, any quality issues, and anything missing (e.g. an early-release edition missing chapters). Suggest `/book-syllabus <slug>` next.
