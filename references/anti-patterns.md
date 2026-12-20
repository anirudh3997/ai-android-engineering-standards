# Side effects and state
- No side effects in composition. Use `LaunchedEffect` and `DisposableEffect` with correct keys.
- Collect with `collectAsStateWithLifecycle()` so collection pauses in the background.
- Hoist state; accept a `Modifier` parameter in reusable composables.
- `remember` costly calculations with correct keys. `derivedStateOf` only when input changes more often than output.
- Never write state already read in the same composition.
- Leave Android lifecycle callbacks (onStart/onResume/onStop) to Compose lifecycle effects; see references/navigation.md.
- Handle edge-to-edge insets and adaptive window sizes; see references/adaptive-ui.md.

## Negative examples

### 1. Non-suspend Room call on the main thread
Bad:
```kotlin
val user = database.userDao().getUserBlocking() // main thread; requires allowMainThreadQueries()
```
Good — suspend DAO or main-safe repository:
```kotlin
class UserRepository(private val dao: UserDao) {
    suspend fun getUser(id: String): User = dao.getUser(id) // Room runs suspend queries off main
}
```

### 2. State read in composition causing every-frame recomposition
Bad:
```kotlin
Box(Modifier.offset(y = scrollState.value.dp))
```
Good — deferred read in layout phase:
```kotlin
Box(Modifier.offset { IntOffset(0, scrollState.value) })
```

### 3. Swallowing cancellation
Bad:
```kotlin
try { repository.sync() } catch (e: Exception) { /* ignored */ }
```
Good:
```kotlin
try {
    repository.sync()
} catch (e: CancellationException) {
    throw e
} catch (e: IOException) {
    _uiState.update { it.copy(error = e.message) }
}
```

### 4. Passing Context into a ViewModel
Bad:
```kotlin
class ProfileViewModel(private val context: Context) : ViewModel() // leaks Activity/lifecycle; use AndroidViewModel only as a last resort
```
Good — inject a repository and expose state:
```kotlin
class ProfileViewModel(private val repo: ProfileRepository) : ViewModel() {
    val state: StateFlow<ProfileUiState> = repo.observe()
        .map { ProfileUiState.Content(it) }
        .stateIn(viewModelScope, SharingStarted.WhileSubscribed(5_000), ProfileUiState.Loading)
}
```

### 5. remember vs rememberSaveable
Bad — lost on process death:
```kotlin
var query by remember { mutableStateOf("") }
```
Good:
```kotlin
var query by rememberSaveable { mutableStateOf("") }
```
For screen state that must survive process death, keep it in `SavedStateHandle` instead.

### 6. collectAsState in a screen
Bad:
```kotlin
val state by viewModel.state.collectAsState() // keeps collecting while the screen is in the background
```
Good:
```kotlin
val state by viewModel.state.collectAsStateWithLifecycle()
```

### 7. GlobalScope
Bad:
```kotlin
GlobalScope.launch { repository.refresh() } // unstructured; outlives the screen
```
Good:
```kotlin
viewModelScope.launch { repository.refresh() }
```
Use `rememberCoroutineScope()` in composables for UI-scoped work.

### 8. Destructive migration on production data
Bad:
```kotlin
Room.databaseBuilder(...).fallbackToDestructiveMigration().build()
```
Good — an explicit, tested migration:
```kotlin
Room.databaseBuilder(...).addMigrations(MIGRATION_1_2).build()
```

### 9. String routes
Bad:
```kotlin
navController.navigate("user/$id") // typo-prone, no compile-time check
```
Good:
```kotlin
@Serializable data class UserRoute(val id: String)
navController.navigate(UserRoute(id))
```

### 10. Hardcoded tablet boolean
Bad:
```kotlin
val isTablet = context.resources.configuration.smallestScreenWidthDp >= 600
```
Good:
```kotlin
val sizeClass = currentWindowAdaptiveInfo().windowSizeClass.windowWidthSizeClass
```
