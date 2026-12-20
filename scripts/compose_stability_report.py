#!/usr/bin/env python3
"""Summarize Jetpack Compose compiler stability / skippability reports.

Usage:
    scripts/compose_stability_report.py [report-dir] [--fail-on-unstable] [--max-list N]

Reads every *-classes.txt and *-composables.txt file under report-dir (default:
build/compose_compiler, or ./build/compose_compiler relative to cwd).

The Compose compiler writes these reports when enabled in the build:

    composeCompiler {
        reportsDestination = layout.buildDirectory.dir("compose_compiler")
        metricsDestination = layout.buildDirectory.dir("compose_compiler")
    }

Exit code 1 with --fail-on-unstable if any unstable class or non-skippable
composable is found. Without the flag it always exits 0.

Only stdlib is used, so it runs in any CI image with Python 3.
"""

from __future__ import annotations

import argparse
import re
import sys
from pathlib import Path

UNSTABLE = re.compile(r"^\s*unstable\s+class\s+(\S+)")
STABLE = re.compile(r"^\s*stable\s+class\s+(\S+)")
FUN = re.compile(r"\bfun\s+([A-Za-z_][\w]*)")


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("report_dir", nargs="?", default="build/compose_compiler")
    parser.add_argument("--fail-on-unstable", action="store_true",
                        help="exit 1 if unstable classes or non-skippable composables are found")
    parser.add_argument("--max-list", type=int, default=20, help="max names to list per bucket")
    args = parser.parse_args()

    root = Path(args.report_dir)
    if not root.exists():
        print(f"error: report directory not found: {root}", file=sys.stderr)
        print("hint: enable composeCompiler.reportsDestination in the module build.gradle.kts", file=sys.stderr)
        return 2

    class_files = sorted(root.rglob("*-classes.txt"))
    composable_files = sorted(root.rglob("*-composables.txt"))
    if not class_files and not composable_files:
        print(f"error: no compose compiler reports (*-classes.txt, *-composables.txt) under {root}", file=sys.stderr)
        return 2

    unstable: list[str] = []
    stable_count = 0
    for path in class_files:
        for line in path.read_text(encoding="utf-8", errors="replace").splitlines():
            m = UNSTABLE.match(line)
            if m:
                unstable.append(m.group(1))
                continue
            if STABLE.match(line):
                stable_count += 1

    restartable = skippable = not_skippable_count = 0
    not_skippable: list[str] = []
    for path in composable_files:
        for line in path.read_text(encoding="utf-8", errors="replace").splitlines():
            if "fun " not in line and "constructor " not in line:
                continue
            m = FUN.search(line)
            if not m:
                continue
            name = m.group(1)
            is_restartable = "restartable" in line
            is_skippable = "skippable" in line
            if is_restartable:
                restartable += 1
            if is_skippable:
                skippable += 1
            else:
                not_skippable_count += 1
                not_skippable.append(name)

    print("Compose compiler report summary")
    print(f"  report dir:            {root}")
    print(f"  classes:               {stable_count} stable, {len(unstable)} unstable")
    print(f"  composables:           {restartable} restartable, {skippable} skippable, {not_skippable_count} not skippable")

    if unstable:
        print("\nUnstable classes:")
        for name in unstable[: args.max_list]:
            print(f"  - {name}")
        if len(unstable) > args.max_list:
            print(f"  ... and {len(unstable) - args.max_list} more")
    if not_skippable:
        print("\nNon-skippable composables:")
        for name in not_skippable[: args.max_list]:
            print(f"  - {name}")
        if len(not_skippable) > args.max_list:
            print(f"  ... and {len(not_skippable) - args.max_list} more")

    if args.fail_on_unstable and (unstable or not_skippable):
        print("\nFAIL: unstable classes or non-skippable composables found", file=sys.stderr)
        return 1

    print("\nOK")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
