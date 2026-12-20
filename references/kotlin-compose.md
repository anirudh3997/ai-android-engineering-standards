# Kotlin and Compose
## Kotlin
- Prefer `val`, data classes and sealed interfaces; use exhaustive `when`.
- Treat platform and server values as nullable until validated.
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
- Leverage Strong Skipping Mode (default in Kotlin 2.0.20+) to allow composables with unstable parameters to skip via instance equality (`===`).
- Hoist state; accept a `Modifier` parameter in reusable composables.
- Give lazy lists stable `key` and `contentType`.
- Defer frequently changing reads using lambda modifiers (`offset {}`, `graphicsLayer {}`).
- `remember` costly calculations with correct keys. `derivedStateOf` only when input changes more often than output.
- Never write state already read in the same composition.
- Put strings and dimensions in resources or the theme. Add previews for key states.
## UI platform
- Handle edge-to-edge insets, predictive back and large or resizable screens.
