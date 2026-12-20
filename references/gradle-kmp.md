# Gradle, R8, and KMP

## Gradle conventions
- Use Kotlin DSL (`build.gradle.kts`) and a single version catalog (`gradle/libs.versions.toml`).
- Share build logic via convention plugins in `build-logic`; avoid copy-pasted config blocks across modules.
- Prefer KSP over KAPT where supported.
- Enable configuration cache and build cache where the project allows.
- Verify library versions against the project's catalog and the current release notes before adding or bumping anything.

## R8 and keep-rule debugging
- Test the minified release build on a real device before shipping.
- Keep rules narrow; prefer `-keep` for reflection entry points, not `-keep class ** { *; }`.
- Upload `mapping.txt` for every release; deobfuscate production stack traces with retrace.
- Debug missing classes from release-only crashes: check reflection, serialization, and JNI boundaries.
- Enable R8 full mode and resource shrinking where the project is ready.

## Kotlin Multiplatform (KMP)
- Keep shared business logic in `commonMain`; platform APIs go in `androidMain` / `iosMain` via `expect`/`actual`.
- Do not leak Android types into `commonMain`; wrap platform behavior behind interfaces.
- Compose Multiplatform UI can share composables, but verify which Compose APIs are common vs platform-specific.
- iOS interop boundaries: keep Kotlin/Native object lifetimes and thread rules in mind; run tests on both targets.
- Add KMP-specific CI checks when both targets exist.
