# Navigation and lifecycle

## Navigation Compose
- Use type-safe routes (`@Serializable` route objects) with Navigation Compose, not string routes.
- Pass IDs in routes, not large objects. Let the destination load data from the repository.
- Keep navigation calls out of composable business logic; pass lambdas from the screen root.
- Handle deep links at the nav graph level; validate arguments before use.
- Keep the back stack minimal: use `popUpTo`/`launchSingleTop` for tab and deep-link flows.

## Navigation 3
- For new multi-screen apps, evaluate Navigation 3 (back stack as a first-class state list, `NavEntry`, `NavBackStack`-style APIs) per current Android guidance; check the version and stability status before adopting it in an existing app.
- Do not mix Navigation 2 and Navigation 3 in the same graph; migrate screen by screen behind the nav abstraction.
- If the project already uses Navigation Compose 2.x, stay with it unless the task is the migration.

## Lifecycle-aware effects
- Collect flows with `collectAsStateWithLifecycle()`; use `repeatOnLifecycle(Lifecycle.State.STARTED)` in non-Compose collectors.
- Use `LifecycleStartEffect`/`LifecycleResumeEffect` for binding to the lifecycle instead of overriding `Activity.onStart`/`onResume`.
- `DisposableEffect` for register/unregister pairs; correct keys so effects restart when the key changes.
- Do not launch work in `LaunchedEffect(Unit)` that should survive recomposition but must run once per screen entry; use the ViewModel for that.

## Predictive back
- Declare `android:enableOnBackInvokedCallback="true"`; handle back with `PredictiveBackHandler` in Compose or `OnBackPressedDispatcher` in Views.
- Intercept back only when there is UI state to dismiss; otherwise let the system handle it.
- Do not override `Activity.onBackPressed()` in new code.
