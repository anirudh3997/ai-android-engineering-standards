# Kotlin Multiplatform (KMP)
- Keep shared business logic in `commonMain`; platform APIs go in `androidMain` / `iosMain` via `expect`/`actual`.
- Do not leak Android types into `commonMain`; wrap platform behavior behind interfaces.
- Compose Multiplatform UI can share composables, but verify which Compose APIs are common vs platform-specific.
- iOS interop boundaries: keep Kotlin/Native object lifetimes and thread rules in mind; run tests on both targets.
- Keep platform-specific dependencies out of `commonMain` and out of the shared source set's API surface.
- Add KMP-specific CI checks when both targets exist (e.g. `iosSimulatorArm64Test`, `androidUnitTest`).
- Use `kotlin.native.concurrent`-safe patterns; avoid freezing/shared mutable state across threads on old memory models.
- Note: this file applies only to KMP projects. Pure Android work should use references/gradle.md and references/kotlin-compose.md.
