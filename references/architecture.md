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
## Principles
- SRP: split classes that change for different reasons.
- DIP: depend on interfaces at layer boundaries, not for every class.
- Prefer composition to inheritance. Avoid `BaseViewModel` hierarchies.
