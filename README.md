# Book to course

Turn a book PDF into a study course with [Claude Code](https://claude.com/claude-code): one lesson per chapter, with exercises, answers and Anki flashcards.

A Python script does the deterministic work (extracting, splitting, validating). Claude Code does the writing through slash commands, so no API key is needed.

## How it works

| Step | Command | Output |
|---|---|---|
| 1. Ingest | `/book-ingest <pdf-or-folder>` | `extracted/book.md`, `structure/toc.json`, `chapters/`, `other/` |
| 2. Syllabus | `/book-syllabus <slug>` | `course/syllabus.md`, which **you review** before any lesson is written |
| 3. Lesson | `/book-lesson <slug> <chapter>` | `course/NN-slug/` with `lesson.md`, `exercises.md`, `answers.md`, `flashcards.txt` |

Lessons are based on the chapter text and cite PDF pages. The validator checks structure (required sections, an answer for every exercise, flashcard format, image links), not whether the content is right, so read the lessons critically.

## Setup

Requires Python 3.10+ and Claude Code. The commands expect a Linux or macOS virtual environment at `pipeline/.venv`.

```bash
python3 -m venv pipeline/.venv
pipeline/.venv/bin/pip install -r pipeline/requirements.txt
```

Scanned PDFs also need OCR. On Debian/Ubuntu: `sudo apt install ocrmypdf` plus the Tesseract language pack you need.

## Usage

1. Put one PDF in its own folder: `Books/<slug>/book.pdf`.
2. Open Claude Code in the project root and run:

```
/book-ingest Books/<slug>
/book-syllabus <slug>
/book-lesson <slug> 1
```

3. In Anki, import `flashcards.txt` (File → Import). The deck and tags are set in the file.

The script also works on its own:

```bash
pipeline/.venv/bin/python pipeline/pipeline.py extract  Books/<slug>
pipeline/.venv/bin/python pipeline/pipeline.py split    Books/<slug>
pipeline/.venv/bin/python pipeline/pipeline.py validate Books/<slug>/course/<lesson-folder>
pipeline/.venv/bin/python pipeline/pipeline.py figure   Books/<slug> <page> out.png --clip x0,y0,x1,y1
```

## Customizing

- Lesson format, number of exercises and flashcards: `.claude/commands/book-lesson.md`
- Output language and general conventions: `CLAUDE.md`

## Your books stay local

`.gitignore` is an allowlist: everything in `Books/` is ignored, including PDFs, extracted text and generated courses. Use books you have the right to use, and check copyright before sharing material derived from them.

## License

Copyright (C) 2026 George Souza. Licensed under the [GNU Affero General Public License v3.0](LICENSE).

The pipeline depends on [PyMuPDF](https://github.com/pymupdf/PyMuPDF), which is available under the AGPL or a commercial license.
