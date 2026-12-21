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
A variant is release-type when its lowercase name ends with "release"
(release, freeRelease, paidRelease, prodRelease).

--variant selection:
  (default)            every release-type variant if any exist, otherwise all
  release, debug, ...  an all-lowercase name selects every variant whose name
                       ends with it (case-insensitive): "release" selects
                       freeRelease, paidRelease and release
  freeRelease          a name containing an uppercase letter selects exactly
                       that variant (case-insensitive)
  all                  every variant
Files without a variant in their name are always included. If nothing matches,
the script exits 2 and lists the available variants.

Counting: nothing is de-duplicated. Every class / composable record is kept,
keyed by (report dir, module, variant, position in file), so two same-named
entries in one file (e.g. "stable class State" and "unstable class State" from
different packages) are both counted; repeated names are listed as "Name #2".
Because the default selects only release-type variants, debug and release
reports of the same module are not double-counted. When several variants are
selected (e.g. freeRelease and paidRelease), each is counted separately, the
summary shows per-variant counts, and findings are tagged "UserCard [freeRelease]".
Files are read as UTF-8 (a leading BOM is ignored).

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
  2  no reports found, no reports for the selected variant, or reports found
     but zero classes and zero composables parsed (empty files or an
     unrecognized report format)

Only stdlib is used (Python 3.8+), so it runs in any CI image with Python 3.
"""

from __future__ import annotations

import argparse
import os
import re
import sys
from pathlib import Path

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


def find_report_dirs(root: Path) -> list[Path]:
    if has_reports(root):
        return [root]
    found: list[Path] = []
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


def split_name(filename: str) -> tuple[str, str | None, str]:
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


def is_release(variant: str | None) -> bool:
    return variant is not None and variant.lower().endswith("release")


def variant_matches(variant: str, wanted: str) -> bool:
    """All-lowercase names (release, debug) match by build-type suffix; others exactly."""
    v, w = variant.lower(), wanted.lower()
    if wanted == w:
        return v.endswith(w)
    return v == w


def collect_files(dirs: list[Path]) -> list[tuple[Path, str, str | None, str]]:
    files = []
    for d in dirs:
        for p in sorted(d.iterdir()):
            if p.is_file() and (p.name.endswith(CLASSES_SUFFIX) or p.name.endswith(COMPOSABLES_SUFFIX)):
                module, variant, kind = split_name(p.name)
                files.append((p, module, variant, kind))
    return files


def parse_classes(text: str) -> list[tuple[str, str]]:
    out = []
    for line in text.splitlines():
        m = CLASS_RE.match(line)
        if m:
            out.append((m.group(2), m.group(1)))
    return out


def parse_composables(text: str) -> list[dict[str, object]]:
    """Return one entry per composable signature with its flags and unstable params."""
    entries: list[dict[str, object]] = []
    current: dict[str, object] | None = None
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


def print_list(title: str, items: list[str], max_list: int) -> None:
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

    variants = sorted({v for _, _, v, _ in files if v is not None}, key=str.lower)
    if args.variant is None:
        selected = "release" if any(is_release(v) for v in variants) else "all"
        selected_desc = f"{selected} (default)"
    else:
        selected = args.variant
        selected_desc = selected
    if selected.lower() != "all":
        matched = [v for v in variants if variant_matches(v, selected)]
        files = [f for f in files if f[2] is None or f[2] in matched]
        if not files or (variants and not matched):
            print(f"error: no reports for variant '{selected}' (available: {', '.join(variants) or 'none'})",
                  file=sys.stderr)
            return 2
    selected_variants = sorted({f[2] for f in files if f[2] is not None}, key=str.lower)

    # Key: (report dir, module, variant, kind, index in file). No de-duplication.
    classes: list[tuple[tuple[str, str, str, int], str, str]] = []
    composables: list[tuple[tuple[str, str, str, int], dict[str, object]]] = []
    file_counts: list[tuple[Path, str, int]] = []
    for path, module, variant, kind in files:
        text = path.read_text(encoding="utf-8-sig", errors="replace")
        d = str(path.parent)
        v = variant or ""
        if kind == "classes":
            parsed_classes = parse_classes(text)
            for i, (name, stability) in enumerate(parsed_classes):
                classes.append(((d, module, v, i), name, stability))
            file_counts.append((path, "classes", len(parsed_classes)))
        else:
            parsed = parse_composables(text)
            for i, entry in enumerate(parsed):
                composables.append(((d, module, v, i), entry))
            file_counts.append((path, "composables", len(parsed)))

    def rel(p: Path) -> str:
        if p == root:
            return str(root)
        try:
            r = os.path.relpath(str(p), str(root))
        except ValueError:
            r = str(p)
        return r

    if not classes and not composables:
        print("error: unrecognized or empty Compose compiler reports "
              "(0 classes and 0 composables parsed) in:", file=sys.stderr)
        for path, _, _ in file_counts:
            print(f"  {rel(path)}", file=sys.stderr)
        return 2

    multi_module = len({(f[0].parent, f[1]) for f in files}) > 1
    multi_variant = len(selected_variants) > 1

    def labeller():
        seen: dict[tuple[str, str, str, str], int] = {}

        def label(key: tuple[str, str, str, int], name: str) -> str:
            group = (key[0], key[1], key[2], name)
            seen[group] = seen.get(group, 0) + 1
            text = f"{key[1]}: {name}" if multi_module else name
            if seen[group] > 1:
                text += f" #{seen[group]}"
            if multi_variant and key[2]:
                text += f" [{key[2]}]"
            return text
        return label

    class_label = labeller()
    by_stability: dict[str, list[str]] = {"stable": [], "unstable": [], "runtime": []}
    per_variant: dict[str, dict[str, int]] = {}

    def bucket(variant: str) -> dict[str, int]:
        return per_variant.setdefault(variant, {"stable": 0, "unstable": 0, "runtime": 0,
                                                "composables": 0, "not_skippable": 0})

    for key, name, stability in classes:
        by_stability[stability].append(class_label(key, name))
        bucket(key[2])[stability] += 1

    composable_label = labeller()
    restartable = skippable = non_restartable = 0
    not_skippable: list[str] = []
    for key, entry in composables:
        text = composable_label(key, str(entry["name"]))
        bucket(key[2])["composables"] += 1
        if entry["skippable"]:
            skippable += 1
        if not entry["restartable"]:
            non_restartable += 1
            continue
        restartable += 1
        if not entry["skippable"]:
            params = entry["unstable_params"]
            suffix = f" (unstable params: {', '.join(params)})" if params else ""  # type: ignore[arg-type]
            not_skippable.append(text + suffix)
            bucket(key[2])["not_skippable"] += 1

    print("Compose compiler report summary")
    print("  report dirs:")
    for d in dirs:
        print(f"    {rel(d)}")
    print(f"  variant:     {selected_desc} -> {', '.join(selected_variants) or 'unnamed'} "
          f"(available: {', '.join(variants) or 'unknown'})")
    print("  files parsed:")
    for path, _, count in file_counts:
        print(f"    {rel(path)}: {count} parsed")
    print(f"  classes:     {len(by_stability['stable'])} stable, {len(by_stability['unstable'])} unstable, "
          f"{len(by_stability['runtime'])} runtime")
    print(f"  composables: {len(composables)} total, {restartable} restartable, {skippable} skippable, "
          f"{len(not_skippable)} restartable-not-skippable, {non_restartable} non-restartable")
    if multi_variant:
        print("  per variant:")
        for variant in sorted(per_variant, key=str.lower):
            c = per_variant[variant]
            print(f"    {variant or '(unnamed)'}: classes {c['stable']} stable / {c['unstable']} unstable / "
                  f"{c['runtime']} runtime; composables {c['composables']}, "
                  f"{c['not_skippable']} restartable-not-skippable")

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
