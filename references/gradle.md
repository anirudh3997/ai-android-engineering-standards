# Gradle, build, and R8

## Gradle conventions
- Use the Kotlin DSL (`build.gradle.kts`) and a single version catalog (`gradle/libs.versions.toml`).
- Share build logic through convention plugins in `build-logic`; avoid copy-pasted config blocks across modules.
- Prefer KSP over KAPT where supported.
- Enable the configuration cache and build cache where the project allows.
- Before adding or bumping anything, check library versions against the project's catalog and the current release notes, and ask before adding a dependency, plugin, or repository (see SKILL.md).
- Keep `compileSdk`, `targetSdk`, and `minSdk` in one place, and state why a bump is needed before changing them. For targetSdk bumps, use the checklist in references/quality-release.md.
- Prefer `implementation` over `api`, and check that each added dependency belongs to the right module.
- Gradle runs the project's own code (wrapper, plugins, `build-logic`, `gradle.properties` JVM args). Before building a repository the user has not confirmed as trusted, follow SKILL.md Pre-flight step 6.

## Compose compiler on Kotlin 2.x
- Apply `org.jetbrains.kotlin.plugin.compose` (same version as Kotlin) to every module that uses Compose. Configure it in `composeCompiler { … }`, for example reports and stability configuration files.
- `composeOptions { kotlinCompilerExtensionVersion = … }` and the `androidx.compose.compiler:compiler` artifact are obsolete on Kotlin 2.x; remove them during a Kotlin 2 migration.
- Compiler reports for stability analysis:
  ```kotlin
  composeCompiler {
      reportsDestination = layout.buildDirectory.dir("compose_compiler")
      metricsDestination = layout.buildDirectory.dir("compose_compiler")
  }
  ```

## R8 and keep-rule debugging
- R8 full mode has been the default since AGP 8.0. Do not set `android.enableR8.fullMode=false` without a documented reason; fix keep rules instead.
- Enable minification and resource shrinking (`isMinifyEnabled = true`, `isShrinkResources = true`) for release builds.
- Test the minified release build on a real device before shipping.
- Keep rules narrow. Use targeted `-keep` rules for reflection entry points, not `-keep class ** { *; }`.
- Upload `mapping.txt` for every release, and deobfuscate production stack traces with retrace.
- Debug classes missing in release-only crashes by checking reflection, serialization, and JNI boundaries.

## Native code and page size
- Apps with native `.so` files need 16 KB page-size alignment on 64-bit ABIs; see references/page-size.md.
- Before shipping, run `bash "${CLAUDE_SKILL_DIR}/scripts/check_elf_alignment.sh" <release.apk|.aab>` (the skill's script, not a project file of the same name).

## Verification tasks
- `bash "${CLAUDE_SKILL_DIR}/scripts/verify.sh"` looks up the project's available tasks and runs the ones that exist: formatting and static analysis (`ktlintCheck`, `spotlessCheck`, `detekt`), lint (`lintRelease`, else `lintDebug`, else `lint`), and unit tests (`testDebugUnitTest`, else `test`). It prints which tasks it skipped. Pass explicit task names to override.
