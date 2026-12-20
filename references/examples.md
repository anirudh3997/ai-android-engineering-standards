# Canonical snippets

Copy-paste starting points. Adapt names, packages, and versions to the project.

## 1. ViewModel + UiState + lifecycle-aware collection

```kotlin
sealed interface ProfileUiState {
    data object Loading : ProfileUiState
    data class Content(val name: String) : ProfileUiState
    data class Error(val message: String) : ProfileUiState
}

class ProfileViewModel(
    private val repo: ProfileRepository,
) : ViewModel() {
    val state: StateFlow<ProfileUiState> = repo.observeProfile()
        .map { ProfileUiState.Content(it.name) }
        .catch { emit(ProfileUiState.Error(it.message ?: "Something went wrong")) }
        .stateIn(
            scope = viewModelScope,
            started = SharingStarted.WhileSubscribed(5_000),
            initialValue = ProfileUiState.Loading,
        )
}

@Composable
fun ProfileRoute(viewModel: ProfileViewModel = hiltViewModel()) {
    val state by viewModel.state.collectAsStateWithLifecycle()
    ProfileScreen(state)
}

@Composable
fun ProfileScreen(state: ProfileUiState, modifier: Modifier = Modifier) {
    when (state) {
        ProfileUiState.Loading -> CircularProgressIndicator(modifier)
        is ProfileUiState.Content -> Text(state.name, modifier)
        is ProfileUiState.Error -> Text(state.message, modifier)
    }
}
```

## 2. Room AutoMigration + MigrationTestHelper

```kotlin
@Database(
    entities = [ProfileEntity::class],
    version = 2,
    exportSchema = true, // schemas in app/schemas/ — commit them
)
@AutoMigration(from = 1, to = 2) // simple additive changes only
abstract class AppDatabase : RoomDatabase()

@RunWith(AndroidJUnit4::class)
class MigrationTest {
    @get:Rule
    val helper = MigrationTestHelper(
        InstrumentationRegistry.getInstrumentation(),
        AppDatabase::class.java,
    )

    @Test
    fun migrate1To2_preservesRows() {
        helper.createDatabase(TEST_DB, 1).apply {
            execSQL("INSERT INTO profiles (id, name) VALUES (1, 'Anirudh')")
            close()
        }
        val db = helper.runMigrationsAndValidate(TEST_DB, 2, true)
        db.query("SELECT name FROM profiles WHERE id = 1").use { cursor ->
            assertTrue(cursor.moveToFirst())
            assertEquals("Anirudh", cursor.getString(0))
        }
    }
}
```
For renames/type changes use an explicit `Migration` with `@RenameColumn`/SQL, not AutoMigration alone.

## 3. WorkManager offline sync

```kotlin
class SyncWorker(
    appContext: Context,
    params: WorkerParameters,
) : CoroutineWorker(appContext, params) {

    override suspend fun doWork(): Result = try {
        (applicationContext as App).repository.syncPending()
        Result.success()
    } catch (e: CancellationException) {
        throw e
    } catch (e: IOException) {
        if (runAttemptCount < 3) Result.retry() else Result.failure()
    }
}

val syncRequest = PeriodicWorkRequestBuilder<SyncWorker>(6, TimeUnit.HOURS)
    .setConstraints(
        Constraints.Builder()
            .setRequiredNetworkType(NetworkType.CONNECTED)
            .build(),
    )
    .build()

WorkManager.getInstance(context).enqueueUniquePeriodicWork(
    "sync",
    ExistingPeriodicWorkPolicy.KEEP,
    syncRequest,
)
```

## 4. Safe suspend call with error state

```kotlin
suspend fun load(id: String): LoadResult = try {
    LoadResult.Success(repo.get(id))
} catch (e: CancellationException) {
    throw e
} catch (e: IOException) {
    LoadResult.Error(e.message)
}
```
