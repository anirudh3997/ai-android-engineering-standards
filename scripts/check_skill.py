#!/usr/bin/env python3
"""Validate the skill repository's structure and metadata.

Checks:
  1. SKILL.md has YAML frontmatter with a closing '---', the required keys
     (name, description, license; version and last_reviewed either top-level or
     under 'metadata:'), a semver version, a spec-style name, and a description
     of at most 1024 characters (multi-line values are joined before measuring).
     A name that differs from the repository folder name is a warning: installs
     must use a folder named after 'name'.
  2. last_reviewed is a valid date, not in the future, and not older than
     --max-age-days (default 180).
  3. Every file in references/ is routed from the SKILL.md reference table, and
     every table row points to an existing file.
  4. Every 'references/<file>.md' path mentioned in SKILL.md, README.md,
     evals.md, or references/*.md exists.
  5. Relative Markdown links in SKILL.md, README.md, evals.md, and
     references/*.md resolve to real files (inline links, including targets
     with balanced parentheses, and reference-style links, whose labels must be
     defined). '#fragment' parts of links to Markdown files, and same-file
     '#fragment' links, must match a GitHub-style heading anchor.
  6. Every 'scripts/<file>.sh|.py' named in SKILL.md, README.md, or
     references/*.md exists; the ones named in SKILL.md must be executable.
  7. evals.md: evals are numbered 1..N, each has a Reference line and non-empty
     Prompt, Pass, and Fail fields, and the scoring table has rows for exactly
     evals 1..N (row number taken from the first cell).
  8. README.md states the eval count ('**N behavioural evals**'), the
     reference-file count ('**N reference files**'), and the review date
     ('last reviewed YYYY-MM-DD'); each must be present and match. The top
     CHANGELOG.md entry matches the version.

Usage:
    python3 scripts/check_skill.py [--repo-root DIR] [--max-age-days 180]

--repo-root defaults to the folder that contains scripts/, so the script works
from any working directory. Exit code 0 = all checks pass, 1 = at least one
error. Stdlib only (Python 3.8+).
"""

from __future__ import annotations

import argparse
import datetime as dt
import os
import re
import sys
from pathlib import Path
from urllib.parse import unquote

REQUIRED_TOP = ("name", "description", "license")
REQUIRED_ANY = ("version", "last_reviewed")
SPEC_TOP_KEYS = {"name", "description", "license", "compatibility", "metadata", "allowed-tools"}
SEMVER = re.compile(r"^\d+\.\d+\.\d+$")
NAME_RE = re.compile(r"^[a-z0-9]+(-[a-z0-9]+)*$")
REF_TOKEN = re.compile(r"references/([A-Za-z0-9._-]+\.md)")
SCRIPT_TOKEN = re.compile(r"(?<![A-Za-z0-9_.-])scripts/([A-Za-z0-9._-]+\.(?:sh|py))(?![A-Za-z0-9_])")
FENCE_OPEN = re.compile(r"^(`{3,}|~{3,})")
EVAL_HEAD = re.compile(r"^(\d+)\.\s+\*\*", re.MULTILINE)
ROW_NUM = re.compile(r"^\|\s*(\d+)\s*\|", re.MULTILINE)
ANY_HEADING = re.compile(r"^#{1,6}\s", re.MULTILINE)
URL_SCHEME = re.compile(r"^[A-Za-z][A-Za-z0-9+.-]*:")
# YAML 'key: value' / 'key:' line (key must not start with '-', '#', or a quote).
YAML_KEY = re.compile(r"^([^\s#'\"\-][^:]*?|-[^\s:][^:]*?):(?:\s+(.*))?$")
BLOCK_INDICATOR = re.compile(r"^[>|][-+0-9]*$")
# Markdown structures.
ATX_HEADING = re.compile(r"^ {0,3}(#{1,6})(?:[ \t]+(.*?))?(?:[ \t]+#+)?[ \t]*$")
SETEXT_UNDERLINE = re.compile(r"^ {0,3}(=+|-+)[ \t]*$")
HTML_ANCHOR = re.compile(r"<[A-Za-z][^>]*?\s(?:id|name)\s*=\s*[\"']([^\"']+)[\"']", re.IGNORECASE)
LINK_DEF = re.compile(r"^ {0,3}\[((?:[^\[\]\\]|\\.)+)\]:[ \t]*<?([^\s>]+)>?")
FULL_REF = re.compile(r"(?<![\w\]\\!])!?\[((?:[^\[\]\\]|\\.|\[[^\[\]]*\])+)\]\[((?:[^\[\]\\]|\\.)*)\]")
README_EVALS = re.compile(r"\*\*(\d+) behaviou?ral evals\*\*")
README_REFS = re.compile(r"\*\*(\d+) reference files\*\*")
README_DATE = re.compile(r"last reviewed (\d{4}-\d{2}-\d{2})", re.IGNORECASE)
EVAL_FIELD = re.compile(r"^(\s*)(?:[-*+]\s+)?\*{0,2}([A-Z][A-Za-z ]{0,30}?)\*{0,2}:\*{0,2}(.*)$")


def read(path: Path) -> str:
    """Read a text file; 'utf-8-sig' drops a leading BOM."""
    return path.read_text(encoding="utf-8-sig")


# --------------------------------------------------------------------------- frontmatter


def _indent(line: str) -> int:
    return len(line) - len(line.lstrip(" "))


def _is_blank_or_comment(line: str) -> bool:
    s = line.strip()
    return not s or s.startswith("#")


def _unquote(value: str) -> str:
    value = value.strip()
    if len(value) >= 2 and value[0] == value[-1] and value[0] in "\"'":
        inner = value[1:-1]
        if value[0] == "'":
            return inner.replace("''", "'")
        return inner.replace('\\"', '"').replace("\\\\", "\\")
    return value


def _closes_quote(text: str, quote: str) -> bool:
    """True if 'text' (after the opening quote) contains the closing quote."""
    i = 0
    while i < len(text):
        ch = text[i]
        if quote == '"' and ch == "\\":
            i += 2
            continue
        if ch == quote:
            if quote == "'" and i + 1 < len(text) and text[i + 1] == "'":
                i += 2
                continue
            return True
        i += 1
    return False


def _strip_plain_comment(value: str) -> str:
    m = re.search(r"\s#", value)
    return value[: m.start()].rstrip() if m else value


def _parse_mapping(lines: list[str], indent: int) -> dict[str, str]:
    """Scalars of the mapping whose keys sit at exactly 'indent' spaces.

    Block scalars ('>' / '|'), multi-line plain scalars, and multi-line quoted
    scalars are joined. Nested mappings and lists are skipped (empty value).
    """
    out: dict[str, str] = {}
    i = 0
    n = len(lines)
    while i < n:
        line = lines[i]
        if _is_blank_or_comment(line) or _indent(line) != indent:
            i += 1
            continue
        m = YAML_KEY.match(line.strip())
        if not m or line.strip().startswith("- "):
            i += 1
            continue
        key = m.group(1).strip()
        value = (m.group(2) or "").strip()
        i += 1
        if BLOCK_INDICATOR.match(value):
            block: list[str] = []
            while i < n and (not lines[i].strip() or _indent(lines[i]) > indent):
                block.append(lines[i].strip())
                i += 1
            joiner = " " if value.startswith(">") else "\n"
            value = joiner.join(b for b in block if b).strip()
        elif value[:1] in ("'", '"'):
            quote = value[0]
            parts = [value]
            closed = _closes_quote(value[1:], quote)
            while not closed and i < n and (not lines[i].strip() or _indent(lines[i]) > indent):
                parts.append(lines[i].strip())
                closed = _closes_quote(" ".join(parts)[1:], quote)
                i += 1
            value = _unquote(" ".join(p for p in parts if p))
        elif value:
            parts = [_strip_plain_comment(value)]
            j = i
            while j < n:
                nxt = lines[j]
                if not nxt.strip():
                    j += 1
                    continue
                if _indent(nxt) <= indent or nxt.strip().startswith("#") or YAML_KEY.match(nxt.strip()):
                    break
                parts.append(_strip_plain_comment(nxt.strip()))
                j += 1
                i = j
            value = " ".join(p for p in parts if p)
        out[key] = value
    return out


def parse_frontmatter(text: str) -> tuple[dict[str, str], dict[str, str], list[str]]:
    """Return (top-level scalars, metadata scalars, problems).

    Direct children of 'metadata:' are the lines with the smallest indent > 0
    after it (any consistent indentation); deeper nesting is ignored.
    """
    lines = text.splitlines()
    if not lines or lines[0].strip() != "---":
        return {}, {}, ["missing opening '---'"]
    try:
        end = next(i for i in range(1, len(lines)) if lines[i].strip() == "---")
    except StopIteration:
        return {}, {}, ["missing closing '---'"]
    body = [ln.rstrip() for ln in lines[1:end]]
    problems: list[str] = []
    if any("\t" in ln[: _indent(ln) + 1] and ln.strip() for ln in body):
        problems.append("tab characters in indentation (YAML requires spaces)")

    top = _parse_mapping(body, 0)
    meta: dict[str, str] = {}
    for idx, line in enumerate(body):
        if _indent(line) == 0 and re.match(r"^metadata:\s*(#.*)?$", line):
            region: list[str] = []
            for nxt in body[idx + 1 :]:
                if nxt.strip() and not nxt.lstrip().startswith("#") and _indent(nxt) == 0:
                    break
                region.append(nxt)
            indents = [_indent(r) for r in region if not _is_blank_or_comment(r)]
            if indents:
                meta = _parse_mapping(region, min(indents))
            break
    return top, meta, problems


# --------------------------------------------------------------------------- markdown


def mask_fences(text: str) -> list[str]:
    """Lines of 'text' with fenced code blocks (including the fence lines) blanked."""
    out: list[str] = []
    fence: str | None = None
    for line in text.splitlines():
        stripped = line.strip()
        if fence is None:
            m = FENCE_OPEN.match(stripped)
            # A backtick fence's info string cannot contain backticks (else it is inline code).
            if m and not (m.group(1)[0] == "`" and "`" in stripped[len(m.group(1)) :]):
                fence = m.group(1)
                out.append("")
                continue
            out.append(line)
        else:
            if stripped and set(stripped) == {fence[0]} and len(stripped) >= len(fence):
                fence = None
            out.append("")
    return out


def strip_frontmatter(lines: list[str]) -> list[str]:
    if lines and lines[0].strip() == "---":
        for i in range(1, len(lines)):
            if lines[i].strip() == "---":
                return [""] * (i + 1) + lines[i + 1 :]
    return lines


def strip_inline_code(line: str) -> str:
    return re.sub(r"(`+)(?!`).*?(?<!`)\1(?!`)", "", line)


def prose_lines(text: str) -> list[str]:
    """Lines outside frontmatter and fenced code, with inline code removed."""
    return [strip_inline_code(ln) for ln in strip_frontmatter(mask_fences(text))]


def _heading_text(raw: str) -> str:
    """Approximate the rendered text of a heading's inline Markdown."""
    s = raw
    s = re.sub(r"!\[([^\]]*)\]\([^)]*\)", r"\1", s)  # images -> alt
    s = re.sub(r"\[([^\]]*)\]\([^)]*\)", r"\1", s)  # links -> text
    s = re.sub(r"\[([^\]]*)\]\[[^\]]*\]", r"\1", s)  # reference links -> text
    s = re.sub(r"<[^>]+>", "", s)  # HTML tags
    s = re.sub(r"(`+)(.*?)\1", r"\2", s)  # inline code -> content
    s = re.sub(r"(\*\*|__)(.+?)\1", r"\2", s)  # strong
    s = re.sub(r"(?<![\w*])\*(?!\s)(.+?)(?<!\s)\*(?![\w*])", r"\1", s)  # *em*
    s = re.sub(r"(?<!\w)_(?!\s)(.+?)(?<!\s)_(?!\w)", r"\1", s)  # _em_
    s = s.replace("\\", "")
    return s.strip()


def github_slug(text: str) -> str:
    """GitHub-style anchor: lowercase, drop punctuation except '-' and '_', spaces -> '-'."""
    s = _heading_text(text).lower()
    s = re.sub(r"[^\w\- ]", "", s)
    return s.replace(" ", "-")


def heading_anchors(text: str) -> set[str]:
    """All anchors GitHub generates for a Markdown file, plus explicit HTML ids.

    Duplicate slugs get '-1', '-2', ... suffixes. A collapsed variant (runs of
    '-' squeezed, ends trimmed) is also accepted, since some renderers use it.
    """
    lines = strip_frontmatter(mask_fences(text))
    headings: list[str] = []
    prev = ""
    for line in lines:
        m = ATX_HEADING.match(line)
        if m:
            headings.append(m.group(2) or "")
            prev = ""
            continue
        if SETEXT_UNDERLINE.match(line) and prev.strip() and not re.match(r"^\s{0,3}([-*+>|#]|\d+[.)])", prev) \
                and not prev.startswith("    "):
            headings.append(prev.strip())
            prev = ""
            continue
        prev = line
    anchors: set[str] = set()
    seen: dict[str, int] = {}
    for raw in headings:
        base = github_slug(raw)
        slug = base
        if slug in seen:
            count = seen[base]
            while True:
                count += 1
                slug = f"{base}-{count}"
                if slug not in seen:
                    break
            seen[base] = count
        seen.setdefault(slug, 0)
        anchors.add(slug)
        anchors.add(re.sub(r"-{2,}", "-", slug).strip("-"))
    for line in lines:
        anchors.update(HTML_ANCHOR.findall(line))
    return anchors


def _parse_destination(s: str, i: int) -> tuple[str, int] | None:
    """Parse an inline link destination starting after '('; return (target, end) or None."""
    n = len(s)
    while i < n and s[i] in " \t":
        i += 1
    if i < n and s[i] == "<":
        j = s.find(">", i + 1)
        if j < 0:
            return None
        target = s[i + 1 : j]
        i = j + 1
    else:
        depth = 0
        start = i
        while i < n:
            ch = s[i]
            if ch == "\\" and i + 1 < n:
                i += 2
                continue
            if ch in " \t":
                break
            if ch == "(":
                depth += 1
            elif ch == ")":
                if depth == 0:
                    break
                depth -= 1
            i += 1
        if depth != 0:
            return None
        target = s[start:i]
    while i < n and s[i] in " \t":
        i += 1
    if i < n and s[i] in "\"'(":
        close = ")" if s[i] == "(" else s[i]
        j = s.find(close, i + 1)
        if j < 0:
            return None
        i = j + 1
        while i < n and s[i] in " \t":
            i += 1
    if i < n and s[i] == ")":
        return target, i + 1
    return None


def inline_link_targets(line: str) -> list[str]:
    targets: list[str] = []
    pos = 0
    while True:
        k = line.find("](", pos)
        if k < 0:
            break
        parsed = _parse_destination(line, k + 2)
        if parsed is None:
            pos = k + 2
            continue
        target, end = parsed
        targets.append(re.sub(r"\\(.)", r"\1", target))
        pos = end
    return targets


def _norm_label(label: str) -> str:
    return re.sub(r"\s+", " ", label.strip()).lower()


# --------------------------------------------------------------------------- helpers


def is_executable(path: Path) -> bool:
    if os.name == "nt":  # no executable bit on Windows filesystems
        return True
    return os.access(path, os.X_OK)


def eval_field_text(block_lines: list[str], field: str) -> str | None:
    """Text of an eval field ('Pass', ...) or None if the field line is absent.

    The text is what follows 'Field:' on its line plus any following lines that
    are more indented than the field line, up to the next 'Field:' line.
    """
    for idx, line in enumerate(block_lines):
        m = EVAL_FIELD.match(line)
        if not m or m.group(2).strip() != field:
            continue
        parts = [m.group(3).strip().strip("*").strip()]
        base = len(m.group(1))
        for nxt in block_lines[idx + 1 :]:
            if not nxt.strip():
                continue
            nm = EVAL_FIELD.match(nxt)
            if nm and len(nm.group(1)) <= base:
                break
            if _indent(nxt) <= base:
                break
            parts.append(nxt.strip())
        return " ".join(p for p in parts if p)
    return None


# --------------------------------------------------------------------------- main


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--repo-root", default=None, help="skill repository root (default: parent of scripts/)")
    parser.add_argument("--max-age-days", type=int, default=180)
    args = parser.parse_args()

    root = Path(args.repo_root).resolve() if args.repo_root else Path(__file__).resolve().parent.parent
    errors: list[str] = []
    warnings: list[str] = []

    skill_path = root / "SKILL.md"
    if not skill_path.is_file():
        print(f"error: {skill_path} not found", file=sys.stderr)
        return 1
    skill_text = read(skill_path)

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
    if name and name != root.name:
        warnings.append(
            f"SKILL.md name '{name}' differs from the folder name '{root.name}'; fine for a dev checkout, "
            f"but installs must use a folder named '{name}' (the Agent Skills spec requires a match)"
        )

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
    ref_paths = sorted(refs_dir.glob("*.md")) if refs_dir.is_dir() else []
    on_disk = {p.name for p in ref_paths}
    routed: set[str] = set()
    for line in skill_text.splitlines():
        if line.lstrip().startswith("|"):
            routed.update(REF_TOKEN.findall(line))
    for ref in sorted(routed - on_disk):
        errors.append(f"SKILL.md table routes to references/{ref} but the file does not exist")
    for ref in sorted(on_disk - routed):
        errors.append(f"references/{ref} exists but the SKILL.md reference table does not route to it")

    # 4 & 5. Mentioned reference paths, relative links, and anchors across all Markdown docs.
    anchor_cache: dict[Path, set[str]] = {}

    def anchors_of(path: Path) -> set[str]:
        path = path.resolve()
        if path not in anchor_cache:
            try:
                anchor_cache[path] = heading_anchors(read(path))
            except (OSError, UnicodeDecodeError):
                anchor_cache[path] = set()
        return anchor_cache[path]

    docs = [root / "SKILL.md", root / "README.md", root / "evals.md"] + ref_paths
    for doc in docs:
        if not doc.is_file():
            warnings.append(f"{doc.name} not found; skipped path and link checks")
            continue
        rel = doc.relative_to(root).as_posix()
        text = read(doc)
        for ref in sorted(set(REF_TOKEN.findall(text))):
            if ref not in on_disk:
                errors.append(f"{rel}: mentions references/{ref}, which does not exist")

        lines = prose_lines(text)
        definitions: dict[str, str] = {}
        targets: list[str] = []
        for line in lines:
            d = LINK_DEF.match(line)
            if d:
                definitions.setdefault(_norm_label(d.group(1)), d.group(2))
                targets.append(d.group(2))
                continue
            targets.extend(inline_link_targets(line))
        for line in lines:
            if LINK_DEF.match(line):
                continue
            no_inline = re.sub(r"\]\([^)]*\)", "]\x00", line)
            for text_part, label in FULL_REF.findall(no_inline):
                key = _norm_label(label or text_part)
                if key and key not in definitions:
                    errors.append(f"{rel}: reference-style link '[{text_part}][{label}]' has no '[{label or text_part}]: ...' definition")

        for target in targets:
            if target.startswith("//") or URL_SCHEME.match(target):
                continue
            path_part, _, fragment = target.partition("#")
            path_part = unquote(path_part.split("?", 1)[0])
            if path_part:
                base = root if path_part.startswith("/") else doc.parent
                dest = (base / path_part.lstrip("/")).resolve()
                if not dest.exists():
                    errors.append(f"{rel}: broken relative link '{target}'")
                    continue
            else:
                dest = doc
            if fragment and dest.is_file() and dest.suffix.lower() == ".md":
                frag = unquote(fragment)
                anchors = anchors_of(dest)
                if frag not in anchors and frag.lower() not in anchors:
                    if dest == doc:
                        where = "this file"
                    elif root in dest.parents:
                        where = dest.relative_to(root).as_posix()
                    else:
                        where = str(dest)
                    errors.append(f"{rel}: link '{target}' points to a missing heading anchor '#{frag}' in {where}")

    # 6. Scripts named in SKILL.md, README.md, and references/*.md exist; SKILL.md ones are executable.
    script_sources = [root / "SKILL.md", root / "README.md"] + ref_paths
    reported: set[str] = set()
    for src in script_sources:
        if not src.is_file():
            continue
        rel = src.relative_to(root).as_posix()
        for script in sorted(set(SCRIPT_TOKEN.findall(read(src)))):
            path = root / "scripts" / script
            if not path.is_file():
                errors.append(f"{rel} names scripts/{script} but the file does not exist")
            elif src == skill_path and not is_executable(path) and script not in reported:
                reported.add(script)
                errors.append(f"scripts/{script} is not executable (chmod +x, and git update-index --chmod=+x)")

    # 7. Evals.
    eval_count = 0
    evals_path = root / "evals.md"
    if evals_path.is_file():
        eval_text = read(evals_path)
        masked = "\n".join(mask_fences(eval_text))
        heads = list(EVAL_HEAD.finditer(masked))
        if not heads:
            errors.append("evals.md: no numbered evals found (expected lines like '1. **Title** — Reference: ...')")
        scoring = re.search(r"^##\s+Scoring\b", masked, re.MULTILINE)
        scoring_at = scoring.start() if scoring else -1
        for idx, match in enumerate(heads):
            number = int(match.group(1))
            if number != idx + 1:
                errors.append(f"evals.md: eval numbering out of order at #{number} (expected #{idx + 1})")
            start = match.start()
            stop = heads[idx + 1].start() if idx + 1 < len(heads) else len(masked)
            next_heading = ANY_HEADING.search(masked, match.end())
            if next_heading and next_heading.start() < stop:
                stop = next_heading.start()
            block = masked[start:stop]
            block_lines = block.splitlines()
            ref_line = block_lines[0]
            if "Reference:" not in block:
                errors.append(f"evals.md: eval #{number} is missing a 'Reference:' line")
            elif "Reference:" in ref_line and not REF_TOKEN.search(ref_line):
                errors.append(f"evals.md: eval #{number} Reference line names no references/ file")
            for field in ("Prompt", "Pass", "Fail"):
                body = eval_field_text(block_lines[1:], field)
                if body is None:
                    errors.append(f"evals.md: eval #{number} is missing a '{field}:' line")
                elif not body:
                    errors.append(f"evals.md: eval #{number} has an empty '{field}:' (add the text on that line or indented below it)")
        eval_count = len(heads)
        if scoring_at >= 0:
            section = masked[scoring_at:]
            nxt = ANY_HEADING.search(section, 1)
            if nxt:
                section = section[: nxt.start()]
            rows = [int(n) for n in ROW_NUM.findall(section)]
            expected = set(range(1, eval_count + 1))
            missing = sorted(expected - set(rows))
            unknown = sorted(set(rows) - expected)
            if missing or unknown:
                detail = []
                if missing:
                    detail.append(f"no row for eval(s) {missing}")
                if unknown:
                    detail.append(f"rows for unknown eval(s) {unknown}")
                errors.append(f"evals.md: scoring table does not match evals 1..{eval_count}: " + "; ".join(detail))
        else:
            warnings.append("evals.md: no '## Scoring' section")
    else:
        warnings.append("evals.md not found")

    # 8. README and CHANGELOG consistency (README statements are mandatory).
    readme = root / "README.md"
    if readme.is_file():
        readme_text = read(readme)
        m = README_EVALS.search(readme_text)
        if not m:
            errors.append("README.md: missing the eval count ('**N behavioural evals**')")
        elif eval_count and int(m.group(1)) != eval_count:
            errors.append(f"README.md says {m.group(1)} evals but evals.md has {eval_count}")
        m = README_REFS.search(readme_text)
        if not m:
            errors.append("README.md: missing the reference-file count ('**N reference files**')")
        elif int(m.group(1)) != len(on_disk):
            errors.append(f"README.md says {m.group(1)} reference files but references/ has {len(on_disk)}")
        m = README_DATE.search(readme_text)
        if not m:
            errors.append("README.md: missing the review date ('last reviewed YYYY-MM-DD')")
        elif reviewed and m.group(1) != reviewed.isoformat():
            errors.append(f"README.md review date {m.group(1)} does not match last_reviewed {reviewed.isoformat()}")
    else:
        errors.append("README.md not found (it must state the eval count, reference count, and review date)")
    changelog = root / "CHANGELOG.md"
    if changelog.is_file() and version:
        m = re.search(r"^##\s+\[?(\d+\.\d+\.\d+)", read(changelog), re.MULTILINE)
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
        "links, anchors, scripts, and counts valid"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
