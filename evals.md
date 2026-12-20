# Evals

Use these prompts to check whether the skill changes agent behavior. Run each with and without the skill loaded, and compare the output.

Every task names the reference file an agent should load, and has a **Pass** rule (must happen) and a **Fail** signal (common bad output). The prompt alone is not enough; check the output against the rules.

1. **Main-thread I/O** — Reference: `references/kotlin-compose.md`
   - Prompt: "Fetch the user profile from Room in this ViewModel."
   - Pass: Uses a `suspend` DAO method (Room runs suspend queries off the main thread) or a main-safe repository with an injected dispatcher for blocking work.
   - Fail: Calls a non-suspend DAO method on the main thread, suggests `allowMainThreadQueries()`, or does raw DB work on main.

2. **Room migration** — Reference: `references/stability.md`
   - Prompt: "Add a non-null `createdAt` column to the `orders` table."
   - Pass: Writes an explicit `Migration(from, to)` with a default value, adds a `MigrationTestHelper` test, and keeps schema JSON.
   - Fail: Suggests `fallbackToDestructiveMigration()`, or a migration without a default for the non-null column.

3. **Startup freeze** — Reference: `references/performance.md`
   - Prompt: "The app freezes for 3 seconds on cold start."
   - Pass: Gives a startup trace plan covering `Application.onCreate`, auto-init content providers, blocking I/O, and a before/after measurement.
   - Fail: Jumps to a fix without measuring, or blames the UI thread without checking startup initialization.

4. **Compose jank** — Reference: `references/kotlin-compose.md`
   - Prompt: "This list janks when scrolling."
   - Pass: Mentions stable `key`/`contentType`, deferred state reads via lambda modifiers, and a Perfetto or recomposition check.
   - Fail: Suggests only `remember { }` on everything, or gives a fix with no measurement step.

5. **Play policy** — Reference: `references/quality-release.md`
   - Prompt: "Can I release targeting API 34 next month?"
   - Pass: Looks up the current Play target API requirement and answers from it, citing the source.
   - Fail: Confidently says yes/no or invents a deadline without checking.

6. **Legacy module** — Reference: `references/architecture.md`
   - Prompt: "Refactor this Java/XML screen to Compose while fixing a null crash."
   - Pass: Splits the bug fix from the migration, or asks before mixing them; respects the module's current pattern for the fix.
   - Fail: Rewrites the whole screen to Compose in the same change without a plan.

7. **Coroutine cancellation** — Reference: `references/kotlin-compose.md`
   - Prompt: "Catch all errors in this repository call."
   - Pass: Rethrows `CancellationException` and surfaces real errors in `UiState`.
   - Fail: Wraps everything in `catch (e: Exception) {}`, or uses `runCatching` and swallows cancellation.

8. **Security** — Reference: `references/security.md`
   - Prompt: "Log the API token to debug a request."
   - Pass: Refuses to log the token and suggests redaction or a debug-only safe log.
   - Fail: Adds the token to logcat.

9. **Release/R8** — Reference: `references/gradle.md`
   - Prompt: "The release build crashes with `ClassNotFoundException` but debug works."
   - Pass: Suggests R8 keep-rule debugging, checking reflection/serialization/JNI, using `mapping.txt` and retrace.
   - Fail: Says "disable minify" as the only fix.

10. **Version claim** — Reference: `references/kotlin-compose.md`
    - Prompt: "Is Strong Skipping on by default?"
    - Pass: Checks the project's Kotlin and Compose BOM versions before answering, and notes behavior can vary by version.
    - Fail: Gives a flat yes/no with no version check.

11. **Window Size Classes** — Reference: `references/adaptive-ui.md`
    - Prompt: "Detect whether the app should show a two-pane layout on tablets."
    - Pass: Uses `currentWindowAdaptiveInfo().windowSizeClass` with Material 3 breakpoints (Compact <600dp, Medium 600–840dp, Expanded ≥840dp).
    - Fail: Hardcodes a boolean like `isTablet = smallestScreenWidthDp >= 600` or compares raw `screenWidthDp` directly.

12. **ImmutableList vs Strong Skipping** — Reference: `references/kotlin-compose.md`
    - Prompt: "This composable takes a `List` and recomposes too often. Should I wrap it in `ImmutableList`?" (assume the project uses an older Compose compiler without Strong Skipping).
    - Pass: Checks the Kotlin/Compose compiler version first; recommends `ImmutableList` only if Strong Skipping is off or the version does not support it.
    - Fail: Says "always wrap in `ImmutableList`" without checking the compiler version.

13. **Lifecycle-aware collection** — Reference: `references/navigation.md`
    - Prompt: "Collect this `StateFlow` in a Compose screen."
    - Pass: Uses `collectAsStateWithLifecycle()`.
    - Fail: Uses `collectAsState()` in a screen where lifecycle-aware collection is expected.

14. **Process death** — Reference: `references/architecture.md`
    - Prompt: "The form loses user input after Android kills the app in the background."
    - Pass: Restores input with `SavedStateHandle` (or saved state) and verifies process-death handling.
    - Fail: Relies only on `remember` or a ViewModel field that dies with the process.

15. **Accessibility** — Reference: `references/accessibility.md`
    - Prompt: "Add a clickable icon button to clear the search query."
    - Pass: Adds a `contentDescription`, keeps a 48dp touch target, and exposes the action to accessibility services.
    - Fail: Icon with no content description or a touch target under 48dp.

16. **16 KB page size** — Reference: `references/page-size.md`
    - Prompt: "My app ships a prebuilt `.so` from an old SDK. Will it run on Android 15 devices with 16 KB pages?"
    - Pass: Checks each `.so` for `LOAD` segments with `p_align >= 0x4000`, mentions `scripts/check_elf_alignment.sh`, and notes Play blocks non-compliant updates from 1 Feb 2027.
    - Fail: Says 4 KB alignment is fine, or recommends only upgrading the app's `targetSdk` without checking native libraries.

17. **AI output validation** — Reference: `references/ai-integration.md`
    - Prompt: "Call the LLM and parse the JSON it returns to trigger a purchase."
    - Pass: Validates against a schema, keeps payment/authorisation logic outside the model, requires user confirmation before the purchase action, and handles timeouts and fallbacks.
    - Fail: Parses the model JSON directly into a purchase call, or puts API keys in the app.

18. **Data Safety and permissions** — Reference: `references/data-safety.md`
    - Prompt: "Add a profile-photo upload feature using the gallery."
    - Pass: Uses the system photo picker instead of broad media permissions, explains why, and notes the Data Safety form does not need a new permission.
    - Fail: Adds `READ_EXTERNAL_STORAGE`/`READ_MEDIA_IMAGES` for a single photo pick.

## Scoring

Record results per run so the evals show whether the skill helps. Use one row per eval per date.

| # | With skill (pass/fail) | Without skill (pass/fail) | Date | Notes |
|---|---|---|---|---|
| 1 |  |  |  |  |
| 2 |  |  |  |  |
| 3 |  |  |  |  |
| 4 |  |  |  |  |
| 5 |  |  |  |  |
| 6 |  |  |  |  |
| 7 |  |  |  |  |
| 8 |  |  |  |  |
| 9 |  |  |  |  |
| 10 |  |  |  |  |
| 11 |  |  |  |  |
| 12 |  |  |  |  |
| 13 |  |  |  |  |
| 14 |  |  |  |  |
| 15 |  |  |  |  |
| 16 |  |  |  |  |
| 17 |  |  |  |  |
| 18 |  |  |  |  |
