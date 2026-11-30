# Changelog

All notable changes to this project are documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.1.0/),
and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [Unreleased]

### Added

- `scripts/validate_skill.py` — checks `SKILL.md` frontmatter rules (name format and length, description
  length, required fields), required files, and the 500-line body guideline.
- `.github/workflows/validate.yml` — runs the validator on every push and pull request.
- `README.md` in English and Chinese, covering problem statement, categories, install, usage, requirements
  and repository layout.
- `.gitignore`.

### Changed

- `SKILL.md` gains the optional frontmatter fields `license`, `compatibility`, and
  `metadata` (`author`, `version`, `repository`) so non-DSH clients can read it. **No behavioural change** —
  the trigger conditions, categories, delivery flow and deletion rules are byte-for-byte identical to 0.1.0.
- `devlog.md` is superseded by this file, converted to Keep a Changelog format.

## [0.1.0] - 2026-11-30

First public release. The skill itself was written and verified on 2026-11-10; this release packages it as
an open-source repository.

### Added

- Global skill `task-file-ledger`: a classified, per-file ledger for any task that creates, edits, moves,
  renames or deletes files.
- Six categories — Input, Modified, Process, Result, Indirect, Deleted — with a delete policy per category.
- A mandatory delivery checkpoint: verify every ledger path against disk, show the full table with counts,
  and ask a two-option question before deleting anything.
- Recycle-Bin deletion on Windows, executed path by path with `-LiteralPath` semantics, after per-path
  checks (exists, belongs to this task, classified Process, not a root / home / system directory or `.git`,
  not a symlink pointing outside).
- Safety rules: no deletion without an explicit "yes"; silence, timeout or a missing answerer counts as
  "no"; Input, Modified and Result files never enter a bulk-delete range; a file that changed category
  keeps its final classification with a note.

### Decisions

- **Bulk-generated output is only registered at directory level.** Dependencies and build caches are
  recorded as one Indirect entry, never deleted by default. Keeps the ledger readable and avoids
  catastrophic misses.
- **Deletion goes to the Recycle Bin, not a permanent delete.** Permanent deletion only on a separate
  explicit request.
- **The question is asked at every delivery checkpoint,** not once per session, so leftovers from follow-up
  requests get cleaned up too.
- **The ledger lives in the conversation, not on disk.** No extra files for the skill to manage; the path
  list is re-verified against disk at each checkpoint.
- **No `scripts/` or `references/` in the runtime skill.** The body is self-contained and the deletion
  snippet was tested; scripts would add `<SKILL_DIR>` resolution and extra failure points. Revisit if batch
  deletion, dry-run or a JSON ledger is needed.
- **No delete question when there is nothing to delete.** Show the table, state that there are no
  deletable process files, and move on.
- **Unattended sessions keep everything.** A scheduled task or a session with no answerer is treated as
  "no", and the outcome is reported.

### Verification

- 2026-11-10, on Windows in a `workspace-write` sandbox:
  `Microsoft.VisualBasic.FileIO.FileSystem::DeleteFile(..., SendToRecycleBin)` returned `recycle_ok=True`
  and `exists_after=False`.
- Skill directory structure checked: `SKILL.md` loads, frontmatter `name` and `description` are complete.

### Known limitations / possible follow-ups

Carried over from the author's original `devlog.md` so they are not lost. None of these are implemented yet.

- **Batch deletion, dry-run or JSON output**: if needed, extract `scripts/recycle.ps1` and reference it via
  `<SKILL_DIR>` rather than keeping PowerShell inline in `SKILL.md`.
- **Classification edge cases**: if disputes over category boundaries become common, add
  `references/classification-examples.md` covering cases such as "draft promoted to deliverable",
  "command-generated artifact" and "file outside the workspace".
- **Cross-session ledger persistence**: if a ledger must survive across sessions, evaluate a
  write-to-disk scheme (a workspace `.task-ledger/` directory, or a global directory outside the workspace).

[Unreleased]: https://github.com/DOnly-LKS/dsh-task-file-ledger-skill/compare/v0.1.0...HEAD
[0.1.0]: https://github.com/DOnly-LKS/dsh-task-file-ledger-skill/releases/tag/v0.1.0
