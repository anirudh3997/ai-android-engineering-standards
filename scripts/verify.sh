#!/usr/bin/env bash
# Run the common local verification gates from the Android project root.
#
# Usage:
#   scripts/verify.sh                 # ktlintCheck lintRelease testDebugUnitTest
#   scripts/verify.sh lintDebug testDebugUnitTest   # custom task list
#
# Adjust the task names to the project's convention (some projects use spotlessCheck,
# detekt, lintVitalRelease, etc.). Exit code is the Gradle exit code.

set -uo pipefail

if [[ ! -x ./gradlew ]]; then
  echo "error: no ./gradlew here — run this from the Android project root" >&2
  exit 2
fi

tasks=("$@")
if [[ ${#tasks[@]} -eq 0 ]]; then
  tasks=(ktlintCheck lintRelease testDebugUnitTest)
fi

echo "Running: ./gradlew --continue ${tasks[*]}"
./gradlew --continue "${tasks[@]}"
status=$?

if [[ $status -ne 0 ]]; then
  echo "Verification FAILED (exit $status). Adjust task names to the project's convention."
else
  echo "Verification PASSED: ${tasks[*]}"
fi
exit $status
