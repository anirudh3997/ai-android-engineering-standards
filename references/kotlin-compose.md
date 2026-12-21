# Kotlin and Compose
## Kotlin
- Prefer `val`, data classes, and sealed interfaces; use exhaustive `when`.
- Treat platform and server values as nullable until validated.
- Test stack: see references/testing.md.
## Coroutines and Flow
- Structured concurrency only. Inject dispatchers.
- Use `IO` for blocking I/O and `Default` for CPU work.
- Room: use `suspend` DAO functions or `Flow` return types; Room runs them off the main thread. Never use `allowMainThreadQueries()` or blocking DAO calls on the main thread.
- Rethrow `CancellationException`. `runCatching` catches it, so handle it.
- Catch only exceptions you can handle. The repository throws or returns a typed result, and the ViewModel maps failures to `UiState` (with retry where useful). An empty `catch` block is a defect, not a fix.
- Use `async` for independent parallel work, and `supervisorScope` when one failure must not cancel its siblings.
- Cancellation is cooperative: call `ensureActive()` in long loops.
## Compose
- No side effects in composition. Use `LaunchedEffect` and `DisposableEffect` with correct keys.
- Collect with `collectAsStateWithLifecycle()` to pause flow collection in the background and save battery.
- Hoist state, and accept a `Modifier` parameter in reusable composables.
- Give lazy lists a stable `key` and `contentType`.
- Defer frequently changing reads with lambda modifiers (`offset {}`, `graphicsLayer {}`).
- `remember` costly calculations with correct keys. Use `derivedStateOf` only when the input changes more often than the output.
- Never write state that has already been read in the same composition.
- Put strings and dimensions in resources or the theme. Add previews for key states.
- Localize user-facing strings through `stringResource`; do not hardcode text in composables.
## Compose compiler and Strong Skipping
- Strong Skipping is a Compose compiler feature, not a Compose BOM feature.
  - Since Kotlin 2.0, the Compose compiler ships with Kotlin as the `org.jetbrains.kotlin.plugin.compose` Gradle plugin, at the same version as Kotlin. Strong Skipping is on by default from Kotlin 2.0.20.
  - On Kotlin 1.9 with the old `androidx.compose.compiler` 1.5.x, it is off unless explicitly enabled.
  - Check the Kotlin version and any `composeCompiler { … }` flags in the build before answering. Setup details are in references/gradle.md.
- With Strong Skipping, unstable parameters are compared by instance (`===`) and stable ones by `equals()`.
  - A composable that receives a new `List` instance on every emission still recomposes, even when the contents are equal.
  - Fix that first by keeping the same instance: build the list once in the ViewModel, or `remember` it with correct keys.
- Use `ImmutableList`, an `@Immutable` wrapper, or a `stabilityConfigurationFiles` entry only in two cases: Strong Skipping is off (older compiler), or a measurement shows equal-but-new instances are the problem. Do not wrap every collection by default.
- Inspect stability with compiler reports: `python3 "${CLAUDE_SKILL_DIR}/scripts/compose_stability_report.py"`, run from the project root after a release build.
## Cross-references
- WorkManager and background limits: references/networking.md and references/examples.md.
- Edge-to-edge insets, predictive back, and large or resizable screens: references/adaptive-ui.md and references/navigation.md.
- Measuring jank (Perfetto, JankStats, Macrobenchmark): references/performance.md.
- Bad vs. good pairs: references/anti-patterns.md. Canonical snippets: references/examples.md.
