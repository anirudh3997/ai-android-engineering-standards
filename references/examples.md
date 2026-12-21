# Canonical snippets

Starting points to adapt, not to paste blindly. Match names, packages, DI framework, and library versions to the project. These use Room 2.x, WorkManager 2.8+, and Lifecycle 2.6+ APIs.

## 1. ViewModel + UiState + lifecycle-aware collection

```kotlin
sealed interface ProfileUiState {
    data object Loading : ProfileUiState
    data class Content(val name: String) : ProfileUiState
    data class Error(@StringRes val messageRes: Int) : ProfileUiState // localized, no raw exception text
}

class ProfileViewModel(
    private val repo: ProfileRepository,
) : ViewModel() {
    private val retryTrigger = MutableStateFlow(0)

    @OptIn(ExperimentalCoroutinesApi::class)
    val state: StateFlow<ProfileUiState> = retryTrigger
        .flatMapLatest {
            repo.observeProfile()
                .map<Profile, ProfileUiState> { ProfileUiState.Content(it.name) }
                .onStart { emit(ProfileUiState.Loading) }
                // catch ends this inner flow only; retry() starts a new one
                .catch { e -> emit(ProfileUiState.Error(e.toMessageRes())) }
        }
        .stateIn(
            scope = viewModelScope,
            started = SharingStarted.WhileSubscribed(5_000),
            initialValue = ProfileUiState.Loading,
        )

    fun retry() {
        retryTrigger.update { it + 1 }
    }
}

private fun Throwable.toMessageRes(): Int = when (this) {
    is IOException -> R.string.error_offline
    else -> R.string.error_generic // also record a non-fatal without personal data
}

// Get the ViewModel through the project's DI:
//   Hilt:   hiltViewModel()   (requires @HiltViewModel + @Inject constructor on ProfileViewModel)
//   Koin:   koinViewModel()
//   Manual: viewModel { ProfileViewModel(appContainer.profileRepository) }
@Composable
fun ProfileRoute(viewModel: ProfileViewModel) {
    val state by viewModel.state.collectAsStateWithLifecycle()
    ProfileScreen(state, onRetry = viewModel::retry)
}

@Composable
fun ProfileScreen(state: ProfileUiState, onRetry: () -> Unit, modifier: Modifier = Modifier) {
    when (state) {
        ProfileUiState.Loading -> CircularProgressIndicator(modifier)
        is ProfileUiState.Content -> Text(state.name, modifier)
        is ProfileUiState.Error -> Column(modifier) {
            Text(stringResource(state.messageRes))
            Button(onClick = onRetry) { Text(stringResource(R.string.retry)) }
        }
    }
}
```

## 2. Room AutoMigration + MigrationTestHelper

Schema export, in the module's `build.gradle.kts`:
```kotlin
plugins {
    id("com.google.devtools.ksp")
    id("androidx.room") // Room Gradle plugin: exports schemas and adds them to androidTest assets
}

room {
    schemaDirectory("$projectDir/schemas") // commit schemas/; 1.json must exist before bumping to version 2
}

// Without the Room Gradle plugin:
// ksp { arg("room.schemaLocation", "$projectDir/schemas") }
// android { sourceSets.getByName("androidTest").assets.srcDir("$projectDir/schemas") }
```

Entity, database, and migration test:
```kotlin
@Entity(tableName = "profiles")
data class ProfileEntity(
    @PrimaryKey val id: Long,
    val name: String,
    @ColumnInfo(defaultValue = "0") val createdAt: Long, // added in v2: NOT NULL needs a default
)

@Database(
    entities = [ProfileEntity::class],
    version = 2,
    exportSchema = true,
    autoMigrations = [AutoMigration(from = 1, to = 2)], // additive changes only
)
abstract class AppDatabase : RoomDatabase() {
    abstract fun profileDao(): ProfileDao
}

private const val TEST_DB = "migration-test"

@RunWith(AndroidJUnit4::class)
class MigrationTest {
    @get:Rule
    val helper = MigrationTestHelper(
        InstrumentationRegistry.getInstrumentation(),
        AppDatabase::class.java, // discovers the declared auto-migrations
    )

    @Test
    fun migrate1To2_preservesRowsAndDefaultsCreatedAt() {
        helper.createDatabase(TEST_DB, 1).apply {
            execSQL("INSERT INTO profiles (id, name) VALUES (1, 'Ada')")
            close()
        }
        val db = helper.runMigrationsAndValidate(TEST_DB, 2, true)
        db.query("SELECT name, createdAt FROM profiles WHERE id = 1").use { cursor ->
            assertTrue(cursor.moveToFirst())
            assertEquals("Ada", cursor.getString(0))
            assertEquals(0L, cursor.getLong(1))
        }
    }
}
```
- Renames and deletions: declare `AutoMigration(from = 2, to = 3, spec = AppDatabase.RenameNameToDisplayName::class)`, and put `@RenameColumn(tableName = "profiles", fromColumnName = "name", toColumnName = "displayName")` (or `@DeleteColumn`, `@RenameTable`, `@DeleteTable`) on a nested `class RenameNameToDisplayName : AutoMigrationSpec`.
- Type changes, splits, and backfills: write an explicit `Migration(from, to)` with SQL and register it with `addMigrations(...)`. Mind the SQLite version limits in references/stability.md.
- This is the Room 2.x test API. If the project uses Room 3, follow its driver-based `MigrationTestHelper` in the current docs.

## 3. WorkManager offline sync

```kotlin
@HiltWorker
class SyncWorker @AssistedInject constructor(
    @Assisted appContext: Context,
    @Assisted params: WorkerParameters,
    private val repository: SyncRepository, // injected, so tests can pass a fake
) : CoroutineWorker(appContext, params) {

    override suspend fun doWork(): Result = try {
        repository.syncPending()
        Result.success()
    } catch (e: CancellationException) {
        throw e // stopped by WorkManager (constraints lost, cancelled): let it propagate
    } catch (e: Exception) {
        if (e.isTransient() && runAttemptCount < MAX_ATTEMPTS) Result.retry() else Result.failure()
    }

    private fun Exception.isTransient(): Boolean = when (this) {
        is IOException -> true                               // network errors and timeouts
        is HttpException -> code() >= 500 || code() == 429  // Retrofit: server errors and throttling
        is SQLiteDatabaseLockedException -> true             // other SQLite errors are bugs: fail
        else -> false
    }

    companion object {
        const val MAX_ATTEMPTS = 5
    }
}

// Hilt: provide HiltWorkerFactory, and remove the default initializer from the manifest
// (tools:node="remove" on the androidx.work.WorkManagerInitializer meta-data).
@HiltAndroidApp
class App : Application(), Configuration.Provider {
    @Inject lateinit var workerFactory: HiltWorkerFactory

    override val workManagerConfiguration: Configuration
        get() = Configuration.Builder().setWorkerFactory(workerFactory).build()
}

val syncRequest = PeriodicWorkRequestBuilder<SyncWorker>(6, TimeUnit.HOURS)
    .setConstraints(
        Constraints.Builder()
            .setRequiredNetworkType(NetworkType.CONNECTED)
            .build(),
    )
    .setBackoffCriteria(BackoffPolicy.EXPONENTIAL, 30, TimeUnit.SECONDS)
    .build()

WorkManager.getInstance(context).enqueueUniquePeriodicWork(
    "sync",
    ExistingPeriodicWorkPolicy.UPDATE, // applies changed constraints without resetting the schedule
    syncRequest,
)
```
- Koin projects use Koin's WorkManager integration (`workManagerFactory()`). Manual DI uses a custom `WorkerFactory` that builds `SyncWorker` with its repository.
- Test with `TestListenableWorkerBuilder<SyncWorker>(context).setWorkerFactory(testFactory).build()`. Never cast `applicationContext` to the app class to reach dependencies.

## 4. Safe suspend call with error state

```kotlin
suspend fun load(id: String): LoadResult = try {
    LoadResult.Success(repo.get(id))
} catch (e: CancellationException) {
    throw e
} catch (e: IOException) {
    LoadResult.Error(cause = e) // the ViewModel maps the cause to a localized message
}
```
