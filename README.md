# Claude Skill Generator v1

A Python pipeline that converts a folder of source documents (PDF, DOCX, PPTX,
XLSX, TXT, ...) into a ready-to-use **Claude Skill**: a cleaned, structured,
indexed Markdown knowledge base plus a `SKILL.md` that tells Claude how to use
it.

This folder is a **release-ready, self-contained copy** of the project. It
includes the pipeline source code, the original source documents it was run
against, and the Claude Skill that pipeline already generated from them — so
you can use the skill immediately, or re-run the pipeline yourself from
scratch.

## What this project does

Given a folder of source documents, the pipeline:

1. Converts each document to Markdown.
2. Cleans the Markdown (removes OCR artifacts, page numbers, fragmented
   line-wraps, and other PDF-conversion noise).
3. Structures each document into consistent sections (Summary, Core Concepts,
   Definitions & Glossary, Rules & Recommendations, Examples, Keywords, and
   more) using statistical text analysis — no external NLP services required.
4. Builds a searchable index (Markdown + JSON) of every document, grouped by
   category.
5. Packages everything into a `claude_skill/` folder — a `SKILL.md` with
   usage guidelines plus the full structured knowledge base — ready to hand
   to Claude.

## Project structure

```
Claude-Skill-Generator-v1/
├── pipeline/            Pipeline source code (run this)
│   ├── main.py           CLI entry point
│   ├── config.py         Configuration management
│   ├── logger.py         Logging
│   ├── converter.py      Stage 1: document -> Markdown
│   ├── cleaner.py        Stage 2: Markdown cleaning
│   ├── structurer.py     Stage 3: semantic structuring
│   ├── indexer.py        Stage 4: index generation
│   ├── skill_builder.py  Stage 5: Claude Skill packaging
│   ├── requirements.txt
│   └── run_pipeline.{bat,ps1,sh}   one-click convenience scripts
│
├── knowledge/            Original source documents (inputs), by category
│
├── output/
│   └── claude_skill/     The Claude Skill already generated from knowledge/
│       ├── SKILL.md       <- paste this into Claude
│       ├── README.md
│       ├── INDEX.md
│       ├── index.json
│       └── knowledge/     structured documents, grouped by category
│
├── docs/                 Project documentation (see below)
├── LICENSE                MIT
└── README.md              this file
```

`output/claude_skill/` is a complete, already-built Claude Skill — you do not
need to run anything to use it as-is (see "Using the skill right now" below).
`pipeline/` and `knowledge/` are included so the same result can be
reproduced, or regenerated after adding new documents.

## Complete workflow

```
knowledge/<category>/doc.pdf
        │
        ▼  Stage 1 - converter.py (MarkItDown)
   markdown/<category>/doc.md              (raw conversion)
        │
        ▼  Stage 2 - cleaner.py
   clean_markdown/<category>/doc.md        (noise removed, paragraphs rejoined)
        │
        ▼  Stage 3 - structurer.py
   structured/<category>/doc.md            (Summary, Concepts, Definitions, ...)
        │
        ├──▼  Stage 4 - indexer.py  ──▶  knowledge_index.md / knowledge_index.json
        │
        └──▼  Stage 5 - skill_builder.py ──▶ claude_skill/  (SKILL.md + INDEX.md +
                                              index.json + knowledge/)
```

`markdown/`, `clean_markdown/`, `structured/`, and `logs/` are intermediate
working folders created while the pipeline runs. They are not included in
this release package (see `RELEASE_NOTES.md`) — only the original inputs
(`knowledge/`) and the final deliverable (`output/claude_skill/`) are
packaged. Running the pipeline again will recreate them under whichever
`--output` folder you point it at.

## Installation

Requirements: Python 3.12+.

```bash
pip install -r pipeline/requirements.txt
```

This installs `markitdown[all]` (document conversion) and `scikit-learn`
(the statistical text analysis used for structuring).

## How to run

Because `knowledge/` sits next to `pipeline/` in this package (rather than
inside it), run `main.py` from the **root of this folder**
(`Claude-Skill-Generator-v1/`) and point it at both explicitly:

```bash
python pipeline/main.py --input knowledge --output output --all
```

This regenerates everything under `output/`: `output/markdown/`,
`output/clean_markdown/`, `output/structured/`, `output/logs/`,
`output/knowledge_index.{md,json}`, and `output/claude_skill/` (overwriting
the already-built skill with a freshly regenerated, equivalent one — the
pipeline's behavior is deterministic given the same `knowledge/` input).

You can also run individual stages:

```bash
python pipeline/main.py --input knowledge --output output --convert
python pipeline/main.py --input knowledge --output output --clean
python pipeline/main.py --input knowledge --output output --structure
python pipeline/main.py --input knowledge --output output --index
python pipeline/main.py --input knowledge --output output --skill
```

Or force a full rebuild:

```bash
python pipeline/main.py --input knowledge --output output --all --force
```

**Using `run_pipeline.bat` / `.ps1` / `.sh`:** these convenience scripts are
updated for this package's layout — each one locates its own folder, moves
to the project root automatically, and then runs the equivalent of
`python pipeline/main.py --input knowledge --output output --all` for you.
Run whichever matches your platform (double-click it, or invoke it by path)
from anywhere; it does not need to be launched from a specific directory:

```bash
# Windows (Command Prompt)
pipeline\run_pipeline.bat

# Windows (PowerShell)
pipeline\run_pipeline.ps1

# macOS / Linux
bash pipeline/run_pipeline.sh
```

This produces the same result as the manual command above, including
installing dependencies from `pipeline/requirements.txt` if needed.

For full stage-by-stage details, see `docs/ARCHITECTURE.md`.

## Generating a new Claude Skill

To rebuild the skill after adding, removing, or editing source documents:

1. Add your documents to `knowledge/<category>/` (create a new category
   subfolder if needed — any folder structure under `knowledge/` is
   preserved through every stage).
2. Run:
   ```bash
   python pipeline/main.py --input knowledge --output output --all
   ```
3. The refreshed skill is written to `output/claude_skill/`.

By default, already-converted/cleaned/structured files are skipped on
re-runs (only new or changed documents are processed); use `--force` to
reprocess everything, or `--no-skip` to reprocess only files whose source is
newer than its output.

## Using the skill right now

`output/claude_skill/` is already a complete, generated skill:

1. Open `output/claude_skill/SKILL.md`.
2. Copy its entire contents into a Claude conversation (or system prompt).
3. Ask questions about the documents — Claude will follow the guidelines in
   `SKILL.md` (cite sources, flag conflicts, never invent information) and
   can reference anything under `output/claude_skill/knowledge/`.
4. Use `output/claude_skill/INDEX.md` to see what's covered, grouped by
   category, before asking a question.

## Documentation

See `docs/` for the full project history and technical detail:

- `docs/ARCHITECTURE.md` — module-by-module system design and data flow
- `docs/SETUP.md` — detailed installation/setup walkthrough
- `docs/QUICK_REFERENCE.md` — command cheat sheet
- `docs/PROJECT_SUMMARY.md` — original project overview
- `docs/REVIEW.md` — full pipeline code/architecture review
- `docs/FINAL_REVIEW.md` — review of the generated Claude Skill itself
- `docs/VALIDATION.md` — verification of the fixes applied after both reviews
- `docs/CHANGELOG.md` — what changed in the pipeline code, and why
- `docs/README.md` — the original project README (technical reference,
  written from the perspective of working inside the original,
  non-repackaged project layout)

## License

MIT — see `LICENSE`.
