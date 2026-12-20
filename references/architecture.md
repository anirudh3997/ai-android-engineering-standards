# Architecture
## Layers
- UI (Compose, ViewModel) -> Domain (models, use cases, repository interfaces) <- Data (implementations, Room, network, mappers).
- DTOs and entities stay in Data.
- Repositories own the source of truth and are main-safe.
- Add a use case only for combined, reused or real business logic.
## Modules
- `:app`, `:core:*`, `:feature:*`. Features never depend on each other; expose navigation contracts.
- Use `internal` by default, convention plugins and a version catalog.
## State
- One immutable `UiState` per screen via `StateFlow`, using `stateIn(WhileSubscribed(5_000))`.
- Persist small restorable input in `SavedStateHandle`.
- Represent one-off results as state the UI consumes, so they are not lost.
- ViewModels stay independent of Android lifecycle objects (`Context`, `Activity`). Expose state and receive user actions via method calls (UDF/MVVM).
## Adaptive layouts
- Use Material 3 Window Size Classes via `currentWindowAdaptiveInfo().windowSizeClass` instead of hardcoded boolean tablet checks.
- Breakpoints: Compact <600dp, Medium 600–840dp, Expanded ≥840dp.
- Support large or resizable screens, foldables, and edge-to-edge insets.
## Navigation
- Use Navigation Compose with type-safe routes (`@Serializable` route objects), not string routes.
- Pass IDs in routes, not large objects. Let the destination load data from the repository.
- Keep navigation calls out of composables' business logic; pass lambdas from the screen root.
- Handle predictive back and deep links at the nav graph level.
## Dependency injection
- Follow the project's existing DI framework. If starting fresh, Hilt for apps, Koin for smaller or KMP modules.
- Inject interfaces at layer boundaries; do not inject `Context` into ViewModels.
- Scope objects to the smallest lifetime that is correct; avoid app-scoped state holders for screen data.
## Principles
- SRP: split classes that change for different reasons.
- DIP: depend on interfaces at layer boundaries, not for every class.
- Prefer composition to inheritance. Avoid `BaseViewModel` hierarchies.
## Legacy modules
- Isolate Java/XML code behind existing interfaces. New code in the same feature should match the module's current pattern unless the task is a migration.
- Do not start a Compose migration inside an unrelated bug fix. If migration is the task, migrate screen by screen with tests.
