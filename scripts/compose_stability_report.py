#!/usr/bin/env python3
"""Summarize Jetpack Compose compiler stability / skippability reports.

Usage:
    python3 <skill-dir>/scripts/compose_stability_report.py [path] [--variant NAME|all]
        [--fail-on-unstable] [--fail-on-unstable-classes] [--max-list N]

path (default: .) is either a directory that directly holds report files
(*-classes.txt, *-composables.txt), or a project root. For a project root, every
**/build/compose_compiler/ directory under it is used, so running from the
Android project root picks up <module>/build/compose_compiler for all modules.
.git, .gradle and node_modules are skipped.

Report files are named <module>_<variant>-classes.txt / -composables.txt.
--variant defaults to "release" when release reports exist, otherwise all
variants. Entries are de-duplicated per (report dir, module, name), so debug and
release reports never double-count.

The Compose compiler writes these reports when enabled in the module build:

    composeCompiler {
        reportsDestination = layout.buildDirectory.dir("compose_compiler")
        metricsDestination = layout.buildDirectory.dir("compose_compiler")
    }

Reports appear only after compiling, e.g. ./gradlew assembleRelease.

What is counted:
  classes      stable / unstable / runtime (stability decided at runtime)
  composables  restartable, skippable, restartable-but-not-skippable, and
               non-restartable. Non-restartable functions (inline, readonly,
               rememberX() helpers returning a value) can never be skippable and
               are not flagged.

Under Strong Skipping (default since Kotlin 2.0.20) unstable classes do not by
themselves prevent skipping: unstable parameters are compared by instance
equality instead. A restartable composable that is still not skippable is the
actionable signal.

Exit codes:
  0  OK (or findings without a --fail-* flag)
  1  --fail-on-unstable and restartable non-skippable composables exist, or
     --fail-on-unstable-classes and unstable classes exist (this flag also
     implies the composable check)
  2  no reports found

Only stdlib is used (Python 3.8+), so it runs in any CI image with Python 3.
"""

from __future__ import annotations

import argparse
import os
import re
import sys
from pathlib import Path
from typing import Dict, List, Optional, Tuple

CLASSES_SUFFIX = "-classes.txt"
COMPOSABLES_SUFFIX = "-composables.txt"
SKIP_DIRS = {".git", ".gradle", "node_modules"}

CLASS_RE = re.compile(r"^\s*(stable|unstable|runtime)\s+class\s+(\S+)")
# Signature lines start at column 0; parameter lines are indented.
SIGNATURE_RE = re.compile(r"^(?P<prefix>\S.*?)?\bfun\s+(?:<[^(]*?>\s*)?(?P<name>[^\s(]+)\s*\(")
SCHEME_RE = re.compile(r'scheme\("[^"]*"\)')
UNSTABLE_PARAM_RE = re.compile(r"^\s+unstable\s+(?:\w+\s+)*?([A-Za-z_$][\w$]*)\s*:")


def has_reports(directory: Path) -> bool:
    try:
        return any(
            p.is_file() and (p.name.endswith(CLASSES_SUFFIX) or p.name.endswith(COMPOSABLES_SUFFIX))
            for p in directory.iterdir()
        )
    except OSError:
        return False


def find_report_dirs(root: Path) -> List[Path]:
    if has_reports(root):
        return [root]
    found: List[Path] = []
    for dirpath, dirnames, _ in os.walk(root):
        current = Path(dirpath)
        if current.name == "compose_compiler" and current.parent.name == "build":
            if has_reports(current):
                found.append(current)
            dirnames[:] = []
            continue
        if current.name == "build":
            # Only the compose_compiler child of a build dir matters.
            dirnames[:] = [d for d in dirnames if d == "compose_compiler"]
        else:
            dirnames[:] = sorted(d for d in dirnames if d not in SKIP_DIRS)
    return sorted(found)


def split_name(filename: str) -> Tuple[str, Optional[str], str]:
    """Return (module, variant or None, kind) for a report file name."""
    if filename.endswith(CLASSES_SUFFIX):
        prefix, kind = filename[: -len(CLASSES_SUFFIX)], "classes"
    else:
        prefix, kind = filename[: -len(COMPOSABLES_SUFFIX)], "composables"
    if "_" in prefix:
        module, variant = prefix.rsplit("_", 1)
        if module and variant:
            return module, variant, kind
    return prefix, None, kind


def collect_files(dirs: List[Path]) -> List[Tuple[Path, str, Optional[str], str]]:
    files = []
    for d in dirs:
        for p in sorted(d.iterdir()):
            if p.is_file() and (p.name.endswith(CLASSES_SUFFIX) or p.name.endswith(COMPOSABLES_SUFFIX)):
                module, variant, kind = split_name(p.name)
                files.append((p, module, variant, kind))
    return files


def parse_classes(text: str) -> List[Tuple[str, str]]:
    out = []
    for line in text.splitlines():
        m = CLASS_RE.match(line)
        if m:
            out.append((m.group(2), m.group(1)))
    return out


def parse_composables(text: str) -> List[Dict[str, object]]:
    """Return one entry per composable signature with its flags and unstable params."""
    entries: List[Dict[str, object]] = []
    current: Optional[Dict[str, object]] = None
    for line in text.splitlines():
        if line and not line[0].isspace():
            m = SIGNATURE_RE.match(line)
            if m:
                prefix = SCHEME_RE.sub(" ", m.group("prefix") or "")
                words = set(prefix.split())
                current = {
                    "name": m.group("name"),
                    "restartable": "restartable" in words,
                    "skippable": "skippable" in words,
                    "params": [],
                    "unstable_params": [],
                }
                entries.append(current)
            else:
                current = None  # closing ")" or other column-0 line
            continue
        if current is not None and line.strip():
            current["params"].append(line.strip())  # type: ignore[union-attr]
            pm = UNSTABLE_PARAM_RE.match(line)
            if pm:
                current["unstable_params"].append(pm.group(1))  # type: ignore[union-attr]
    return entries


def print_list(title: str, items: List[str], max_list: int) -> None:
    if not items:
        return
    print(f"\n{title}:")
    for item in items[:max_list]:
        print(f"  - {item}")
    if len(items) > max_list:
        print(f"  ... and {len(items) - max_list} more")


def no_reports_hint() -> None:
    print("hint: enable the reports in each module's build.gradle.kts:", file=sys.stderr)
    print('        composeCompiler {\n'
          '            reportsDestination = layout.buildDirectory.dir("compose_compiler")\n'
          '            metricsDestination = layout.buildDirectory.dir("compose_compiler")\n'
          '        }', file=sys.stderr)
    print("      reports appear after compiling, e.g. ./gradlew assembleRelease", file=sys.stderr)


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("path", nargs="?", default=".",
                        help="report dir or project root to search for **/build/compose_compiler (default: .)")
    parser.add_argument("--variant", default=None,
                        help='build variant to read, e.g. release, debug, or "all" '
                             "(default: release if present, otherwise all)")
    parser.add_argument("--fail-on-unstable", action="store_true",
                        help="exit 1 if restartable composables are not skippable")
    parser.add_argument("--fail-on-unstable-classes", action="store_true",
                        help="also exit 1 if any unstable classes exist")
    parser.add_argument("--max-list", type=int, default=20, help="max names to list per bucket (default: 20)")
    args = parser.parse_args()

    root = Path(args.path)
    if not root.is_dir():
        print(f"error: directory not found: {root}", file=sys.stderr)
        no_reports_hint()
        return 2

    dirs = find_report_dirs(root)
    files = collect_files(dirs)
    if not files:
        print(f"error: no compose compiler reports (*{CLASSES_SUFFIX}, *{COMPOSABLES_SUFFIX}) "
              f"in {root} or under {root}/**/build/compose_compiler/", file=sys.stderr)
        no_reports_hint()
        return 2

    variants = sorted({v for _, _, v, _ in files if v is not None})
    if args.variant is None:
        selected = "release" if any(v.lower() == "release" for v in variants) else "all"
    else:
        selected = args.variant
    if selected.lower() != "all":
        files = [f for f in files if f[2] is None or f[2].lower() == selected.lower()]
        if not files:
            print(f"error: no reports for variant '{selected}' (available: {', '.join(variants) or 'none'})",
                  file=sys.stderr)
            return 2

    classes: Dict[Tuple[str, str, str], str] = {}
    composables: Dict[Tuple[str, str, str, Tuple[str, ...]], Dict[str, object]] = {}
    for path, module, _, kind in files:
        text = path.read_text(encoding="utf-8", errors="replace")
        d = str(path.parent)
        if kind == "classes":
            for name, stability in parse_classes(text):
                classes.setdefault((d, module, name), stability)
        else:
            for entry in parse_composables(text):
                key = (d, module, str(entry["name"]), tuple(entry["params"]))  # type: ignore[arg-type]
                composables.setdefault(key, entry)

    multi_module = len({(f[0].parent, f[1]) for f in files}) > 1

    def label(key: Tuple[str, ...]) -> str:
        return f"{key[1]}: {key[2]}" if multi_module else key[2]

    by_stability: Dict[str, List[str]] = {"stable": [], "unstable": [], "runtime": []}
    for key, stability in sorted(classes.items()):
        by_stability[stability].append(label(key))

    restartable = skippable = non_restartable = 0
    not_skippable: List[str] = []
    for key, entry in sorted(composables.items()):
        if entry["skippable"]:
            skippable += 1
        if not entry["restartable"]:
            non_restartable += 1
            continue
        restartable += 1
        if not entry["skippable"]:
            params = entry["unstable_params"]
            suffix = f" (unstable params: {', '.join(params)})" if params else ""  # type: ignore[arg-type]
            not_skippable.append(label(key) + suffix)

    def rel(p: Path) -> str:
        if p == root:
            return str(root)
        try:
            r = os.path.relpath(str(p), str(root))
        except ValueError:
            r = str(p)
        return r

    print("Compose compiler report summary")
    print("  report dirs:")
    for d in dirs:
        print(f"    {rel(d)}")
    print(f"  variant:     {selected} (available: {', '.join(variants) or 'unknown'})")
    print(f"  classes:     {len(by_stability['stable'])} stable, {len(by_stability['unstable'])} unstable, "
          f"{len(by_stability['runtime'])} runtime")
    print(f"  composables: {len(composables)} total, {restartable} restartable, {skippable} skippable, "
          f"{len(not_skippable)} restartable-not-skippable, {non_restartable} non-restartable")

    print_list("Restartable but not skippable composables", not_skippable, args.max_list)
    print_list("Unstable classes (do not block skipping under Strong Skipping)", by_stability["unstable"],
               args.max_list)
    print_list("Runtime-stability classes", by_stability["runtime"], args.max_list)

    failed = False
    if (args.fail_on_unstable or args.fail_on_unstable_classes) and not_skippable:
        print(f"\nFAIL: {len(not_skippable)} restartable composable(s) are not skippable", file=sys.stderr)
        failed = True
    if args.fail_on_unstable_classes and by_stability["unstable"]:
        print(f"\nFAIL: {len(by_stability['unstable'])} unstable class(es) found", file=sys.stderr)
        failed = True
    if failed:
        return 1

    print("\nOK")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
