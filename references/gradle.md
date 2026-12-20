# Gradle, build, and R8

## Gradle conventions
- Use Kotlin DSL (`build.gradle.kts`) and a single version catalog (`gradle/libs.versions.toml`).
- Share build logic via convention plugins in `build-logic`; avoid copy-pasted config blocks across modules.
- Prefer KSP over KAPT where supported.
- Enable configuration cache and build cache where the project allows.
- Verify library versions against the project's catalog and the current release notes before adding or bumping anything.
- Pin `compileSdk`, `targetSdk`, and `minSdk` decisions in one place; state why a bump is needed before changing them.
- Prefer `implementation` over `api`; check that added dependencies belong to the right module.

## R8 and keep-rule debugging
- Test the minified release build on a real device before shipping.
- Keep rules narrow; prefer `-keep` for reflection entry points, not `-keep class ** { *; }`.
- Upload `mapping.txt` for every release; deobfuscate production stack traces with retrace.
- Debug missing classes from release-only crashes: check reflection, serialization, and JNI boundaries.
- Enable R8 full mode and resource shrinking where the project is ready.

## Native code and page size
- Apps with native `.so` files need 16 KB page-size alignment; see references/page-size.md.
- Run `scripts/check_elf_alignment.sh` on the release APK before shipping.

## Verification tasks
- `scripts/verify.sh` runs the common local gates (`ktlintCheck`, `lintRelease`, unit tests). Adjust task names to the project.
