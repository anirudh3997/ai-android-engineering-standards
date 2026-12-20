---
name: android-engineering-standards
description: Use for native Android work in Kotlin and Compose.
version: 2.1.0
author: Anirudh Mangalvedhe, GARUDA
license: MIT
platforms: [linux, macos, windows]
metadata:
  hermes:
    tags: [android, kotlin, compose, architecture, performance]
    category: software-development
    requires_toolsets: [terminal]
---
# Android Engineering Standards

## When to Use
Use for any native Android task: writing, reviewing, debugging or releasing Kotlin/Compose code, or when an ANR, crash, performance, startup, security or Play policy question comes up.

## Operating Principles & Lessons Learned (Garuda Elite Standards)
- **Strict UDF & MVVM:** Expose immutable `StateFlow<UiState>` downward and receive user actions via method calls upward. ViewModels must remain 100% independent of Android lifecycle objects (`Context`, `Activity`).
- **Compose Performance & Stability:** Enable Strong Skipping mode, wrap unstable collections in `ImmutableList`, and use lambda modifiers (`Modifier.offset { }`) to defer state reads to layout/draw phases.
- **Coroutines & Flow:** Always collect state flows using `collectAsStateWithLifecycle()` in Compose. Inject `CoroutineDispatcher` parameters into ViewModels and repositories to guarantee testability with `TestDispatcher`.
- **ANR & Stability Mitigation:** Eliminate main thread I/O entirely (use `StrictMode` in debug). Enable R8 Full mode and generate Baseline Profiles / Startup Profiles in CI to achieve up to 35% startup improvement and eliminate post-release ANR spikes.
- **Foldables & Tablet Layouts:** Always use Window Size Classes (`currentWindowAdaptiveInfo().windowSizeClass`) with Material 3 Window Size Classes (Compact <600dp, Medium 600-840dp, Expanded >=840dp) instead of hardcoded boolean tablet checks.
- **Room DB Migrations:** Never use un-scoped `fallbackToDestructiveMigration()` on production user data. Always write explicit `Migration(start, end)` SQL scripts and verify them with `MigrationTestHelper`.
- **Testing Standards:** Prefer lightweight test fakes over mocks for repositories and data sources. Adopt Kotest (`FunSpec`, `shouldBe`) and MockK for idiomatic Kotlin testing.


## How to work
1. Read the existing code, build files and conventions first. Project conventions beat this file unless they cause a bug or security risk; say so when they do.
2. For non-trivial changes, state a short plan (files, approach, risks, tests) before editing.
3. Open only the references the task needs.
4. Make the smallest change that solves the problem. No unrelated refactors.
5. Do not add or upgrade dependencies without saying why. Never invent an API; check it.
6. Verify, then report what you ran, what passed and what you did not check.

## Non-negotiables
- No disk or network I/O on the main thread.
- No secrets in code, logs or the APK.
- No `GlobalScope`, `!!` on external data, or swallowed exceptions.
- Domain has no Android dependencies.
- Performance claims need a before and after measurement.

## References
| Task | File |
|---|---|
| Layers, modules, state | references/architecture.md |
| Kotlin, coroutines, Compose | references/kotlin-compose.md |
| APIs, caching, offline | references/networking.md |
| Startup, jank, memory, size, battery | references/performance.md |
| Crashes, ANRs | references/stability.md |
| Security, privacy, accessibility | references/security-a11y.md |
| Tests, review, Gradle, release | references/quality-release.md |

## Done checklist
Build, lint and tests pass. Loading, empty, error and offline states handled. Survives rotation and process death. Accessible. No new warnings.
