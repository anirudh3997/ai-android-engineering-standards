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

## AGP 9.x (as of 2026-12-21)
AGP 9.0 shipped in Q4 2025, and the current line is 9.5.x. Check the release notes for the exact minimums before upgrading: AGP 9.0 needs Gradle 9.1+ and KGP 2.2.10+, AGP 9.5 needs Gradle 9.6+, and all of them need JDK 17+. Source: https://developer.android.com/build/releases/gradle-plugin
- **Built-in Kotlin is the default.**
  - Remove `org.jetbrains.kotlin.android` (alias `kotlin-android`) from every Android module. Applying it fails with *"Failed to apply plugin 'org.jetbrains.kotlin.android' … no longer required"*.
  - Move `kotlinOptions {}` to `kotlin { compilerOptions { … } }`.
  - Keep `org.jetbrains.kotlin.plugin.compose` and `kotlin("plugin.serialization")`; these compiler plugins are still applied.
- **kapt is incompatible with built-in Kotlin.** Migrate annotation processors to KSP (Room, Hilt, Moshi, Glide all support it). For a processor without KSP support, use `com.android.legacy-kapt` as a bridge, and track its removal.
- **New DSL.** The `android {}` DSL is backed by new interfaces; `BaseExtension` and the old variant API are gone. Update convention plugins in `build-logic` to the `ApplicationExtension`/`LibraryExtension` and `androidComponents {}` APIs.
- **Temporary opt-outs.** `android.builtInKotlin=false` and `android.newDsl=false` in `gradle.properties` exist only to unblock a migration. Both are planned for removal in AGP 10; do not leave them in place.
- **ProGuard defaults.** `getDefaultProguardFile("proguard-android.txt")` is disallowed by default (`android.r8.proguardAndroidTxt.disallowed`). Use `proguard-android-optimize.txt`.
- **R8 behaviour changes.** AGP 9.1 repackages classes into the default package by default, and AGP 9.2 tightens `-keepattributes` handling for invisible annotations. After an AGP bump, test the minified release build. Check reflection, serialization, and annotation-driven code for release-only `ClassNotFoundException` or missing-annotation failures, and add narrow keep rules.
- **Upgrade order.** Gradle wrapper, then AGP, then KGP, then plugin removals (`kotlin-android`, kapt), then DSL fixes, then a clean release build and tests. Run the AGP Upgrade Assistant where available, and land the upgrade as its own change.
- **KMP modules:** see references/kmp.md (`com.android.application` cannot be combined with KMP in one module on AGP 9).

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
- R8 full mode has been the default since AGP 8.0, and AGP 9.x adds further R8 default changes (see AGP 9.x above). Do not set `android.enableR8.fullMode=false` without a documented reason; fix keep rules instead.
- Enable minification and resource shrinking (`isMinifyEnabled = true`, `isShrinkResources = true`) for release builds.
- Test the minified release build on a real device before shipping.
- Keep rules narrow. Use targeted `-keep` rules for reflection entry points, not `-keep class ** { *; }`.
- Upload `mapping.txt` for every release, and deobfuscate production stack traces with retrace.
- Debug classes missing in release-only crashes by checking reflection, serialization, and JNI boundaries.

## Native code and page size
- Apps with native `.so` files need 16 KB page-size alignment on 64-bit ABIs; see references/page-size.md.
- Before shipping, run `bash <skill-dir>/scripts/check_elf_alignment.sh <release.apk|.aab>` (the skill's script, not a project file of the same name).

## Verification tasks
- `bash <skill-dir>/scripts/verify.sh` looks up the project's available tasks and runs the ones that exist: formatting and static analysis (`ktlintCheck`, `spotlessCheck`, `detekt`), lint (`lintRelease`, else `lintDebug`, else `lint`), and unit tests (`testDebugUnitTest`, else `test`). It prints which tasks it skipped. Pass explicit task names to override.
