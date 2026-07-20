# Script Validation — Launcher Updates

This document describes the tests performed after updating the three pipeline
launcher scripts (`pipeline/run_pipeline.bat`, `pipeline/run_pipeline.ps1`,
`pipeline/run_pipeline.sh`) to work with the repackaged project structure. No
Python code and no documentation files were modified for this change — only
the three launcher scripts.

## What changed in each script

All three scripts got the same two kinds of edits, nothing else:

1. **Self-locate and move to the project root** before doing anything else,
   so the script works regardless of the directory it's launched from:
   - `.bat`: `cd /d "%~dp0.."`
   - `.ps1`: `$ProjectRoot = Split-Path -Parent $PSScriptRoot; Set-Location $ProjectRoot`
   - `.sh`: `SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"; PROJECT_ROOT="$(dirname "$SCRIPT_DIR")"; cd "$PROJECT_ROOT"`
2. **Updated every path referenced after that point** to match the new
   layout (`pipeline/` and `knowledge/` and `output/` all now siblings at the
   project root, instead of everything living in one flat folder):
   - `requirements.txt` → `pipeline/requirements.txt`
   - `main.py --all` → `pipeline/main.py --input knowledge --output output --all`
   - `claude_skill/` (in status messages) → `output/claude_skill/`
   - `logs/errors.log` (in the failure message) → `output/logs/errors.log`

No other lines were changed: the Python-availability check, the
markitdown-availability check, the error-handling branches, and all
messaging/formatting are exactly as they were in the original scripts.

## Tests performed

### 1. `run_pipeline.sh`, invoked from the project root

```
cd Claude-Skill-Generator-v1
bash pipeline/run_pipeline.sh
```

**Result:** all 5 stages completed — `Conversion: 14 succeeded, 0 failed`,
`Cleaning: 14 succeeded, 0 failed`, `Structuring: 14 succeeded, 0 failed`,
`Indexing: [OK] Complete`, `Skill: [OK] Built` — followed by the
"Pipeline Complete!" message correctly pointing at `output/claude_skill/`.
`output/claude_skill/` ended up with 18 files (`SKILL.md`, `README.md`,
`INDEX.md`, `index.json`, 14 structured documents), matching the packaged
skill exactly.

**Caveat found (pre-existing, not caused by this change):** this script
prefers `python3` over `python` when both are found in `PATH`
(`if command -v python3 ...; then PYTHON_CMD="python3"`). On this Windows
machine, `python3` resolves to a non-functional Windows Store
app-execution-alias stub (`AppData\Local\Microsoft\WindowsApps\python3.exe`),
while the real interpreter is only aliased as `python`. This selection logic
already existed in the script before this task and was not touched — it is
an environment-specific Windows quirk, not a defect introduced by the path
fix. To verify the actual fix (path resolution and the `main.py` invocation)
independent of this quirk, the script was also run with the WindowsApps
stub directory excluded from `PATH`, which lets the script's own existing
fallback logic select `python` — under that condition the run succeeded
exactly as described above.

### 2. `run_pipeline.bat`, invoked from the project root

```powershell
Set-Location Claude-Skill-Generator-v1
& "pipeline\run_pipeline.bat"
```

**Result:** completed successfully. Because `output/markdown`,
`output/clean_markdown`, and `output/structured` already contained all 14
files from the previous test (the pipeline's existing skip-if-exists
behavior), this run's Conversion/Cleaning/Structuring stages had nothing new
to do and were correctly omitted from the summary (matches `main.py`'s own
existing behavior of only printing a stage line when it processed
something) — Indexing and Skill still ran (they always do) and both
reported success, and the script reached its final `pause` prompt (i.e., no
error branch was taken).

### 3. `run_pipeline.ps1`, invoked from the project root

```powershell
Set-Location Claude-Skill-Generator-v1
& "pipeline\run_pipeline.ps1"
```

**Result:** Python was correctly detected (`Found: Python 3.13.7` — this
script only ever calls the bare `python` command, so it was not affected by
the `python3` stub issue above), the pipeline ran and reported
`Pipeline Complete!`, and the "next steps" message correctly pointed at
`output/claude_skill/`.

**Caveat found (testing-harness artifact, not a real-world issue):** the
final `Read-Host "Press Enter to exit"` raised
`PSInvalidOperationException: Windows PowerShell is in NonInteractive mode`.
This happens only because this test tool runs PowerShell with
`-NonInteractive` and no attached console — it occurs *after* the pipeline
had already completed and printed its success message, so it has no effect
on the pipeline's outcome. A user running this script normally, from an
interactive terminal, would see `Read-Host` wait for Enter as originally
designed; this line was not modified.

### 4. Bonus: CWD-independence check (beyond what was required)

To confirm the self-location logic makes the scripts robust no matter where
they're launched from (not just "from the project root"), `run_pipeline.sh`
was also invoked with the shell's working directory set to an unrelated
folder (the user's home directory), using the script's full path:

```bash
cd ~
bash /path/to/Claude-Skill-Generator-v1/pipeline/run_pipeline.sh
```

**Result:** succeeded identically — the script correctly resolved its own
location, moved to the project root, and ran the pipeline to completion.

## Post-test cleanup

Running the pipeline for real (required to genuinely verify the launchers,
rather than only reading the code) recreated `output/markdown/`,
`output/clean_markdown/`, `output/structured/`, `output/logs/`,
`output/knowledge_index.md`, and `output/knowledge_index.json`, plus a
`pipeline/__pycache__/` from Python importing the pipeline modules. None of
these are part of the release package (see `RELEASE_NOTES.md`), so they were
deleted after testing. `output/claude_skill/` was left in place and
re-verified afterward: 18 files, correct `SKILL.md` frontmatter, `INDEX.md`
still correctly grouped under its 6 category headings — identical in
substance to the packaged skill before testing began (the pipeline is
deterministic given the same `knowledge/` input, so regenerating it during
these tests changed nothing).

## What was not changed

- No `.py` file was modified.
- No documentation file (`README.md`, `RELEASE_NOTES.md`, anything under
  `docs/`) was modified. One consequence of this: the note in the root
  `README.md` describing the launcher-script path limitation now describes
  a limitation that has been fixed. That note was left as-is because
  updating documentation was out of scope for this task.
- The pre-existing `python3`-preference logic in `run_pipeline.sh` was left
  untouched, per "do not modify any Python code" and "make them work with
  the new project structure" (a path fix, not an interpreter-detection
  fix). It is called out above as an environment-specific caveat observed
  during testing, not something this task fixed.
