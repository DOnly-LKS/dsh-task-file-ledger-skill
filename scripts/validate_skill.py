#!/usr/bin/env python3
"""Validate SKILL.md against the Agent Skills specification and this repo's conventions.

Usage:
    python scripts/validate_skill.py [skill_dir]

Defaults to the repository root. Exit code 0 when every check passes, 1 otherwise.
Standard library only — no dependencies to install.
"""

from __future__ import annotations

import re
import sys
from pathlib import Path

NAME_RE = re.compile(r"^[a-z0-9]+(-[a-z0-9]+)*$")
SEMVER_RE = re.compile(r"^\d+\.\d+\.\d+$")
NESTED_KV_RE = re.compile(r'([A-Za-z0-9_-]+):\s*("[^"]*"|\'[^\']*\'|[^\s]+)')

MAX_NAME_LEN = 64
MAX_DESCRIPTION_LEN = 1024
MAX_COMPATIBILITY_LEN = 500
MAX_BODY_LINES = 500

REQUIRED_FILES = ["SKILL.md", "README.md", "CHANGELOG.md", "LICENSE"]


class Validator:
    def __init__(self, skill_dir: Path) -> None:
        self.root = skill_dir
        self.errors: list[str] = []
        self.warnings: list[str] = []
        self.notes: list[str] = []
        self.body_start = 0

    def error(self, message: str) -> None:
        self.errors.append(message)

    def warn(self, message: str) -> None:
        self.warnings.append(message)

    def note(self, message: str) -> None:
        self.notes.append(message)

    # -- frontmatter ---------------------------------------------------------

    def parse_frontmatter(self, text: str) -> dict[str, str] | None:
        if not text.startswith("---\n"):
            self.error("SKILL.md must start with a YAML frontmatter block ('---')")
            return None

        end = text.find("\n---", 4)
        if end == -1:
            self.error("SKILL.md frontmatter is not closed with '---'")
            return None

        block = text[4:end]
        data: dict[str, str] = {}
        key: str | None = None
        collecting: list[str] = []

        for raw in block.splitlines():
            if not raw.strip() or raw.lstrip().startswith("#"):
                continue

            top = re.match(r"^([A-Za-z0-9_-]+):(.*)$", raw)
            if top:
                if key is not None:
                    data[key] = _join(collecting)
                key = top.group(1)
                collecting = [top.group(2)]
                continue

            if raw.startswith((" ", "\t")):
                collecting.append(raw)
                continue

            self.warn(f"frontmatter line not understood, ignored: {raw!r}")

        if key is not None:
            data[key] = _join(collecting)

        self.body_start = end + 4
        return {k: _unwrap(v) for k, v in data.items()}

    # -- checks --------------------------------------------------------------

    def check_required_files(self) -> None:
        for name in REQUIRED_FILES:
            if not (self.root / name).is_file():
                self.error(f"missing required file: {name}")

    def check_name(self, meta: dict[str, str]) -> None:
        name = meta.get("name")
        if not name:
            self.error("frontmatter 'name' is required")
            return

        if len(name) > MAX_NAME_LEN:
            self.error(f"'name' is {len(name)} chars, limit is {MAX_NAME_LEN}")

        if not NAME_RE.match(name):
            self.error(
                " 'name' must be lowercase letters, digits and single hyphens "
                f"(no leading/trailing hyphen, no consecutive hyphens): got {name!r}"
            )

        self.note(f"name = {name}")

        dir_name = self.root.name
        if dir_name == name:
            self.note("directory name matches 'name'")
            return

        # A clone target directory must equal 'name'. The repository root is a
        # distribution container whose own name may differ, so relax there and
        # instead prove the documented install command names the directory.
        if (self.root / ".git").exists():
            readme = self.root / "README.md"
            documented = readme.is_file() and f"/{name}" in readme.read_text(
                encoding="utf-8-sig"
            )
            if documented:
                self.note(
                    f"repository container {dir_name!r}; README installs into {name!r}"
                )
            else:
                self.error(
                    f"README does not document cloning into a {name!r} directory, "
                    "so an install would produce a directory whose name mismatches 'name'"
                )
        else:
            self.error(
                f"directory name {dir_name!r} must equal 'name' {name!r} — rename the "
                f"skill directory to {name!r}"
            )

    def check_description(self, meta: dict[str, str]) -> None:
        description = meta.get("description")
        if not description:
            self.error("frontmatter 'description' is required")
            return

        if len(description) > MAX_DESCRIPTION_LEN:
            self.error(
                f"'description' is {len(description)} chars, limit is {MAX_DESCRIPTION_LEN}"
            )

        if len(description) < 40:
            self.warn(
                f"'description' is only {len(description)} chars — it is the sole trigger "
                "signal, so say both what the skill does and when to use it"
            )

        self.note(f"description = {len(description)} chars")

    def check_optional(self, meta: dict[str, str]) -> None:
        license_name = meta.get("license")
        if not license_name:
            self.warn("no 'license' field in frontmatter (optional but recommended)")
        else:
            self.note(f"license = {license_name}")

        compatibility = meta.get("compatibility")
        if compatibility and len(compatibility) > MAX_COMPATIBILITY_LEN:
            self.error(
                f"'compatibility' is {len(compatibility)} chars, "
                f"limit is {MAX_COMPATIBILITY_LEN}"
            )

    def check_body(self, text: str) -> None:
        body = text[self.body_start :]
        lines = [line for line in body.splitlines() if line.strip()]

        if not body.strip():
            self.error("SKILL.md has an empty body")
            return

        if len(lines) > MAX_BODY_LINES:
            self.warn(
                f"body has {len(lines)} non-empty lines, above the {MAX_BODY_LINES}-line "
                "guideline — consider moving detail into references/"
            )

        self.note(f"body = {len(lines)} non-empty lines")

        # A skill that asks the user something must stay safe when nobody answers.
        if "ask_user_question" in body and "视为" not in body and "treated as" not in body:
            self.warn(
                "body mentions asking the user but has no 'silence means no' rule — "
                "unattended sessions must not delete anything"
            )

    def check_version_consistency(self, meta: dict[str, str]) -> None:
        changelog = self.root / "CHANGELOG.md"
        if not changelog.is_file():
            return

        nested = dict(NESTED_KV_RE.findall(meta.get("metadata", "")))
        version = _unwrap(nested.get("version", "")) or meta.get("version", "")

        if not version:
            self.error("metadata.version is required once CHANGELOG.md exists")
            return

        if not SEMVER_RE.match(version):
            self.error(f"metadata.version {version!r} is not MAJOR.MINOR.PATCH")
            return

        text = changelog.read_text(encoding="utf-8-sig")
        released = re.findall(r"^## \[(\d+\.\d+\.\d+)\]", text, re.MULTILINE)

        if not released:
            self.warn("CHANGELOG.md has no released version headings yet")
            return

        if version not in released:
            self.error(
                f"metadata.version {version!r} has no matching '## [{version}]' heading "
                f"in CHANGELOG.md (found: {', '.join(released)})"
            )
            return

        if released[0] != version:
            self.error(
                f"CHANGELOG.md newest release is {released[0]!r} but metadata.version is "
                f"{version!r} — bump them together"
            )
            return

        self.note(f"version {version} matches CHANGELOG.md")

    # -- driver --------------------------------------------------------------

    def run(self) -> int:
        skill_md = self.root / "SKILL.md"
        if not skill_md.is_file():
            print(f"FAIL  {skill_md} does not exist", file=sys.stderr)
            return 1

        # utf-8-sig: a BOM written by a Windows editor would otherwise push the
        # opening '---' off position 0 and fail the frontmatter check outright.
        text = skill_md.read_text(encoding="utf-8-sig").replace("\r\n", "\n")

        self.check_required_files()

        meta = self.parse_frontmatter(text)
        if meta is None:
            report(self)
            return 1

        self.check_name(meta)
        self.check_description(meta)
        self.check_optional(meta)
        self.check_body(text)
        self.check_version_consistency(meta)

        report(self)
        return 0 if not self.errors else 1


def _unwrap(value: str) -> str:
    value = value.strip()
    if len(value) >= 2 and value[0] == value[-1] and value[0] in "\"'":
        return value[1:-1]
    return value


def _join(parts: list[str]) -> str:
    joined = " ".join(part.strip() for part in parts if part.strip())
    # Folded ('>') or literal ('|') YAML scalars leave the indicator in front.
    return re.sub(r"^[>|][+-]?\s*", "", joined).strip()


def report(v: Validator) -> None:
    for line in v.notes:
        print(f"  ok    {line}")

    for line in v.warnings:
        print(f"  WARN  {line}")

    for line in v.errors:
        print(f"  FAIL  {line}", file=sys.stderr)

    status = "FAILED" if v.errors else "PASSED"
    print(
        f"\n{status}: {len(v.errors)} error(s), {len(v.warnings)} warning(s), "
        f"{len(v.notes)} check(s) passed"
    )


def main() -> int:
    if len(sys.argv) > 2:
        print("usage: python scripts/validate_skill.py [skill_dir]", file=sys.stderr)
        return 2

    root = Path(sys.argv[1] if len(sys.argv) == 2 else Path(__file__).resolve().parent.parent)
    return Validator(root).run()


if __name__ == "__main__":
    sys.exit(main())
