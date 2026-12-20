#!/usr/bin/env python3
"""Validate the skill repository's structure and metadata.

Checks:
  1. SKILL.md has YAML frontmatter with the required keys (name, description,
     version, license, last_reviewed) and a semver version.
  2. last_reviewed is a valid date and not older than --max-age-days (default 180).
  3. Every references/<file>.md mentioned in SKILL.md exists.
  4. Every file in references/ is routed to from SKILL.md (router completeness).
  5. Relative Markdown links in SKILL.md and README.md resolve to real files.
  6. Every eval in evals.md has a Pass and a Fail line.

Usage:
    python3 scripts/check_skill.py [--repo-root .] [--max-age-days 180]

Exit code 0 = all checks pass, 1 = at least one error. Stdlib only.
"""

from __future__ import annotations

import argparse
import datetime as dt
import re
import sys
from pathlib import Path

REQUIRED_KEYS = ("name", "description", "version", "license", "last_reviewed")
SEMVER = re.compile(r"^\d+\.\d+\.\d+$")
REF_TOKEN = re.compile(r"references/([A-Za-z0-9._-]+\.md)")
MD_LINK = re.compile(r"\]\(([^)#\s]+)\)")


def parse_frontmatter(text: str) -> dict[str, str]:
    lines = text.splitlines()
    if not lines or lines[0].strip() != "---":
        return {}
    data: dict[str, str] = {}
    for line in lines[1:]:
        if line.strip() == "---":
            break
        if not line or line.lstrip().startswith(("#", " ", "\t")):
            continue
        if ":" in line:
            key, _, value = line.partition(":")
            data[key.strip()] = value.strip().strip('"').strip("'")
    return data


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--repo-root", default=".")
    parser.add_argument("--max-age-days", type=int, default=180)
    args = parser.parse_args()

    root = Path(args.repo_root).resolve()
    errors: list[str] = []
    warnings: list[str] = []

    skill_path = root / "SKILL.md"
    if not skill_path.is_file():
        print(f"error: {skill_path} not found", file=sys.stderr)
        return 1
    skill_text = skill_path.read_text(encoding="utf-8")

    # 1 & 2. Frontmatter
    fm = parse_frontmatter(skill_text)
    if not fm:
        errors.append("SKILL.md: missing or unreadable YAML frontmatter")
    for key in REQUIRED_KEYS:
        if not fm.get(key):
            errors.append(f"SKILL.md frontmatter: missing required key '{key}'")

    if fm.get("version") and not SEMVER.match(fm["version"]):
        errors.append(f"SKILL.md frontmatter: version '{fm['version']}' is not semver (X.Y.Z)")

    if fm.get("last_reviewed"):
        try:
            reviewed = dt.date.fromisoformat(fm["last_reviewed"])
            age = (dt.date.today() - reviewed).days
            if age > args.max_age_days:
                errors.append(
                    f"SKILL.md frontmatter: last_reviewed {reviewed.isoformat()} is {age} days old "
                    f"(limit {args.max_age_days}); review the skill and update it"
                )
        except ValueError:
            errors.append(f"SKILL.md frontmatter: last_reviewed '{fm['last_reviewed']}' is not YYYY-MM-DD")

    if fm.get("description") and len(fm["description"]) > 1024:
        errors.append("SKILL.md frontmatter: description exceeds 1024 characters")

    # 3 & 4. Reference routing
    refs_dir = root / "references"
    on_disk = {p.name for p in refs_dir.glob("*.md")} if refs_dir.is_dir() else set()
    referenced = set(REF_TOKEN.findall(skill_text))

    for name in sorted(referenced - on_disk):
        errors.append(f"SKILL.md routes to references/{name} but the file does not exist")
    for name in sorted(on_disk - referenced):
        errors.append(f"references/{name} exists but SKILL.md does not route to it")

    # 5. Relative links in SKILL.md and README.md
    for md_name in ("SKILL.md", "README.md"):
        path = root / md_name
        if not path.is_file():
            warnings.append(f"{md_name} not found; skipped link check")
            continue
        text = path.read_text(encoding="utf-8")
        for target in MD_LINK.findall(text):
            if target.startswith(("http://", "https://", "mailto:", "#")):
                continue
            target_path = (root / target.split("#")[0]).resolve()
            if not target_path.exists():
                errors.append(f"{md_name}: broken relative link '{target}'")

    # 6. Evals have Pass/Fail criteria
    evals_path = root / "evals.md"
    if evals_path.is_file():
        eval_text = evals_path.read_text(encoding="utf-8")
        blocks = re.split(r"^\s*\d+\.\s", eval_text, flags=re.M)[1:]
        if not blocks:
            errors.append("evals.md: no numbered evals found")
        for index, block in enumerate(blocks, start=1):
            if "Pass:" not in block or "Fail:" not in block:
                errors.append(f"evals.md: eval #{index} is missing a Pass: or Fail: line")
    else:
        warnings.append("evals.md not found")

    for w in warnings:
        print(f"WARN {w}")
    for e in errors:
        print(f"ERROR {e}")

    if errors:
        print(f"\nFAILED: {len(errors)} error(s)")
        return 1
    print(f"OK: {fm.get('name')} v{fm.get('version')} — {len(on_disk)} references routed, links and evals valid")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
