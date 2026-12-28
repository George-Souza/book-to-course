# Study: book → course pipeline

Turns book PDFs into courses: one lesson per chapter, plus exercises, answers and Anki flashcards.

## Layout
- `pipeline/pipeline.py`: deterministic stages (extract, split, validate, figure). Run it with `pipeline/.venv/bin/python`.
- `.claude/commands/`: the LLM stages run by Claude Code itself (no API key needed):
  1. `/book-ingest <pdf-or-folder>`: PDF → `extracted/book.md` → `structure/toc.json` → `chapters/`
  2. `/book-syllabus <slug>`: `course/syllabus.md`. The user reviews it before any lessons are made.
  3. `/book-lesson <slug> <chapter>`: `course/NN-slug/{lesson.md, exercises.md, answers.md, flashcards.txt, img/}`
- `Books/<slug>/`: one folder per book, each with exactly one source PDF.

## Conventions
- Output language: English. Flashcards: Anki TSV with file headers (deck, tags).
- Images go into lessons only when extremely necessary. Prefer text, tables or mermaid.
- The chapter text is the source of truth. Cite PDF pages as `(p. N)`.
- Text PDFs are extracted directly with pymupdf4llm. Scanned PDFs need `ocrmypdf` (not installed yet).
