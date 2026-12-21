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
# A "Gates:" line before the run and the final status line both name any category
# that was skipped because no matching task exists.
#
# Explicit arguments must be task names (letters, digits, _ . : -, not starting
# with "-"). Gradle options such as --init-script are rejected (exit 2).
# All tasks run with --continue. Output is streamed; on failure with more than
# 200 lines the last 40 are repeated under "--- tail ---".
# Exit code is the Gradle exit code (2 for usage errors).
#
# SECURITY: running Gradle executes the project's own code. ./gradlew itself (the
# gradlew script and gradle/wrapper/gradle-wrapper.jar) runs first, before any
# properties file is read; then the distribution it downloads, plugins,
# build-logic / buildSrc, settings and init scripts, and gradle.properties
# (including org.gradle.jvmargs). Only run this in a repository you trust.
# In gradle/wrapper/gradle-wrapper.properties, distributionUrl is normally written
# https\://services.gradle.org/distributions/... (the escaped colon is standard);
# distributionSha256Sum is recommended but Android Studio omits it by default, and
# it only checks the downloaded distribution, not gradlew or the wrapper jar.
# "Verification PASSED" comes from the repository's own build, so it is only as
# trustworthy as the repository. This script never prompts; the decision to run it is yours.

set -uo pipefail

task_re='^[A-Za-z0-9_.:-]+$'
for arg in "$@"; do
  if [[ $arg == -* || ! $arg =~ $task_re ]]; then
    echo "error: invalid argument '$arg'" >&2
    echo "usage: verify.sh [task ...]  (only Gradle task names are accepted: letters, digits, _ . : -;" >&2
    echo "       Gradle flags such as --init-script or -D... are rejected)" >&2
    exit 2
  fi
done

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

echo "Note: this runs the repository's own code, starting with ./gradlew and gradle/wrapper/gradle-wrapper.jar"
echo "      (before any properties are read); only run in a trusted repo. PASSED is only as trustworthy as the repo."

out=""
listing=""
# shellcheck disable=SC2329  # invoked by the EXIT trap below
cleanup() {
  if [[ -n "$out" && -f "$out" ]]; then
    rm -f "$out"
  fi
  if [[ -n "$listing" && -f "$listing" ]]; then
    rm -f "$listing"
  fi
}
trap 'cleanup' EXIT

tasks=()
skipped_note=""
if [[ $# -gt 0 ]]; then
  tasks=("$@")
  echo "Gates: explicit tasks (not classified): ${tasks[*]}"
else
  listing=$(mktemp "${TMPDIR:-/tmp}/verify-tasks.XXXXXX") || { echo "error: mktemp failed" >&2; exit 2; }
  echo "Querying available tasks: ${gradle[*]} tasks --all -q"
  "${gradle[@]}" tasks --all -q >"$listing" 2>&1
  list_status=$?
  if [[ $list_status -ne 0 ]]; then
    echo "error: '${gradle[*]} tasks --all -q' failed (exit $list_status):" >&2
    tail -n 30 "$listing" >&2
    exit "$list_status"
  fi

  # A task line looks like "name - description" or "path:to:project:name - description".
  # grep reads the file directly: piping into grep -q under pipefail races (SIGPIPE).
  has_task() {
    grep -Eq "^([A-Za-z0-9_.-]+:)*$1([[:space:]]|\$)" "$listing"
  }

  format_found=()
  for t in ktlintCheck spotlessCheck detekt; do
    if has_task "$t"; then format_found+=("$t"); fi
  done
  lint_found=""
  for t in lintRelease lintDebug lint; do
    if has_task "$t"; then lint_found=$t; break; fi
  done
  test_found=""
  for t in testDebugUnitTest test; do
    if has_task "$t"; then test_found=$t; break; fi
  done

  skipped=()
  if [[ ${#format_found[@]} -gt 0 ]]; then
    tasks+=("${format_found[@]}")
    format_desc=$(IFS=,; echo "${format_found[*]}")
  else
    format_desc=skipped
    skipped+=("format")
  fi
  if [[ -n $lint_found ]]; then tasks+=("$lint_found"); else skipped+=("lint"); fi
  if [[ -n $test_found ]]; then tasks+=("$test_found"); else skipped+=("unit-tests"); fi

  echo "Gates: format=$format_desc lint=${lint_found:-skipped} unit-tests=${test_found:-skipped}"

  if [[ ${#skipped[@]} -gt 0 ]]; then
    for s in "${skipped[@]}"; do
      skipped_note="${skipped_note:+$skipped_note; }$s skipped: no task found"
    done
    skipped_note=" ($skipped_note)"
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
  lines=$(wc -l <"$out")
  if [[ $lines -gt 200 ]]; then
    echo "--- tail ---"
    tail -n 40 "$out"
  fi
  echo "Verification FAILED (exit $status): ${tasks[*]}$skipped_note"
  if grep -q "not found in" "$out"; then
    echo "Hint: a task name does not exist here; adjust task names to the project's convention or pass them explicitly."
  fi
else
  echo "Verification PASSED: ${tasks[*]}$skipped_note"
fi
exit "$status"
