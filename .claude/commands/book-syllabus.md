---
description: Build the course syllabus (conteúdo programático) of an ingested book (stage 3)
argument-hint: <book-slug>
---
Build the syllabus for the book `Books/$ARGUMENTS/` (paths relative to the project root, the folder that contains `CLAUDE.md`).

Inputs:
- `structure/toc.json`: the `units` list has every chapter with its sections, page range and word count.
- `other/*about*`, `*preface*`, `*introduction*`, `*part-*`: the author's own outline of the book. Read them.
- The chapters themselves: skim each one (its opening pages and its Summary section) so the objectives match the real content. Don't read whole chapters here.

Write `course/syllabus.md` in **English**:

```
# <Book title>: Course Syllabus
Source: <author>, <edition/year> · <n> lessons · generated <date>

## Course goals
3-6 bullets: what the learner can do after the course.

## Prerequisites
What the reader should already know.

## Module <k>: <Part title>     (one module per book part; a single module if the book has no parts)
<2-3 sentences: what the module covers and why it matters>

### Lesson <NN>: <chapter title>
- Source: chapter <n>, PDF pages <a>-<b>, ~<words> words, file `chapters/<file>`
- Lesson folder: `course/<NN>-<slug>/`
- Learning objectives: 4-7 bullets, each starting with a measurable verb (explain, compare, choose, design, calculate...)
- Key topics: the chapter's main sections, as a short list
- Depends on: earlier lessons whose concepts this one uses
- Estimated study time: <h>

## Suggested study plan
Order, pace, and which lessons can be skipped or merged.
```

Rules:
- One lesson per chapter by default. If a chapter has more than ~25k words, propose splitting it into parts a/b at a natural section boundary, and record the page range of each part.
- Use the lesson folder name `NN-<chapter-file-slug>` (the same NN as the chapter file), so `/book-lesson` can find it.
- Use only chapters that are really in the PDF. Don't invent ones the edition lacks.

Then **stop**. Show the user the module/lesson outline and ask them to review it (adjust, merge, skip). Generate no lessons yet.
