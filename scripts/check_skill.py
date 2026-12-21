#!/usr/bin/env python3
"""Validate the skill repository's structure and metadata.

Checks:
  1. SKILL.md has YAML frontmatter with a closing '---', the required keys
     (name, description, license; version and last_reviewed either top-level or
     under 'metadata:'), a semver version, and a spec-style name.
  2. last_reviewed is a valid date, not in the future, and not older than
     --max-age-days (default 180).
  3. Every file in references/ is routed from the SKILL.md reference table, and
     every table row points to an existing file.
  4. Every 'references/<file>.md' path mentioned in SKILL.md, README.md,
     evals.md, or references/*.md exists.
  5. Relative Markdown links (including links with #anchors or titles) in
     SKILL.md, README.md, evals.md, and references/*.md resolve to real files.
  6. Every 'scripts/<file>' named in SKILL.md exists and is executable.
  7. evals.md: evals are numbered 1..N, each has Reference, Prompt, Pass, and
     Fail lines, and the scoring table has one row per eval.
  8. README.md counts of evals and reference files match, the README review
     date matches last_reviewed, and the top CHANGELOG.md entry matches the
     version.

Usage:
    python3 scripts/check_skill.py [--repo-root .] [--max-age-days 180]

Exit code 0 = all checks pass, 1 = at least one error. Stdlib only.
"""

from __future__ import annotations

import argparse
import datetime as dt
import os
import re
import sys
from pathlib import Path

REQUIRED_TOP = ("name", "description", "license")
REQUIRED_ANY = ("version", "last_reviewed")
SPEC_TOP_KEYS = {"name", "description", "license", "compatibility", "metadata", "allowed-tools"}
SEMVER = re.compile(r"^\d+\.\d+\.\d+$")
NAME_RE = re.compile(r"^[a-z0-9]+(-[a-z0-9]+)*$")
REF_TOKEN = re.compile(r"references/([A-Za-z0-9._-]+\.md)")
SCRIPT_TOKEN = re.compile(r"scripts/([A-Za-z0-9._-]+\.(?:sh|py))")
# [text](target) or [text](<target>) or [text](target "title")
MD_LINK = re.compile(r"\]\(\s*<?([^)\s>]+)>?(?:\s+\"[^\"]*\")?\s*\)")
FENCE = re.compile(r"^\s*(```|~~~)")
EVAL_HEAD = re.compile(r"^(\d+)\.\s+\*\*", re.M)
ROW_NUM = re.compile(r"^\|\s*(\d+)\s*\|", re.M)


def _unquote(value: str) -> str:
    value = value.strip()
    if len(value) >= 2 and value[0] == value[-1] and value[0] in "\"'":
        return value[1:-1]
    return value


def parse_frontmatter(text: str) -> tuple[dict[str, str], dict[str, str], list[str]]:
    """Return (top-level scalars, metadata scalars, problems).

    Handles top-level 'key: value', block scalars ('>' / '|'), and one level of
    nesting under 'metadata:'. Deeper nesting and lists are skipped.
    """
    problems: list[str] = []
    lines = text.splitlines()
    if not lines or lines[0].strip() != "---":
        return {}, {}, ["missing opening '---'"]
    try:
        end = next(i for i in range(1, len(lines)) if lines[i].strip() == "---")
    except StopIteration:
        return {}, {}, ["missing closing '---'"]

    top: dict[str, str] = {}
    meta: dict[str, str] = {}
    body = lines[1:end]
    i = 0
    section = None  # None or "metadata"
    while i < len(body):
        line = body[i]
        if not line.strip() or line.lstrip().startswith("#"):
            i += 1
            continue
        indent = len(line) - len(line.lstrip(" \t"))
        stripped = line.strip()
        if indent == 0:
            section = None
        if ":" not in stripped or stripped.startswith("- "):
            i += 1
            continue
        key, _, value = stripped.partition(":")
        key = key.strip()
        value = value.strip()
        if value in (">", "|", ">-", "|-", ">+", "|+"):
            block: list[str] = []
            i += 1
            while i < len(body) and (not body[i].strip() or len(body[i]) - len(body[i].lstrip(" \t")) > indent):
                block.append(body[i].strip())
                i += 1
            joiner = " " if value.startswith(">") else "\n"
            value = joiner.join(b for b in block if b).strip()
        else:
            i += 1
        if indent == 0:
            top[key] = _unquote(value)
            if key == "metadata" and not value:
                section = "metadata"
        elif section == "metadata" and indent <= 2:
            meta[key] = _unquote(value)
    return top, meta, problems


def strip_code(text: str) -> str:
    """Drop fenced code blocks and inline code so example links are not checked."""
    out: list[str] = []
    in_fence = False
    for line in text.splitlines():
        if FENCE.match(line):
            in_fence = not in_fence
            continue
        if not in_fence:
            out.append(re.sub(r"`[^`]*`", "", line))
    return "\n".join(out)


def is_executable(path: Path) -> bool:
    if os.name == "nt":  # no executable bit on Windows filesystems
        return True
    return os.access(path, os.X_OK)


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
    top, meta, problems = parse_frontmatter(skill_text)
    for problem in problems:
        errors.append(f"SKILL.md frontmatter: {problem}")
    fm = {**meta, **{k: v for k, v in top.items() if k != "metadata"}}
    for key in REQUIRED_TOP:
        if not top.get(key):
            errors.append(f"SKILL.md frontmatter: missing required top-level key '{key}'")
    for key in REQUIRED_ANY:
        if not fm.get(key):
            errors.append(f"SKILL.md frontmatter: missing '{key}' (top-level or under metadata)")
    extra = sorted(set(top) - SPEC_TOP_KEYS)
    if extra and not problems:
        warnings.append(
            "SKILL.md frontmatter: top-level keys outside the Agent Skills spec: "
            + ", ".join(extra)
            + " (move them under metadata:)"
        )

    name = top.get("name", "")
    if name and (not NAME_RE.match(name) or len(name) > 64):
        errors.append(f"SKILL.md frontmatter: name '{name}' must be lowercase letters, digits, and hyphens (max 64)")

    version = fm.get("version", "")
    if version and not SEMVER.match(version):
        errors.append(f"SKILL.md frontmatter: version '{version}' is not semver (X.Y.Z)")

    reviewed: dt.date | None = None
    if fm.get("last_reviewed"):
        try:
            reviewed = dt.date.fromisoformat(fm["last_reviewed"])
            age = (dt.date.today() - reviewed).days
            if age < 0:
                errors.append(f"SKILL.md frontmatter: last_reviewed {reviewed.isoformat()} is in the future")
            elif age > args.max_age_days:
                errors.append(
                    f"SKILL.md frontmatter: last_reviewed {reviewed.isoformat()} is {age} days old "
                    f"(limit {args.max_age_days}); review the skill and update it"
                )
        except ValueError:
            errors.append(f"SKILL.md frontmatter: last_reviewed '{fm['last_reviewed']}' is not YYYY-MM-DD")

    description = top.get("description", "")
    if len(description) > 1024:
        errors.append(f"SKILL.md frontmatter: description is {len(description)} characters (max 1024)")

    # 3. Router completeness: only rows of the SKILL.md reference table count as routes.
    refs_dir = root / "references"
    on_disk = {p.name for p in refs_dir.glob("*.md")} if refs_dir.is_dir() else set()
    routed: set[str] = set()
    for line in skill_text.splitlines():
        if line.lstrip().startswith("|"):
            routed.update(REF_TOKEN.findall(line))
    for ref in sorted(routed - on_disk):
        errors.append(f"SKILL.md table routes to references/{ref} but the file does not exist")
    for ref in sorted(on_disk - routed):
        errors.append(f"references/{ref} exists but the SKILL.md reference table does not route to it")

    # 4 & 5. Mentioned reference paths and relative links across all Markdown docs.
    docs = [root / "SKILL.md", root / "README.md", root / "evals.md"] + sorted(refs_dir.glob("*.md"))
    for doc in docs:
        if not doc.is_file():
            warnings.append(f"{doc.name} not found; skipped path and link checks")
            continue
        rel = doc.relative_to(root).as_posix()
        text = doc.read_text(encoding="utf-8")
        for ref in sorted(set(REF_TOKEN.findall(text))):
            if ref not in on_disk:
                errors.append(f"{rel}: mentions references/{ref}, which does not exist")
        for target in MD_LINK.findall(strip_code(text)):
            if target.startswith(("http://", "https://", "mailto:", "#")):
                continue
            path_part = target.split("#", 1)[0]
            if not path_part:
                continue
            if not (doc.parent / path_part).resolve().exists():
                errors.append(f"{rel}: broken relative link '{target}'")

    # 6. Scripts named in SKILL.md exist and are executable.
    for script in sorted(set(SCRIPT_TOKEN.findall(skill_text))):
        path = root / "scripts" / script
        if not path.is_file():
            errors.append(f"SKILL.md names scripts/{script} but the file does not exist")
        elif not is_executable(path):
            errors.append(f"scripts/{script} is not executable (chmod +x, and git update-index --chmod=+x)")

    # 7. Evals.
    eval_count = 0
    evals_path = root / "evals.md"
    if evals_path.is_file():
        eval_text = evals_path.read_text(encoding="utf-8")
        heads = list(EVAL_HEAD.finditer(eval_text))
        if not heads:
            errors.append("evals.md: no numbered evals found (expected lines like '1. **Title** — Reference: ...')")
        scoring_at = eval_text.find("## Scoring")
        for idx, match in enumerate(heads):
            number = int(match.group(1))
            if number != idx + 1:
                errors.append(f"evals.md: eval numbering out of order at #{number} (expected #{idx + 1})")
            start = match.start()
            stop = heads[idx + 1].start() if idx + 1 < len(heads) else (scoring_at if scoring_at > start else len(eval_text))
            block = eval_text[start:stop]
            for field in ("Reference:", "Prompt:", "Pass:", "Fail:"):
                if field not in block:
                    errors.append(f"evals.md: eval #{number} is missing a '{field}' line")
            ref_line = block.splitlines()[0]
            if "Reference:" in ref_line and not REF_TOKEN.search(ref_line):
                errors.append(f"evals.md: eval #{number} Reference line names no references/ file")
        eval_count = len(heads)
        if scoring_at >= 0:
            rows = [int(n) for n in ROW_NUM.findall(eval_text[scoring_at:])]
            if rows != list(range(1, eval_count + 1)):
                errors.append(f"evals.md: scoring table rows {rows[:3]}... do not match evals 1..{eval_count}")
        else:
            warnings.append("evals.md: no '## Scoring' section")
    else:
        warnings.append("evals.md not found")

    # 8. README and CHANGELOG consistency.
    readme = root / "README.md"
    if readme.is_file():
        readme_text = readme.read_text(encoding="utf-8")
        m = re.search(r"\*\*(\d+) behaviou?ral evals\*\*", readme_text)
        if eval_count and m and int(m.group(1)) != eval_count:
            errors.append(f"README.md says {m.group(1)} evals but evals.md has {eval_count}")
        m = re.search(r"\*\*(\d+) reference files\*\*", readme_text)
        if m and int(m.group(1)) != len(on_disk):
            errors.append(f"README.md says {m.group(1)} reference files but references/ has {len(on_disk)}")
        m = re.search(r"last reviewed (\d{4}-\d{2}-\d{2})", readme_text)
        if reviewed and m and m.group(1) != reviewed.isoformat():
            errors.append(f"README.md review date {m.group(1)} does not match last_reviewed {reviewed.isoformat()}")
    changelog = root / "CHANGELOG.md"
    if changelog.is_file() and version:
        m = re.search(r"^##\s+(\d+\.\d+\.\d+)", changelog.read_text(encoding="utf-8"), re.M)
        if m and m.group(1) != version:
            errors.append(f"CHANGELOG.md top entry is {m.group(1)} but SKILL.md version is {version}")

    for w in warnings:
        print(f"WARN {w}")
    for e in errors:
        print(f"ERROR {e}")

    if errors:
        print(f"\nFAILED: {len(errors)} error(s)")
        return 1
    print(
        f"OK: {name} v{version} - {len(on_disk)} references routed, {eval_count} evals, "
        "links, scripts, and counts valid"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
