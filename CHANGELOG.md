# Changelog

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
