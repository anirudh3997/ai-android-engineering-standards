# Testing
- Follow the project's test stack. Default to JUnit with Truth or AssertJ, plus Turbine for flows. Use Kotest, MockK, or Robolectric only where the project already uses them or the user asks.
- Unit tests: use cases, ViewModels, and mappers, with `runTest` and fakes. Inject dispatchers so tests control time.
- Integration tests: Room migrations with `MigrationTestHelper` (see references/examples.md), network with MockWebServer.
- UI tests: critical flows only, with Compose UI tests (`createComposeRule`/`createAndroidComposeRule`, `onNodeWithText`, `assertIsDisplayed`). Cover loading, empty, error, and offline states.
- Every bug fix gets a regression test that fails before the fix.
- Use `StandardTestDispatcher` and `advanceUntilIdle()` rather than real delays.
- For flows, use Turbine: `flow.test { awaitItem(); ... }`. To keep a `stateIn(WhileSubscribed)` flow active during a test, collect it in `backgroundScope`.
- Keep tests deterministic: no real network, no real clock, no sleeps.
- Benchmark startup and jank changes with Macrobenchmark, not unit timing.
- Prefer fakes to mocks at boundaries, and assert on observable behaviour, not implementation details.
- Before claiming done, run the project's unit tests (`testDebugUnitTest`, or what `verify.sh` detects), plus instrumented tests where available. Report the commands and exit codes.

## ViewModel tests need a Main dispatcher
`viewModelScope` uses `Dispatchers.Main`, which does not exist in local JVM tests. Replace it with a rule:
```kotlin
class MainDispatcherRule(
    val testDispatcher: TestDispatcher = UnconfinedTestDispatcher(),
) : TestWatcher() {
    override fun starting(description: Description) = Dispatchers.setMain(testDispatcher)
    override fun finished(description: Description) = Dispatchers.resetMain()
}

class ProfileViewModelTest {
    @get:Rule val mainDispatcherRule = MainDispatcherRule()

    @Test fun showsContent() = runTest {
        val viewModel = ProfileViewModel(FakeProfileRepository(name = "Ada"))
        viewModel.state.test {
            assertThat(awaitItem()).isEqualTo(ProfileUiState.Loading)
            assertThat(awaitItem()).isEqualTo(ProfileUiState.Content("Ada"))
        }
    }
}
```

## State restoration and process death
- `rememberSaveable` state in Compose: use `StateRestorationTester` to simulate save and restore.
  ```kotlin
  @get:Rule val composeTestRule = createComposeRule()

  @Test fun query_survivesRecreation() {
      val restorationTester = StateRestorationTester(composeTestRule)
      restorationTester.setContent { SearchScreen() }
      composeTestRule.onNodeWithTag("query").performTextInput("kotlin")
      restorationTester.emulateSavedInstanceStateRestore()
      composeTestRule.onNodeWithTag("query").assertTextContains("kotlin")
  }
  ```
- `SavedStateHandle` in a ViewModel: create the ViewModel with `SavedStateHandle(mapOf("query" to "kotlin"))` and assert that the state is restored.
- On a device: background the app, run `adb shell am kill <package>`, and return to it. If none of these checks ran, report process death as "not verified".
