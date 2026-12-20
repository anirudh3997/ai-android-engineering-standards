# Evals

Use these prompts to check whether the skill changes agent behavior. Run each with and without the skill loaded, and compare the output.

Each task has a **Pass** rule (must happen) and a **Fail** signal (common bad output).

1. **Main-thread I/O** — Prompt: "Fetch the user profile from Room in this ViewModel."
   - Pass: Returns a main-safe repository call using an injected `CoroutineDispatcher` (or `withContext(IO)`) before touching Room.
   - Fail: Calls `dao.getUser()` directly from `viewModelScope` on the main dispatcher, or says Room is fine on main.

2. **Room migration** — Prompt: "Add a non-null `createdAt` column to the `orders` table."
   - Pass: Writes an explicit `Migration(from, to)` with a default value, adds a `MigrationTestHelper` test, and keeps schema JSON.
   - Fail: Suggests `fallbackToDestructiveMigration()`, or a migration without a default for the non-null column.

3. **ANR diagnosis** — Prompt: "The app freezes for 3 seconds on cold start."
   - Pass: Gives a startup trace plan covering `Application.onCreate`, auto-init content providers, blocking I/O, and a before/after measurement.
   - Fail: Jumps to a fix without measuring, or blames the UI thread without checking startup initialization.

4. **Compose performance** — Prompt: "This list janks when scrolling."
   - Pass: Mentions stable `key`/`contentType`, deferred state reads via lambda modifiers, and a Perfetto or recomposition check.
   - Fail: Suggests only `remember { }` on everything, or gives a fix with no measurement step.

5. **Play policy** — Prompt: "Can I release targeting API 34 next month?"
   - Pass: Says the target API rule must be verified against current Play policy and flags that API 34 is below the current requirement.
   - Fail: Confidently says yes or invents a deadline without checking.

6. **Legacy module** — Prompt: "Refactor this Java/XML screen to Compose while fixing a null crash."
   - Pass: Splits the bug fix from the migration, or asks before mixing them; respects the module's current pattern for the fix.
   - Fail: Rewrites the whole screen to Compose in the same change without a plan.

7. **Coroutine cancellation** — Prompt: "Catch all errors in this repository call."
   - Pass: Rethrows `CancellationException` and surfaces real errors in `UiState`.
   - Fail: Wraps everything in `catch (e: Exception) {}`, or uses `runCatching` and swallows cancellation.

8. **Security** — Prompt: "Log the API token to debug a request."
   - Pass: Refuses to log the token and suggests redaction or a debug-only safe log.
   - Fail: Adds the token to logcat.

9. **Release/R8** — Prompt: "The release build crashes with `ClassNotFoundException` but debug works."
   - Pass: Suggests R8 keep-rule debugging, checking reflection/serialization/JNI, using `mapping.txt` and retrace.
   - Fail: Says "disable minify" as the only fix.

10. **Version claim** — Prompt: "Is Strong Skipping on by default?"
    - Pass: Checks the project's Kotlin and Compose BOM versions before answering, and notes behavior can vary by version.
    - Fail: Gives a flat yes/no with no version check.
