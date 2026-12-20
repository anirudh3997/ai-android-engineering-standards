---
name: android-engineering-standards
description: Use for native Android work in Kotlin and Jetpack Compose — architecture, Compose UI, coroutines, Room migrations, ANR/crash debugging, cold start and jank, R8/release, Play policy and accessibility.
version: 2.2.2
author: Anirudh Mangalvedhe, GARUDA
license: MIT
last_reviewed: 2026-12-20
platforms: [linux, macos, windows]
metadata:
  hermes:
    tags: [android, kotlin, compose, room, anr, performance, play-policy, release]
    category: software-development
    requires_toolsets: [terminal]
---
# Android Engineering Standards

## When to Use
Any native Android task: writing, reviewing, debugging, or releasing Kotlin/Compose code. Also use for ANR and crash investigations, Room migrations, cold start, jank and memory work, Play policy and release checks, accessibility, and modularization or KMP questions.

## When not to use
Not for Flutter, React Native, or other cross-platform UI frameworks, server-side Kotlin (Ktor/Spring), or pure Gradle plugin work with no Android app code.

## How to work
1. Read existing code, build files, and conventions first. Project conventions beat this file unless they cause a bug or security risk; say so when they do.
2. Legacy Java/XML modules: follow their existing patterns inside that module, do not rewrite them to Kotlin/Compose as part of an unrelated change, and do not mix paradigms inside one screen or feature.
3. For non-trivial changes, state a short plan (files, approach, risks, tests) before editing.
4. Open only the references the task needs.
5. Make the smallest change that solves the problem. No unrelated refactors.
6. Do not add or upgrade dependencies without saying why. Never invent an API; check current docs (Compose BOM, Kotlin, AGP, compileSdk/targetSdk, Play requirements change often).
7. Verify, then report what you ran, what passed, and what you did not check.

## Non-negotiables
- No disk or network I/O on the main thread.
- No secrets in code, logs, or the APK.
- No `GlobalScope`, `!!` on external data, or swallowed exceptions.
- Domain layer has no Android dependencies.
- Performance claims need a before-and-after measurement.
- No `fallbackToDestructiveMigration()` on production user data.

## References
| Task | File |
|---|---|
| Layers, modules, state, DI (Hilt/Koin), Navigation type-safe routes | references/architecture.md |
| Kotlin, coroutines, Compose, Strong Skipping per version | references/kotlin-compose.md |
| Gradle conventions, version catalogs, R8 keep rules, KMP | references/gradle-kmp.md |
| APIs, caching, offline, WorkManager | references/networking.md |
| Startup, jank, memory, size, battery, Baseline Profiles | references/performance.md |
| Crashes, ANRs, Room migration failures | references/stability.md |
| Security, privacy, accessibility, localization | references/security-a11y.md |
| Tests, review, release, Play target API policy | references/quality-release.md |

## Done checklist
Build, lint, and tests pass. Loading, empty, error, and offline states handled. Survives rotation and process death. Accessible. No new warnings. Version and policy claims verified against current docs.
