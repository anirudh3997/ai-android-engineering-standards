# Navigation and lifecycle

## Choosing a library
- Existing app: stay with what it uses (Navigation Compose 2.x, Navigation 3, or fragments) unless the task is the migration.
- New Compose app: Navigation 3 has been stable since 1.0 (November 2025) and is a good default. Navigation Compose 2.x with type-safe routes is still supported. Check the current version of either before adding it.

## Navigation Compose 2.x
- Use type-safe routes (`@Serializable` route objects), not string routes.
- Pass IDs in routes, not large objects. Let the destination load data from the repository.
- Keep navigation calls out of composable business logic; pass lambdas from the screen root.
- Handle deep links at the nav graph level, and validate arguments before use (see references/security.md).
- Keep the back stack minimal: use `popUpTo`/`launchSingleTop` for tab and deep-link flows.

## Navigation 3
- The back stack is state that the app owns:
  - Destinations are `NavKey` types, usually `@Serializable`.
  - The stack comes from `rememberNavBackStack(...)`.
  - `NavDisplay(backStack = …, onBack = …, entryProvider = entryProvider { entry<Key> { … } })` renders it.
- There is no nav graph. To navigate, add or remove keys on the back stack.
- Scope ViewModels to each entry with the ViewModel entry decorator (`rememberViewModelStoreNavEntryDecorator()`), and keep saveable state with the saveable-state decorator.
- Plan a migration from Navigation 2 as its own task, done in one change. Navigation 2 and 3 do not share one back stack, so do not mix them in the same flow.

## Lifecycle-aware effects
- Collect flows with `collectAsStateWithLifecycle()`, and use `repeatOnLifecycle(Lifecycle.State.STARTED)` in non-Compose collectors.
- Use `LifecycleStartEffect`/`LifecycleResumeEffect` to bind to the lifecycle instead of overriding `Activity.onStart`/`onResume`.
- Use `DisposableEffect` for register/unregister pairs, with keys that restart the effect when they change.
- `LaunchedEffect(Unit)` runs again whenever the composable re-enters composition: returning to the destination, a configuration change, or Activity recreation. Work that must run once per screen instance, such as the initial load, belongs in the ViewModel (in `init` or a `stateIn` flow).

## Back handling and predictive back
- Apps targeting API 36 (Android 16): predictive back is on by default, `Activity.onBackPressed()` is not called, and `KeyEvent.KEYCODE_BACK` is not dispatched. Before raising targetSdk to 36, move every `onBackPressed()` override and back-key handler to one of these:
  - Views: `OnBackPressedCallback` / `OnBackPressedDispatcher`.
  - Compose: `BackHandler` / `PredictiveBackHandler`.

  `android:enableOnBackInvokedCallback="false"` is only a temporary opt-out.
- Apps targeting API 33–35: opt in with `android:enableOnBackInvokedCallback="true"` after doing the same migration.
- Intercept back only when there is UI state to dismiss, such as a search mode. Otherwise disable the callback so the system can animate back to home.
- Do not override `Activity.onBackPressed()` in new code.
