# Changelog

All notable changes to this project are documented here. This entry covers the
implementation of the four **High Priority** fixes and the one **Skill quality**
fix identified in [REVIEW.md](REVIEW.md). No other behavior was changed, and no
new features were introduced — every change below is a correctness/quality fix
to existing pipeline behavior.

After each code fix, the affected pipeline stages (`--clean --structure --index
--skill`) were re-run with `--force` so the on-disk deliverables
(`clean_markdown/`, `structured/`, `knowledge_index.{md,json}`, `claude_skill/`)
reflect the fixes. `--convert` was not re-run since `converter.py` was not
touched and `markdown/` was already up to date.

---

## `indexer.py` — Fix incorrect `source_file` values (REVIEW.md §6, §9 #1)

**Problem:** `generate_index()` computed each document's original source path
with:
```python
source_file = self.config.input_folder / relative_path.with_suffix(
    next((ext for ext in self.config.supported_extensions), ".pdf")
)
```
`next(iter(a_set))` returns an arbitrary element of an unordered Python `set`,
so every entry in `knowledge_index.json`/`knowledge_index.md` claimed the same
essentially-random extension (`.xlsx` in the last run) regardless of what the
real source file was. Every one of the 14 "Source:" citations in the index was
wrong.

**Fix:** Added `KnowledgeIndexer.resolve_source_file()`, which reconstructs the
original file by trying every extension in `supported_extensions` against the
input folder and returning the first one that actually exists on disk, instead
of guessing. `generate_index()` now calls this method.

Extensions are appended via plain string concatenation
(`str(base) + ext`) rather than `Path.with_suffix(ext)`. This matters for at
least one file in this corpus, `Your Training Program.docx (1) (4).pdf`, whose
*stem* itself contains a literal `.docx` substring — `Path.with_suffix()`
parses `.docx (1) (4)` as "the suffix" and replaces the whole thing, producing
the wrong path (`Your Training Program.pdf`, which doesn't exist). Plain string
concatenation avoids that misparse.

**Why:** The generated `SKILL.md` explicitly promises Claude will "cite
sources" and information will be "traceable and verifiable" — a source
citation that is silently wrong on every single document undermines that
promise and was the single highest-priority correctness bug found in review.

**Verified:** All 14 `source_file` entries in the regenerated
`knowledge_index.json` now point to files that exist under `knowledge/`
(confirmed programmatically after the fix).

---

## `indexer.py` — Generate real document topics (REVIEW.md §6, §9 #2)

**Problem:** `extract_topics()` scanned the **structured** document (the
pipeline's own output) for `## `-level headers. But every structured document
has the same fixed set of section headers added by `structurer.py` (`##
Summary`, `## Core Concepts`, `## Definitions & Glossary`, `## Keywords`, `##
References`, `## Related Documents...`, `## Full Content`). Since none of the
sampled source documents had their own subheadings, every "Topics" field in
the index was just a subset of the structurer's own meta-vocabulary — metadata
about the pipeline's output format, not information about what the document
covers.

**Fix:** Added `_extract_list_section()`, a helper that pulls the bullet-list
items from a *named* section of the structured document. `extract_topics()`
now:
1. Looks for a `## Main Topics` section first — these are the *original
   document's own* level-2 headers (extracted by `structurer.py`'s
   `extract_main_topics()` from the source content before any structuring
   headers were added), so when present they are genuinely the author's own
   topics.
2. Falls back to the `## Core Concepts` section — statistically-derived noun
   phrases pulled from the document's actual text — when the document has no
   headers of its own.

Neither source can ever return the structurer's own fixed section names,
because it only reads bullet items *inside* a specifically named section, not
header text in general.

**Why:** "Topics" is meant to help a reader (or Claude) understand what a
document is about at a glance; presenting the pipeline's internal formatting
labels as if they were content topics made this field actively useless.

**Trade-off (documented, not fixed further):** For documents with no
subheadings and few repeated noun phrases, the result is an empty topics list
rather than fabricated data (e.g. "Improving Everyday" → `[]`). This is
intentional — an empty list is honest; the old behavior of always showing 6-8
fake "topics" was not.

---

## `cleaner.py` — Paragraph reconstruction (REVIEW.md §3, §9 #3)

**Problem:** MarkItDown's PDF extraction for this corpus emits one sentence
*fragment* per line (not even full sentences — mid-sentence wraps), separated
by exactly one blank line between every single line. `cleaner.py`'s existing
`_reduce_blank_lines` only collapses runs of **3+** blank lines down to 2, so
it never fired on this single-blank-line pattern. `markdown/` and
`clean_markdown/` were byte-for-byte identical for every document sampled —
the cleaning stage was a no-op, and every downstream stage (sentence
splitting, TF-IDF, summary generation, definition/rule/example detection) was
operating on fragments instead of real sentences.

**Fix:** Added `MarkdownCleaner._reconstruct_paragraphs()`, a new pass in
`clean_text()` (inserted after header normalization, before blank-line
reduction — see ordering note below) that:
- Buffers consecutive plain-text lines and joins them with a single space.
- Flushes the buffer into one output line whenever the accumulated text ends
  in sentence-terminal punctuation (`.`, `!`, `?`, optionally followed by a
  closing quote/paren).
- Never reorders, adds, or removes any word — it only changes *where line
  breaks fall*.
- Leaves Markdown structure untouched via `_is_structural_line()`: headers,
  list items, blockquotes, table rows, code fences (tracked so interior lines
  are never merged), horizontal rules/setext underlines, and bare URLs all
  pass through as their own line, unmerged.
- Keeps the document's first content line (its title, by the same "first
  non-empty line" convention `structurer.py`/`indexer.py` already rely on) on
  its own line, even though titles rarely end in sentence-terminal
  punctuation — otherwise the title would be merged into the opening
  paragraph and corrupt every downstream title extraction (this was caught
  and fixed during implementation; see "Regression caught during
  implementation" below).

**Ordering:** The new pass runs *after* `_normalize_headers()` so that
setext-style header detection (`Title` + `===`/`---` on the following line)
keeps operating on the original, untouched line adjacency exactly as before —
avoiding any behavior change to header detection. It runs *before*
`_reduce_blank_lines()` so the existing blank-line cap still applies
normally to whatever blank lines remain.

**Why:** This was identified as the single highest-leverage fix in the
review — it directly improves human/LLM readability of every document and
is the root cause behind fragmented "Full Content" sections and
degraded sentence-level extraction throughout `structurer.py`.

**Known trade-off (documented, not solved further):** The source PDFs use a
single blank line as a generic line separator (not specifically a paragraph
marker), so there is no reliable signal in this corpus for where the
*author's* original paragraph breaks were. This fix reconstructs at the
**sentence** level (one complete sentence per output line) rather than
attempting to recover exact original paragraph boundaries, which would
require guessing. This is a safe, meaning-preserving, well-defined
improvement — "one fragment per line" → "one full sentence per line" — but it
does not exactly reproduce the source PDF's paragraph layout. Reference-list
lines (e.g. a bare URL followed by the next citation) may also merge together
somewhat awkwardly since there's no structural signal separating adjacent
bibliography entries; no words are altered, only their line grouping.

**Regression caught during implementation:** An early version of this fix
merged the document's title line into the following paragraph (since titles
typically have no trailing punctuation), which corrupted `structurer.py`'s and
`indexer.py`'s "first non-empty line" title-extraction fallback (e.g. `#
Wireless Networks It is important to have a structured approach...` instead of
`# Wireless Networks`). This was caught by inspecting the regenerated output
before finishing, and fixed by special-casing the first content line to always
stay on its own line.

---

## `structurer.py` — Exclude URLs, citations, bibliography entries, and pronouns from definitions (REVIEW.md §4, §9 #4)

**Problem:** `SemanticExtractor.detect_definitions()` pattern-matched any
sentence containing `" is "`, `" refers to "`, or `" means "` and treated the
text *before* the match as a glossary "term" with no validation. On this
corpus of first-person reflective essays, this frequently produced glossary
entries whose "term" was a bare pronoun or a discourse-marker-led clause
fragment, e.g.:
- `**it**: also possible that that small company has legacy devices...`
- `**so it**: something that I would review to be able to implement...`
- `**however their main purpose**: that there is a quality in the service...`
- `**another**: summarizing, which involves presenting the original work...`

These were presented to Claude as if they were real defined terms, directly
undermining the skill's own "never invent information" / "only cite verified
content" guidance — Claude could accurately cite a fabricated pseudo-term.

**Fix:**
1. **Bibliography/citation filtering**, applied before pattern matching:
   - Expanded the existing keyword-based skip list to also catch `"retrieved
     from"` and `"available at"` (common reference-list phrasing), in
     addition to the existing `"bibliography"`, `"isbn"`, `"doi"`, `"et al"`.
   - Added `_CITATION_PATTERN`, a regex matching APA/MLA-style
     `Lastname, F. (YEAR)` citations (e.g. `Johnson-Groh, M. (2016)`), and
     skip any sentence starting with that pattern.
   - Added an explicit `"http"` / `"www."` substring check so a sentence
     containing a URL fragment can never become a definition (in addition to
     `extract_sentences()`'s existing URL stripping, which already removes
     full `http(s)://...` URLs from sentence text before this stage runs).
2. **Term validation**, applied to every candidate term (`_is_valid_definition_term()`):
   - Rejects any term whose first *or* last word is a pronoun (including the
     existential/dummy pronouns "there"/"here", as in "there is a grid...").
     Checking both ends of the term matters because English syntax often puts
     the real pronoun subject immediately before "is"/"means"/"refers to"
     (`"...specifically, it is essential..."` → term = `"specifically, it"`),
     not only at the very start.
   - Rejects any term that (after stripping punctuation) starts with a
     discourse marker/transition word (`"however"`, `"another"`, `"the
     first"`, `"in conclusion"`, `"with this"`, etc.) — these signal a
     mid-argument clause fragment, not a term being defined.
   - Rejects any term longer than 6 words, since a real glossary term is a
     short noun phrase, not a full clause.

All three of `detect_definitions()`'s existing patterns (`" is "`, `" refers
to "`, `" means "`) now run every candidate term through this validation
before accepting it. No other extraction method (`detect_rules`,
`detect_procedures`, `detect_examples`, etc.) was touched — the review scoped
this fix to definitions specifically.

**Why:** Definitions are presented in the skill's output as authoritative
glossary entries; pronoun/citation-anchored fragments are not definitions and
actively mislead a reader (human or Claude) into treating a sentence fragment
as a defined term.

**Verified:** Across all 14 documents, glossary entries inside `##
Definitions & Glossary` sections dropped from double digits per document in
several sampled files (e.g. Wireless Networks had at least 10 before the fix)
to a **corpus-wide total of 7**, all of which are now anchored on real content
words rather than bare pronouns or citation fragments (spot-checked after
regeneration).

**Known trade-off (documented, not solved further):** A small number of
remaining terms are still imperfect (e.g. `"for this, an example"`, `"get
that creativity flowing creative flow"` — the latter a title/first-sentence
merge from `extract_sentences()`, a pre-existing characteristic of that
method, not something introduced by this fix). These do not fall into the
four excluded categories the task specified (URLs, citations, bibliography,
pronouns), so they were left as-is rather than expanding the filter's scope
beyond what was requested.

---

## `skill_builder.py` — Add YAML frontmatter to `SKILL.md`

**Problem:** The generated `SKILL.md` started directly with `# Document
Knowledge Base Skill` and had no YAML frontmatter. Anthropic's Agent Skills
convention expects a `SKILL.md` to begin with a `---`-delimited frontmatter
block containing (at minimum) `name` and `description` fields, so the skill
can be discovered and its description read without loading the full body.
Without this, the generated artifact works fine as a document a user manually
pastes into a conversation, but is not recognizable as an installable/
discoverable Skill package by tooling that scans for skills.

**Fix:** `generate_skill_md()` now prepends:
```yaml
---
name: document-knowledge-base
description: Answers questions using a curated knowledge base of documents that have been converted to Markdown, cleaned, and structured for LLM consumption. Use when the user asks questions about, requests summaries of, or needs information, procedures, definitions, or FAQs from the documents in this knowledge base.
---
```
before the existing `# Document Knowledge Base Skill` heading. No other
content in `SKILL.md` was changed.

**Why:** Brings the generated deliverable in line with the standard Agent
Skills packaging format, so it can actually function as a Skill rather than
only as a manually-pasted prompt.

---

## Regeneration

After all code changes, the pipeline was re-run (`python main.py --clean
--structure --index --skill --force`) to regenerate `clean_markdown/`,
`structured/`, `knowledge_index.md`, `knowledge_index.json`, and
`claude_skill/` from the fixed code. All 14 documents processed successfully
with 0 failures at every stage; `logs/errors.log` has no new entries from this
run.

## Explicitly out of scope

Per the task instructions, only the four High Priority items plus the SKILL.md
frontmatter were implemented. The following issues remain, exactly as
described in REVIEW.md, and were **not** touched:
- Keyword contamination in `indexer.py`'s `extract_keywords()` (scans the
  full structured document body, including meta-vocabulary like "similarity"
  from the cross-references section) — REVIEW.md §6, Medium priority.
- `detect_rules()` / `detect_procedures()` / `detect_examples()` over-triggering
  on non-prescriptive content — REVIEW.md §4, Low priority (#10).
- Documentation duplication across README/SETUP/QUICK_REFERENCE/PROJECT_SUMMARY
  — REVIEW.md §8, Medium priority (#7).
- Unused `nltk` dependency in `requirements.txt` — REVIEW.md §7, Low priority (#8).
- No log rotation for `logs/errors.log` — REVIEW.md §7, Low priority (#9).
- No automated test suite — REVIEW.md §7, Medium priority (#6).
