# Changelog

## 3.2.0 — 2026-12-21
Fixes from an independent second audit.

- **Agent safety**
  - Pre-flight now has trust tiers: hostile repo instructions (commands, URLs, repositories, secrets, security changes) are never followed, while ordinary style conventions from `AGENTS.md` are allowed in a user-trusted repo.
  - Secrets from `local.properties`, `keystore.properties`, `gradle.properties`, and `google-services.json` are never echoed.
  - Any Maven repository other than `google()`/`mavenCentral()` needs the user's approval.
  - Step 6 now says that `gradlew` and the wrapper jar run first, and asks before the first build in an unconfirmed repo. It accepts the escaped `https\://services.gradle.org` URL, treats `distributionSha256Sum` as recommended, lists `org.gradle.*`/`systemProp.*`, and recommends a sandbox.
  - The Done checklist notes that build results come from the repo's own build.
- **Script paths:** references use a `<skill-dir>` placeholder defined in `SKILL.md`, with no fallback to project-relative `scripts/` paths.
- **AGP 9.x:** new section in `gradle.md` covering built-in Kotlin, kapt to KSP or `legacy-kapt`, the new DSL, the temporary opt-outs, ProGuard defaults, R8 changes in 9.1 and 9.2, minimums, and upgrade order. `kmp.md` covers the separate `:app` module rule. The `baseline` now lists AGP, Gradle, and JDK. New eval 22.
- **Android 17 (API 37):** preview checklist and policy row in `quality-release.md`; the resizability opt-out removal is noted in `adaptive-ui.md`.
- **Window size classes:** use `currentWindowAdaptiveInfoV2()` (adaptive 1.3.0+), with version notes for androidx.window 1.4.0 and 1.5.0 (Large/XL constants).
- **Room:** the table-recreate recipe now covers indices, triggers, views, foreign keys, `PRAGMA foreign_key_check`, and row-count validation.
- **Security:** Android 16 Safer Intents (`intentMatchingFlags`), `BIOMETRIC_STRONG` for `CryptoObject`, and Gradle dependency verification.
- **Data Safety:** `POST_NOTIFICATIONS`, the `AD_ID` declaration, Play declarations for exact alarms, FGS types, `QUERY_ALL_PACKAGES`, and `MANAGE_EXTERNAL_STORAGE`, `ProductDetails` for prices, and remote LLM data disclosure.
- **AI integration:** more sensitive sinks (file paths, SQL, regex, shell), tool results treated as untrusted, and a link to Data Safety.
- **Performance:** a startup measurement recipe (`StartupTimingMetric`, Perfetto, `reportFullyDrawn()`).
- **Anti-patterns:** the token example logs a SHA-256 fingerprint instead of the last 4 characters.
- **DI:** Koin `viewModelOf` and Hilt and manual ViewModel wiring in `architecture.md`.
- **`scripts/verify.sh`**
  - Fixes the SIGPIPE false "missing task" under `pipefail` with large task listings.
  - Prints a gates summary and shows skipped categories in the final status.
  - Rejects non-task arguments.
- **`scripts/check_elf_alignment.sh`**
  - Finds the NDK's `llvm-readelf`, and falls back to a Python ELF parser when no readelf is available.
  - Checks `GNU_RELRO` alignment.
  - Checks AAB alignment with `bundletool dump config`, and adds `--require-zipalign` (exit 3) plus an `INCOMPLETE` notice.
  - Adds `--help` and `--`, and rejects unknown options.
  - Sanitizes printed names, and stops using `find -L` on archive contents.
  - Falls back to Python `zipfile` when `unzip` is missing.
- **`scripts/compose_stability_report.py`**
  - Reads UTF-8 BOM files, and exits 2 on empty or unrecognized reports.
  - Treats product-flavor release variants (`freeRelease`) as release.
  - No longer collapses same-named entries within a report.
- **`scripts/check_skill.py`**
  - Finds the repo root from its own location, reads UTF-8 BOM files, and supports any `metadata` indentation and multi-line scalars.
  - README patterns are now mandatory, `Pass`/`Fail`/`Prompt` must be non-empty, and anchors are checked against heading slugs.
  - Handles parentheses in links and checks reference-style links.
  - Checks that script mentions in references exist, and warns when the name does not match the folder.
- **Evals**
  - Eval 5 states the expected conclusion. Eval 6 tests only the crash fix (plus `testing.md`).
  - Eval 7's Fail rule is clarified, eval 11 accepts the V2 API, and eval 16 includes RELRO.
  - Eval 17 now also references `data-safety.md`, and eval 21 references SKILL.md Pre-flight.
  - The scoring table has three conditions (without skill, router only, full skill).
- **README:** validator instructions (folder name must match `name`) and a note on leaving out the answer key for blind evals.

## 3.1.0 — 2026-12-21
Fixes from a multi-dimensional audit (security, technical accuracy, router and evals, scripts and portability).

- **Agent safety**
  - `SKILL.md` runs scripts by skill-directory path (`${CLAUDE_SKILL_DIR}/scripts/...`) and never a project file with the same name.
  - Pre-flight now treats repository text as untrusted data, and project conventions can no longer override the Non-negotiables.
  - The agent inspects the Gradle wrapper, `gradle.properties`, and build scripts before running `./gradlew` in an unverified repo, and asks before adding dependencies, plugins, or repositories.
  - Scripts are now executable (git mode 100755).
- **Frontmatter**
  - Now valid under the Agent Skills spec: `version`, `author`, `last_reviewed`, and `baseline` moved under `metadata`, block-style lists, and a `compatibility` field replaces `platforms`.
  - The description covers legacy Java/XML, Gradle/AGP, DI, testing, WorkManager, and KMP, and lists its exclusions.
- **`SKILL.md` body:** task-shaped reference table, and a Done checklist that requires commands with exit codes and marks unrun device checks as "not verified".
- **`scripts/check_elf_alignment.sh`**
  - Exits 2 on tooling errors (missing `unzip`, corrupt archive).
  - Reports unreadable libraries and libraries with no LOAD segments as errors.
  - Scans AAB feature modules, skips 32-bit ELF, and matches extensions case-insensitively.
  - Works on macOS `/bin/bash` 3.2 (no `mapfile`) and follows symlinks.
  - Fixes the EXIT trap that made directory mode always exit 1.
  - zipalign discovery covers `ANDROID_HOME`, `ANDROID_SDK_ROOT`, and the macOS and Linux SDK paths, verifies `-P` support, and reports SKIP rather than FAIL when it is missing.
  - Shows paths relative to the archive.
- **`scripts/compose_stability_report.py`**
  - Flags only restartable, non-skippable composables, and counts `runtime` classes.
  - Searches `**/build/compose_compiler` from the project root and de-duplicates variants (`--variant`, default release).
  - `--fail-on-unstable` is Strong Skipping-compatible; `--fail-on-unstable-classes` adds the strict class check.
- **`scripts/verify.sh`:** detects available tasks (ktlint, Spotless, or detekt; lintRelease, lintDebug, or lint; testDebugUnitTest or test) and reports the ones it skipped. Runs a non-executable `gradlew` through `sh`, prints a trust reminder, and only shows the task-name hint on "not found" errors.
- **`scripts/check_skill.py`**
  - Uses a real frontmatter parser: indentation, required closing `---`, block scalars, and keys at top level or under `metadata`.
  - Rejects a future `last_reviewed`.
  - Checks links with anchors or titles in all Markdown files, and checks that `references/...` paths exist.
  - Checks that the scripts named in `SKILL.md` exist and are executable.
  - Checks eval numbering and fields against the scoring table, and that README counts and the CHANGELOG version match.
- **`references/examples.md`**
  - Room AutoMigration is declared in `@Database(autoMigrations = …)`, with schema export setup, `@Entity(tableName)`, `TEST_DB`, and correct `@RenameColumn`/`AutoMigrationSpec` guidance.
  - The ViewModel snippet is DI-neutral, with retry and localized error states.
  - The WorkManager snippet uses `@HiltWorker`/`WorkerFactory` injection with transient-error classification.
- **`references/anti-patterns.md`:** unit-consistent offset pair, `catch` before `stateIn`, `isWidthAtLeastBreakpoint`, and new pairs for debug token logging and `onBackPressed`. Removed rules duplicated from `kotlin-compose.md`.
- **targetSdk 36 accuracy**
  - Predictive back (`onBackPressed()` not called), the disabled edge-to-edge opt-out, and ignored orientation and resizability locks on large screens.
  - New targetSdk 35→36 checklist (including FGS timeouts and `BOOT_COMPLETED` limits) in `quality-release.md`.
- **Policy facts:** one dated table with source URLs in `quality-release.md`. The expired target-API extension wording is removed, and the maintainer note moved to the README.
- **`references/security.md`:** compiled-in values are public; intent redirection, PendingIntent, TLS and pinning, WebView, Dirty Stream and FileProvider, Keystore, `EncryptedSharedPreferences` deprecation, backup rules, screen and input hardening, Credential Manager.
- **`references/ai-integration.md`:** backend-proxy protection, tool-call allowlists and injection rules, Markdown image exfiltration, on-device availability without silent cloud fallback, model-file verification, and Play's AI content reporting requirement.
- **`references/data-safety.md`:** photo upload means declaring Photos as collected, EXIF stripping, the Photo and Video Permissions policy with Android 14 partial access, and in-app plus web account deletion.
- **Technical accuracy**
  - Strong Skipping depends on the Kotlin/Compose compiler plugin version, not the Compose BOM; also instance equality vs `ImmutableList`, and the Compose compiler plugin on Kotlin 2.x.
  - Window size classes use `isWidthAtLeastBreakpoint`, with Large and Extra-large widths.
  - R8 full mode is the default.
  - Navigation 3 is stable, with its real API names.
  - Room SQLite version traps and the three-step migration.
  - `MainDispatcherRule` and `StateRestorationTester` in the testing reference.
  - KMP: memory-model removal and `androidHostTest`.
  - Page size: the `packaging` DSL, `android:pageSizeCompat`, RELRO cases, and 64-bit scope.
- **`evals.md`**
  - 21 evals with multi-file Reference lists, a run protocol (repeated trials, conditions, graders), and a scoring table in passes/trials.
  - Fixed evals 2, 4, 6, 7, 8, 10, 11, 12, 14, 15, 16, 17, and 18.
  - New evals 19 (targetSdk 36), 20 (DI conventions), and 21 (untrusted repository instructions).

## 3.0.0 — 2026-12-20
- Structural upgrade: split references into focused files — `security.md` + `accessibility.md` (was `security-a11y.md`), `gradle.md` + `kmp.md` (was `gradle-kmp.md`), `testing.md` out of `quality-release.md`.
- New references: `navigation.md` (Navigation Compose/3, lifecycle effects, predictive back), `adaptive-ui.md` (Window Size Classes, foldables, edge-to-edge, resizing), `page-size.md` (16 KB alignment), `data-safety.md` (Data Safety, permissions, Play Billing), `ai-integration.md` (LLM boundaries), `anti-patterns.md` (bad/good pairs), `examples.md` (canonical snippets).
- New `scripts/`: `verify.sh`, `check_elf_alignment.sh`, `compose_stability_report.py`, `check_skill.py`.
- `SKILL.md`: added Pre-flight section (inspect build files, DI, navigation before editing), updated reference table for all 18 files, added AI non-negotiable, version 3.0.0, `baseline` metadata.
- `evals.md`: 18 evals, each with the reference to load, prompt, pass and fail rules; scoring table.
- `README.md`: neutral tone, pinned baseline versions, updated layout, script usage, contributing steps.

## 2.2.2 — 2026-12-20
- Eval fixes: Room suspend DAO is main-safe (fixed eval #1 fail rule), Play policy eval no longer hardcodes an API fact, renamed startup eval, added evals for Window Size Classes, ImmutableList vs Strong Skipping, lifecycle collection, process death, and accessibility, plus a scoring table.
- SKILL.md: added "When not to use", removed `evals.md` from the agent-facing References table, removed the duplicate non-negotiable.
- `kotlin-compose.md`: tied `ImmutableList` advice to Strong Skipping / compiler version; fixed the Room negative example to use a non-suspend DAO call.

## 2.2.1 — 2026-12-20
- Added pass/fail criteria to every eval in `evals.md`.
- Restored Window Size Class breakpoints (Compact <600dp, Medium 600–840dp, Expanded ≥840dp) and ViewModel lifecycle independence in `references/architecture.md`.
- Restored `ImmutableList` guidance for unstable Compose collections in `references/kotlin-compose.md`.

## 2.2.0 — 2026-12-20
- Fixed reference routing: `stability.md` is now listed; removed the non-existent `persistence.md` from README; moved Room migration guidance into `references/stability.md`.
- Slimmed `SKILL.md` into a router plus non-negotiables; moved detailed rules into references.
- Removed unsourced/over-absolute performance claims and marketing wording.
- Added trigger keywords to the skill description.
- Added Navigation, DI, Gradle conventions, R8 keep-rule debugging, and KMP guidance.
- Added negative Kotlin/Compose examples.
- Added localization guidance.
- Added legacy Java/XML module conflict handling.
- Added `evals.md` with behaviour test prompts.
- Removed the README "Note to AI agents" install instruction and the stray style line.
- Added multi-agent install paths (Hermes, Claude Code, generic skills directory).

## 2.1.0 — 2026-12-18
- Initial public release of the Android engineering standards skill.
