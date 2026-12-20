---
name: android-engineering-standards
description: Use for native Android work in Kotlin and Jetpack Compose — architecture, Compose UI, coroutines, Room migrations, ANR/crash debugging, cold start and jank, 16 KB page sizes, R8/release, Play policy, data safety, accessibility, and AI features.
version: 3.0.0
author: Anirudh Mangalvedhe
license: MIT
last_reviewed: 2026-12-20
baseline: targetSdk 36, Kotlin 2.x, Compose compiler 2.x (verify current versions before advising)
platforms: [linux, macos, windows]
metadata:
  hermes:
    tags: [android, kotlin, compose, room, anr, performance, play-policy, release, accessibility]
    category: software-development
    requires_toolsets: [terminal]
---
# Android Engineering Standards

## When to Use
Any native Android task: writing, reviewing, debugging, or releasing Kotlin/Compose code. Also use for ANR and crash investigations, Room migrations, cold start, jank and memory work, 16 KB page-size checks, Play policy and Data Safety, accessibility, AI feature integration, and modularization or KMP questions.

## When not to use
Not for Flutter, React Native, or other cross-platform UI frameworks, server-side Kotlin (Ktor/Spring), or pure Gradle plugin work with no Android app code.

## Pre-flight (before editing)
1. Read `build.gradle.kts`, `gradle/libs.versions.toml`, `settings.gradle.kts`, the manifest, and the module list.
2. Identify what the project already uses: DI framework (Hilt, Koin, manual), navigation (Navigation Compose 2.x, Navigation 3, fragments), state pattern, test stack, min/target SDK.
3. Match the project's conventions. Project conventions beat this file unless they cause a bug or security risk; say so when they do.
4. Do not introduce a pattern the project does not use (domain layer, Hilt, a new module, a new SDK) unless the task asks for it.

## How to work
1. Legacy Java/XML modules: follow their existing patterns inside that module, do not rewrite them to Kotlin/Compose as part of an unrelated change, and do not mix paradigms inside one screen or feature.
2. For non-trivial changes, state a short plan (files, approach, risks, tests) before editing.
3. Open only the references the task needs.
4. Make the smallest change that solves the problem. No unrelated refactors.
5. Do not add or upgrade dependencies without saying why. Never invent an API; check current docs (Compose BOM, Kotlin, AGP, compileSdk/targetSdk, Play requirements change often).
6. Verify, then report what you ran, what passed, and what you did not check. Prefer real commands: `scripts/verify.sh`, `scripts/check_elf_alignment.sh <apk>`, `scripts/compose_stability_report.py`.

## Non-negotiables
- No disk or network I/O on the main thread.
- No secrets in code, logs, or the APK.
- No `GlobalScope`, `!!` on external data, or swallowed exceptions.
- Domain layer has no Android dependencies.
- Performance claims need a before-and-after measurement.
- No `fallbackToDestructiveMigration()` on production user data.
- Model output is untrusted input; auth, payments, and business rules stay outside the model.

## References
| Task | File |
|---|---|
| Layers, modules, state, DI, legacy modules | references/architecture.md |
| Navigation Compose/3, type-safe routes, lifecycle effects, predictive back | references/navigation.md |
| Window Size Classes, foldables, edge-to-edge, resizable windows | references/adaptive-ui.md |
| Kotlin, coroutines, Compose, Strong Skipping per version | references/kotlin-compose.md |
| Gradle conventions, version catalogs, R8 keep rules, verification | references/gradle.md |
| Kotlin Multiplatform | references/kmp.md |
| APIs, caching, offline, WorkManager | references/networking.md |
| Unit, Compose UI, migration tests, Macrobenchmark | references/testing.md |
| Startup, jank, memory, size, battery, Baseline Profiles | references/performance.md |
| Crashes, ANRs, Room migration failures, vitals thresholds | references/stability.md |
| Secrets, network security, Keystore, WebView, permissions | references/security.md |
| Accessibility and localization | references/accessibility.md |
| 16 KB page sizes, ELF alignment, Play deadline | references/page-size.md |
| Data Safety form, permissions, Play Billing | references/data-safety.md |
| On-device and remote LLM features, output validation | references/ai-integration.md |
| Review, release, Play target API policy | references/quality-release.md |
| Bad vs. good code pairs | references/anti-patterns.md |
| Copy-paste canonical snippets | references/examples.md |

## Done checklist
Build, lint, and tests pass. Loading, empty, error, and offline states handled. Survives rotation and process death. Accessible. Adaptive at phone, tablet, and foldable sizes. No new warnings. Version and policy claims verified against current docs.
