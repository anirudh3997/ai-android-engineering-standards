# Changelog

## 3.0.0 — 2026-12-20
- Structural upgrade: split references into focused files — `security.md` + `accessibility.md` (was `security-a11y.md`), `gradle.md` + `kmp.md` (was `gradle-kmp.md`), `testing.md` out of `quality-release.md`.
- New references: `navigation.md` (Navigation Compose/3, lifecycle effects, predictive back), `adaptive-ui.md` (Window Size Classes, foldables, edge-to-edge, resizing), `page-size.md` (16 KB alignment), `data-safety.md` (Data Safety, permissions, Play Billing), `ai-integration.md` (LLM boundaries), `anti-patterns.md` (bad/good pairs), `examples.md` (canonical snippets).
- New `scripts/`: `verify.sh`, `check_elf_alignment.sh`, `compose_stability_report.py`, `check_skill.py`.
- `SKILL.md`: added Pre-flight section (inspect build files, DI, navigation before editing), updated reference table for all 18 files, added AI non-negotiable, version 3.0.0, `baseline` metadata.
- `evals.md`: 18 evals, each with the reference to load, prompt, pass and fail rules; scoring table.
- `README.md`: neutral tone, pinned baseline versions, updated layout, script usage, contributing steps, CI badge.
- Added `.github/workflows/validate.yml` (frontmatter, routing, links, evals, stale `last_reviewed`).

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
