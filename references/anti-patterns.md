# Bad vs. good code pairs

Common bugs and their fixes. The rules behind them are in references/kotlin-compose.md, references/navigation.md, references/adaptive-ui.md, and references/security.md.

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
Bad — reads the scroll position during composition, so it recomposes on every scrolled pixel:
```kotlin
val offsetY = with(LocalDensity.current) { scrollState.value.toDp() }
Box(Modifier.offset(y = offsetY))
```
Good — the same offset in pixels, read in the layout phase, so scrolling causes no recomposition:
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
    _uiState.update { it.copy(error = R.string.error_offline) }
}
```

### 4. Passing Context into a ViewModel
Bad:
```kotlin
class ProfileViewModel(private val context: Context) : ViewModel() // leaks Activity/lifecycle; use AndroidViewModel only as a last resort
```
Good — inject a repository and expose state; upstream errors become state instead of crashing `viewModelScope`:
```kotlin
class ProfileViewModel(private val repo: ProfileRepository) : ViewModel() {
    val state: StateFlow<ProfileUiState> = repo.observe()
        .map<Profile, ProfileUiState> { ProfileUiState.Content(it.name) }
        .catch { emit(ProfileUiState.Error(R.string.error_generic)) }
        .stateIn(viewModelScope, SharingStarted.WhileSubscribed(5_000), ProfileUiState.Loading)
}
```
To add a retry path, see references/examples.md #1.

### 5. remember vs rememberSaveable
Bad — lost on rotation and process death:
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
Use `rememberCoroutineScope()` in composables for UI-scoped work, and WorkManager for work that must outlive the app process.

### 8. Destructive migration on production data
Bad:
```kotlin
Room.databaseBuilder(...).fallbackToDestructiveMigration().build()
```
Good — explicit, tested migrations (auto-migrations are declared in `@Database(autoMigrations = …)`):
```kotlin
Room.databaseBuilder(...).addMigrations(MIGRATION_2_3).build()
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
val twoPane = currentWindowAdaptiveInfoV2().windowSizeClass // adaptive 1.3.0+; older: currentWindowAdaptiveInfo()
    .isWidthAtLeastBreakpoint(WindowSizeClass.WIDTH_DP_EXPANDED_LOWER_BOUND)
```
Do not use the deprecated `windowWidthSizeClass` in new code.

### 11. Logging a token "only in debug"
Bad:
```kotlin
if (BuildConfig.DEBUG) Log.d(TAG, "token=$token") // debug builds reach QA; logcat ends up in bug reports
```
Good — never log the secret or any part of it; log a one-way fingerprint and redact headers:
```kotlin
val fingerprint = MessageDigest.getInstance("SHA-256").digest(token.toByteArray()).take(4).joinToString("") { "%02x".format(it) }
Log.d(TAG, "token len=${token.length} sha256=$fingerprint…") // enough to tell tokens apart, not to reuse one
HttpLoggingInterceptor().apply { redactHeader("Authorization"); redactHeader("Cookie") }
```

### 12. Overriding onBackPressed
Bad — never called for apps targeting API 36:
```kotlin
override fun onBackPressed() { if (searchOpen) closeSearch() else super.onBackPressed() }
```
Good:
```kotlin
BackHandler(enabled = searchOpen) { closeSearch() } // Compose; in Views use an OnBackPressedCallback
```
