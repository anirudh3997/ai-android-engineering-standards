#!/usr/bin/env bash
# Run the common local verification gates from the Android project root.
#
# Usage:
#   bash <skill-dir>/scripts/verify.sh                               # auto-detect gates (see below)
#   bash <skill-dir>/scripts/verify.sh lintDebug testDebugUnitTest   # run exactly these tasks
#
# With no arguments the script asks Gradle for its task list once
# (./gradlew tasks --all -q) and runs whichever of these exist:
#   format/static  every one of: ktlintCheck spotlessCheck detekt
#   lint           first of:     lintRelease lintDebug lint
#   unit tests     first of:     testDebugUnitTest test
# Task names are passed unqualified, so Gradle runs them in every project that has them.
# All tasks run with --continue. Exit code is the Gradle exit code (2 for usage errors).
#
# SECURITY: running Gradle executes the project's own build code: the wrapper jar,
# plugins, build-logic / buildSrc, init scripts and gradle.properties (including
# org.gradle.jvmargs). Only run this in a repository you trust, or after inspecting
# gradle/wrapper/gradle-wrapper.properties: distributionUrl should point to
# https://services.gradle.org/distributions/... and distributionSha256Sum should be set.
# This script never prompts; the decision to run it is yours.

set -uo pipefail

if [[ ! -f ./gradlew ]]; then
  echo "error: no ./gradlew here; run this from the Android project root" >&2
  exit 2
fi

if [[ -x ./gradlew ]]; then
  gradle=(./gradlew)
else
  # gradlew is a POSIX sh script; run it through sh when the exec bit is missing.
  gradle=(sh ./gradlew)
fi

echo "Note: Gradle runs this project's build code; only run in a trusted repo (check gradle/wrapper/gradle-wrapper.properties)."

out=""
cleanup() {
  if [[ -n "$out" && -f "$out" ]]; then
    rm -f "$out"
  fi
}
trap cleanup EXIT

tasks=()
if [[ $# -gt 0 ]]; then
  tasks=("$@")
else
  echo "Querying available tasks: ${gradle[*]} tasks --all -q"
  listing=$("${gradle[@]}" tasks --all -q 2>&1)
  list_status=$?
  if [[ $list_status -ne 0 ]]; then
    echo "error: '${gradle[*]} tasks --all -q' failed (exit $list_status):" >&2
    printf '%s\n' "$listing" | tail -n 30 >&2
    exit "$list_status"
  fi

  # A task line looks like "name - description" or "path:to:project:name - description".
  has_task() {
    printf '%s\n' "$listing" | grep -Eq "^([A-Za-z0-9_.-]+:)*$1([[:space:]]|\$)"
  }

  skipped=()
  for t in ktlintCheck spotlessCheck detekt; do
    if has_task "$t"; then tasks+=("$t"); else skipped+=("$t"); fi
  done
  for group in "lintRelease lintDebug lint" "testDebugUnitTest test"; do
    for t in $group; do
      if has_task "$t"; then
        tasks+=("$t")
        break
      fi
      skipped+=("$t")
    done
  done

  if [[ ${#skipped[@]} -gt 0 ]]; then
    echo "Skipped (not found): ${skipped[*]}"
  fi
  if [[ ${#tasks[@]} -eq 0 ]]; then
    echo "error: none of the known verification tasks exist in this project; pass task names explicitly" >&2
    exit 2
  fi
fi

echo "Running: ${gradle[*]} --continue ${tasks[*]}"
out=$(mktemp "${TMPDIR:-/tmp}/verify.XXXXXX") || { echo "error: mktemp failed" >&2; exit 2; }
"${gradle[@]}" --continue "${tasks[@]}" 2>&1 | tee "$out"
status=${PIPESTATUS[0]}

if [[ $status -ne 0 ]]; then
  echo "Verification FAILED (exit $status): ${tasks[*]}"
  if grep -q "not found in" "$out"; then
    echo "Hint: a task name does not exist here; adjust task names to the project's convention or pass them explicitly."
  fi
else
  echo "Verification PASSED: ${tasks[*]}"
fi
exit "$status"
