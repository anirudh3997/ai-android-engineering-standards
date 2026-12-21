# Kotlin Multiplatform (KMP)
- Keep shared business logic in `commonMain`. Platform APIs go in `androidMain`/`iosMain`, through `expect`/`actual` or interfaces.
- Do not leak Android types into `commonMain`; wrap platform behaviour behind interfaces.
- Compose Multiplatform can share composables, but verify which Compose APIs are common and which are platform-specific.
- At iOS interop boundaries, keep Kotlin/Native object lifetimes and main-thread rules in mind, and run tests on both targets. The legacy Kotlin/Native memory model and object freezing were removed in Kotlin 1.9.20; do not add `freeze()` or old memory-model workarounds.
- Keep platform-specific dependencies out of `commonMain` and out of the shared module's API surface.
- Android target plugin: new KMP library modules use `com.android.kotlin.multiplatform.library`. With that plugin the Android host-test source set is `androidHostTest`, and tests must be enabled with `withHostTest {}`. Projects still on `com.android.library` use `androidUnitTest`.
- AGP 9+: `com.android.application` cannot be combined with the Kotlin Multiplatform plugin in the same module. Move the Android app entry point (Activity, `Application`, manifest, app resources) to a separate `:app` module with `com.android.application`, and make it depend on the shared module built with `com.android.kotlin.multiplatform.library` (`kotlin { android { … } }` DSL).
- Add KMP-specific CI checks when both targets exist, for example `iosSimulatorArm64Test`, the Android host tests, or `allTests`. Check the task names with `./gradlew tasks --all`.
- This file applies only to KMP projects. Pure Android work uses references/gradle.md and references/kotlin-compose.md.
