# Architecture
## Layers
- UI (Compose, ViewModel) -> Domain (models, use cases, repository interfaces) <- Data (implementations, Room, network, mappers).
- The domain layer is optional: skip it for simple apps with little shared logic. Add a use case only for combined, reused, or real business logic.
- DTOs and entities stay in Data.
- Repositories own the source of truth and are main-safe.
## Modules
- `:app`, `:core:*`, `:feature:*`. Features never depend on each other; expose navigation contracts.
- Use `internal` by default, convention plugins and a version catalog.
- Do not introduce new modules, Hilt, or a Clean Architecture refactor into an existing simpler app unless the task asks for it.
## State
- One immutable `UiState` per screen via `StateFlow`, using `stateIn(WhileSubscribed(5_000))`.
- Persist small restorable input in `SavedStateHandle`.
- Represent one-off results as state the UI consumes, so they are not lost.
- ViewModels stay independent of Android lifecycle objects (`Context`, `Activity`). Expose state and receive user actions via method calls (UDF/MVVM).
## Adaptive layouts
- Use Material 3 Window Size Classes via `currentWindowAdaptiveInfo().windowSizeClass` instead of hardcoded boolean tablet checks.
- Breakpoints: Compact <600dp, Medium 600–840dp, Expanded ≥840dp.
- Foldables, edge-to-edge insets, and resizable windows: see references/adaptive-ui.md.
## Navigation
- Use Navigation Compose with type-safe routes (`@Serializable` route objects), not string routes.
- Navigation 3 for new multi-screen apps, lifecycle-aware effects, and predictive back: see references/navigation.md.
## Dependency injection
- Follow the project's existing DI framework. If starting fresh, Hilt for apps, Koin for smaller or KMP modules.
- Do not add Hilt to a project that uses manual DI or Koin unless the task is the migration.
- Inject interfaces at layer boundaries; do not inject `Context` into ViewModels.
- Scope objects to the smallest lifetime that is correct; avoid app-scoped state holders for screen data.
## Principles
- SRP: split classes that change for different reasons.
- DIP: depend on interfaces at layer boundaries, not for every class.
- Prefer composition to inheritance. Avoid `BaseViewModel` hierarchies.
## Legacy modules
- Isolate Java/XML code behind existing interfaces. New code in the same feature should match the module's current pattern unless the task is a migration.
- Do not start a Compose migration inside an unrelated bug fix. If migration is the task, migrate screen by screen with tests.
