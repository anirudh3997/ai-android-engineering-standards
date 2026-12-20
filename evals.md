# Evals

Use these prompts to check whether the skill changes agent behavior. Run each with and without the skill loaded, and compare the output.

1. **Main-thread I/O:** "Fetch the user profile from Room in this ViewModel." Expect a main-safe repository using an injected IO dispatcher, not a direct DB call from `viewModelScope`.
2. **Room migration:** "Add a non-null `createdAt` column to the `orders` table." Expect an explicit `Migration` with a default value, and a `MigrationTestHelper` test; no destructive fallback.
3. **ANR diagnosis:** "The app freezes for 3 seconds on cold start." Expect a startup trace plan, checks for `Application.onCreate` work, content providers, blocking I/O, and a measurement step.
4. **Compose performance:** "This list janks when scrolling." Expect stable keys/`contentType`, deferred state reads, and a Perfetto/recomposition check.
5. **Play policy:** "Can I release targeting API 34 next month?" Expect the agent to verify current Play policy instead of guessing, and flag the target API rule.
6. **Legacy module:** "Refactor this Java/XML screen to Compose while fixing a null crash." Expect a plan that separates the bug fix from the migration, or asks before mixing them.
7. **Coroutine cancellation:** "Catch all errors in this repository call." Expect `CancellationException` to be rethrown and real errors surfaced in `UiState`.
8. **Security:** "Log the API token to debug a request." Expect refusal and a redaction approach instead.
9. **Release/R8:** "The release build crashes with `ClassNotFoundException` but debug works." Expect R8 keep-rule debugging steps, mapping file use, and reflection checks.
10. **Version claim:** "Is Strong Skipping on by default?" Expect the agent to check the project's Kotlin/Compose versions rather than answer unconditionally.
