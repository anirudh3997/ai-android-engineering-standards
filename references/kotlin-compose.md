# Kotlin and Compose
## Kotlin
- Prefer `val`, data classes and sealed interfaces; use exhaustive `when`.
- Treat platform and server values as nullable until validated.
- Follow the project's test stack. Default to JUnit + Truth or AssertJ + Turbine for flows; use Kotest or MockK only where the project already uses them or the user asks.
## Coroutines and Flow
- Structured concurrency only. Inject dispatchers.
- `IO` for blocking I/O, `Default` for CPU work.
- Rethrow `CancellationException`; `runCatching` catches it, so handle it.
- Every other caught exception must reach `UiState` (with retry where useful). An empty `catch` block is a defect, not a fix.
- `async` for independent parallel work; `supervisorScope` when one failure must not cancel siblings.
- Cancellation is cooperative: call `ensureActive()` in long loops.
## Compose
- No side effects in composition. Use `LaunchedEffect` and `DisposableEffect` with correct keys.
- Collect with `collectAsStateWithLifecycle()` to pause flow collection in background and save battery.
- Strong Skipping: default in Kotlin 2.0.20+ Compose compiler, but behavior varies with Compose BOM and compiler version. Verify the project's versions before relying on it; do not assume a BOM version.
- Wrap unstable collections in `ImmutableList` only when Strong Skipping is not enabled or the compiler version does not support it. With Strong Skipping on recent compiler versions, parameters are compared by instance equality and wrapping is usually unnecessary; check the version first.
- Hoist state; accept a `Modifier` parameter in reusable composables.
- Give lazy lists stable `key` and `contentType`.
- Defer frequently changing reads using lambda modifiers (`offset {}`, `graphicsLayer {}`).
- `remember` costly calculations with correct keys. `derivedStateOf` only when input changes more often than output.
- Never write state already read in the same composition.
- Put strings and dimensions in resources or the theme. Add previews for key states.
- Localize user-facing strings through `stringResource`; do not hardcode text in composables.
- WorkManager and background limits: see references/networking.md and references/examples.md.
## UI platform
- Handle edge-to-edge insets, predictive back, large or resizable screens (see references/adaptive-ui.md), and lifecycle effects (see references/navigation.md).

## Bad vs. good pairs
Common anti-patterns with fixes: references/anti-patterns.md. Canonical snippets: references/examples.md.
