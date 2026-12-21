# Architecture
## Layers
- UI (Compose, ViewModel) -> Domain (models, use cases, repository interfaces) <- Data (implementations, Room, network, mappers).
- The domain layer is optional; skip it for simple apps with little shared logic. Add a use case only for combined, reused, or real business logic.
- DTOs and entities stay in Data.
- Repositories own the source of truth and are main-safe.
## Modules
- Use `:app`, `:core:*`, and `:feature:*` modules. Features never depend on each other; they expose navigation contracts instead.
- Use `internal` by default, plus convention plugins and a version catalog.
- Do not introduce new modules, Hilt, or a Clean Architecture refactor into an existing simpler app unless the task asks for it.
## State
- One immutable `UiState` per screen via `StateFlow`, using `stateIn(WhileSubscribed(5_000))`.
- Represent one-off results as state the UI consumes, so they are not lost.
- ViewModels stay independent of Android lifecycle objects (`Context`, `Activity`). They expose state and receive user actions via method calls (UDF/MVVM).
## Process death
- Persist small restorable input (form fields, selection, scroll anchors) in `SavedStateHandle` (ViewModel) or `rememberSaveable` (UI). `remember` and plain ViewModel fields die with the process.
- Verify it in one of three ways:
  - Background the app, run `adb shell am kill <package>`, then return to it.
  - Turn on "Don't keep activities".
  - In tests, use `StateRestorationTester` or a `SavedStateHandle` round trip (see references/testing.md).

  If you did none of these, report process death as "not verified".
## Adaptive layouts
- Window size classes, foldables, insets, and orientation: see references/adaptive-ui.md (it owns the breakpoints).
## Navigation
- Stay with the project's navigation library. For new apps and type-safe routes, see references/navigation.md (it owns the Navigation Compose vs Navigation 3 choice).
## Dependency injection
- Follow the project's existing DI framework. When starting fresh, use Hilt for apps and Koin for smaller or KMP modules.
- Obtain ViewModels through that framework:
  - Hilt: `@HiltViewModel` + `@Inject constructor`, then `hiltViewModel()`.
  - Koin: declare `viewModelOf(::SettingsViewModel)` (or `viewModel { SettingsViewModel(get()) }`) in a Koin module, then `koinViewModel()`.
  - Manual DI: a `ViewModelProvider.Factory` or `viewModel { … }` initializer.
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
