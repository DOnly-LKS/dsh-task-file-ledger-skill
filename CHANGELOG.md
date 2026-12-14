# Changelog

All notable changes to this project are documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.1.0/),
and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [Unreleased]

## [0.3.0] - 2026-12-07

Makes the skill safe to install on macOS and Linux. The ledger and the delivery checklist were always
platform independent, but the deletion step was written for Windows only and the body invited the agent to
"use an equivalent method" elsewhere — which in practice invites a permanent `rm`. That invitation is gone.

### Changed

- **Automatic deletion is now explicitly Windows-only.** On every other platform the agent records, asks,
  and then keeps every file, reporting that cleanup is unsupported on this platform.
- **A hard ban on unrecoverable deletion** is added to 安全红线 and to the platform gate: no `rm`, `del`,
  `Remove-Item`, `shutil.rmtree`, no `osascript`, no `mv` into a trash directory used as a workaround.
- **A failed delete now means stop and report**, not "try another way". The body says so in both the gate
  and 安全红线.
- The old wording "其他平台请改用等价的可恢复删除方式" is removed; it delegated the decision to the agent,
  which is exactly how a permanent delete gets improvised.
- `compatibility` now separates the two promises: ledger and checklist on Windows / macOS / Linux,
  automatic cleanup on Windows only.
- `description` states the platform boundary up front, so the constraint binds before the body loads.
- The display template no longer uses `C:\...` example paths, and notes that a filename containing `|` or a
  newline (legal on macOS/Linux) must be escaped or rewritten so the markdown table does not break.
- Deletion instructions now require resolving symlinks, junctions and 8.3 short names before comparing
  paths, instead of relying on plain string prefixes.

### Notes

- macOS / Linux cleanup is a known limitation, not a defect. Enabling it requires the system trash API
  (`NSFileManager.trashItem`, or the `trash` CLI which calls the same interface) **and** a post-delete check
  that the original path is gone. Until both hold, those platforms stay record-only.

## [0.2.0] - 2026-12-07

Fixes a behavioural drift: real-world use showed the agent steering users toward deleting process files,
which contradicts the skill's purpose. The ledger records and presents; it does not advocate cleanup.

### Changed

- **Deletion is now explicitly the user's decision, never the agent's suggestion.** The category table no
  longer pre-marks Process files as deletable ("是"); it now reads "仅由用户决定" / "user decides".
- **The delivery checklist no longer flags files as "suggested for deletion".** Step 2 previously instructed
  the agent to mark 建议删除的过程文档, which pushed cleanup on every delivery. It now requires plain
  fact-statement only.
- **The follow-up sentence "告知用户可随时说『清理本任务过程文档』" is removed.** It kept nudging the user
  toward cleanup after they had already declined.
- **The question is now standardised and neutral**: "本次有 N 个过程文档，是否需要清理？（是 / 否）", with
  explicitly equal options and an explicit ban on "建议清理" / "顺便清理掉" phrasing.
- `description` now states the non-advocacy rule in the trigger text itself, so the behaviour is set before
  the body loads.
- Added a "核心原则：只记录，不替用户做主" section at the top of the body, and a matching line in 安全红线.
- README updated in both languages to describe the neutral-question behaviour.

### Added

- `scripts/validate_skill.py` — checks `SKILL.md` frontmatter rules (name format and length, description
  length, required fields), required files, and the 500-line body guideline.
- `.github/workflows/validate.yml` — runs the validator on every push and pull request.
- `README.md` in English and Chinese, covering problem statement, categories, install, usage, requirements
  and repository layout.
- `.gitignore`.

### Migration notes

No action needed for existing installs beyond `git pull`. Behaviour changes immediately for any session that
loads the skill after the update; earlier sessions keep the old prompt semantics.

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

[Unreleased]: https://github.com/DOnly-LKS/dsh-task-file-ledger-skill/compare/v0.3.0...HEAD
[0.3.0]: https://github.com/DOnly-LKS/dsh-task-file-ledger-skill/compare/v0.2.0...v0.3.0
[0.2.0]: https://github.com/DOnly-LKS/dsh-task-file-ledger-skill/compare/v0.1.0...v0.2.0
[0.1.0]: https://github.com/DOnly-LKS/dsh-task-file-ledger-skill/releases/tag/v0.1.0
