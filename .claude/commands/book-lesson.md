---
description: Generate the lesson, exercises, answers and Anki flashcards for one chapter (stage 4-5)
argument-hint: <book-slug> <chapter-number>[a|b]
---
Generate the lesson for: $ARGUMENTS (book slug, then chapter number; a trailing a/b means a split lesson from the syllabus).

File paths are relative to `Books/<slug>/`. Run the `pipeline.py` commands from the project root (the folder that contains `CLAUDE.md`).

## 0. Context
1. Read `course/syllabus.md`. Find this lesson's entry: objectives, key topics, page range, lesson folder, dependencies. If there is no syllabus, stop and tell the user to run `/book-syllabus` first.
2. Read the **whole** chapter file (`chapters/NN-*.md`, or only the syllabus page range for a split lesson). Long chapters: read in successive chunks with offset/limit until the end. Skip the bibliography ("References") at the end. Don't write anything from memory of the book: **the chapter text is the source of truth**. You may add a brief clarification of your own only when it's needed to understand a point, and you must mark it `> **Note (beyond the book):** ...`.
3. Each page starts with `<!-- page: N -->` (N = PDF page). Use these to cite the source as `(p. N)`.

## 1. `course/<NN>-<slug>/lesson.md`
Written in English, as a class a good teacher would give on this chapter. It should be complete enough that the learner understands the chapter without reading it, but shorter than the chapter (aim for 25-40% of its length).

```
# Lesson NN: <title>
> Source: <book>, chapter <n> (PDF pp. a-b) · Est. study time: <h>

## Learning objectives
(from the syllabus, refined)

## Why this matters
Motivation: the problem the chapter solves, connected to earlier lessons.

## Key concepts
One `### <Concept>` subsection per key concept, following the chapter's logical order (not necessarily its section order). Each one has:
- a crisp definition (**bold** term),
- the intuition / mental model,
- how it works (mechanism, steps, trade-offs),
- a concrete example from the book (Twitter fan-out, etc.) or a small worked example,
- page reference(s).
Use tables for comparisons (e.g. B-tree vs LSM-tree, isolation levels vs the anomalies they prevent) and short code or pseudo-code blocks when the chapter uses them.

## Common pitfalls & misconceptions
Things easy to get wrong, the confusions the author warns about.

## Connections
How this links to earlier/later lessons and to real systems named in the chapter.

## Summary
8-15 bullets: the essential takeaways.
```

**Figures:** text first. Chapter markdown marks figures with captions (`_Figure 3-4. ..._`) and `<!-- Start of picture text -->` blocks. Usually describe the figure in words, or redraw it as a table, an ASCII diagram, or a mermaid diagram. Embed the original image only when the figure is **essential** and words can't replace it (a few per lesson at most, often none):
1. Look at the page with Read on the PDF (`pages: "N"`) to decide.
2. Render it: `pipeline/.venv/bin/python pipeline/pipeline.py figure Books/<slug> <page> Books/<slug>/course/<NN>-<slug>/img/fig-<x>-<y>.png --clip x0,y0,x1,y1`. Use `--clip` in PDF points (the command prints the page size) so you crop to the figure. Check the PNG by reading it.
3. Embed it as `![Figure x-y: caption](img/fig-x-y.png)`.

## 2. `exercises.md` and `answers.md`
`exercises.md`, grouped by level, numbered `**<level>.<n>**` at the start of a line:
```
# Lesson NN: Exercises
## 1. Recall (4-6)        - definitions, distinctions; short answers
## 2. Understanding (4-6) - explain why/how, compare trade-offs
## 3. Application (3-5)   - scenarios: "given this workload, which approach and why?", small calculations (percentiles, quorums, fan-out...)
## 4. Design challenge (1-2) - open-ended system design using the chapter's ideas
```
`answers.md` has the same numbering (`**1.1**` ...) and a complete answer for every exercise: the reasoning and the page reference. For open questions, give a model answer and the points a good answer must cover.
Exercises must be answerable from the chapter. No trivia about names, dates or the bibliography.

## 3. `flashcards.txt` (Anki import)
UTF-8, tab-separated, with these header lines first:
```
#separator:tab
#html:true
#notetype:Basic
#deck:<Book short name>::<NN> <chapter title>
#tags column:3
```
Then one card per line: `front<TAB>back<TAB>tags`.
- 20-40 cards that cover the Key concepts and the Summary. One fact or idea per card (minimum information principle). The answer should be short (1-3 sentences or a short list).
- Mix the types: definition ("What is X?"), contrast ("X vs Y: key difference?"), why ("Why does X cause Y?"), when-to-use ("Which approach for workload Z?"), and numbers worth remembering.
- No literal tabs or newlines inside a field. Use `<br>` for line breaks and `<code>`, `<b>` for formatting.
- Tags: `<book-slug> ch<NN> <topic-kebab>` (space-separated).

## 4. Validate and report
Run `pipeline/.venv/bin/python pipeline/pipeline.py validate Books/<slug>/course/<NN>-<slug>` and fix anything it flags.
Then re-read `lesson.md` against the syllabus objectives: every objective must be taught, and every exercise answerable from the lesson or the chapter.
Report briefly: the files written, the number of concepts, exercises and flashcards, any figures embedded, and anything in the chapter you chose to leave out.
