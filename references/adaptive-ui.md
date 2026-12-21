# Adaptive UI, windows, and insets

## Window size classes
- Use the window size class and its breakpoint helpers. Do not use hardcoded tablet booleans or raw `screenWidthDp` comparisons.
  ```kotlin
  // material3-adaptive 1.3.0+: V2 reports Large and Extra-large widths by default
  val windowSizeClass = currentWindowAdaptiveInfoV2().windowSizeClass
  val twoPane = windowSizeClass.isWidthAtLeastBreakpoint(WindowSizeClass.WIDTH_DP_EXPANDED_LOWER_BOUND)
  ```
- Versions:
  - `androidx.compose.material3.adaptive:adaptive` 1.3.0 deprecates `currentWindowAdaptiveInfo(supportLargeAndXLargeWidth = …)` in favour of `currentWindowAdaptiveInfoV2()`. On adaptive older than 1.3.0, use `currentWindowAdaptiveInfo()`, which reports only Compact, Medium, and Expanded widths.
  - `windowWidthSizeClass` and `WindowWidthSizeClass` were deprecated in androidx.window 1.4.0; use `isWidthAtLeastBreakpoint(...)` and `isHeightAtLeastBreakpoint(...)`.
  - The `WIDTH_DP_LARGE_LOWER_BOUND` and `WIDTH_DP_EXTRA_LARGE_LOWER_BOUND` constants need `androidx.window:window-core` 1.5.0+.
- Width classes:
  - Compact: under 600dp.
  - Medium: 600–839dp (`WIDTH_DP_MEDIUM_LOWER_BOUND`).
  - Expanded: 840–1199dp (`WIDTH_DP_EXPANDED_LOWER_BOUND`).
  - Large: 1200–1599dp (`WIDTH_DP_LARGE_LOWER_BOUND`).
  - Extra-large: 1600dp and over (`WIDTH_DP_EXTRA_LARGE_LOWER_BOUND`).

  Large and Extra-large are reported by `currentWindowAdaptiveInfoV2()` (or, before adaptive 1.3.0, only with `supportLargeAndXLargeWidth = true`).
- Height classes: Compact under 480dp, Medium 480–899dp, Expanded 900dp and over.
- Drive layout decisions from the class (single pane, list-detail, navigation rail). Prefer the Material 3 adaptive scaffolds (`NavigationSuiteScaffold`, `ListDetailPaneScaffold`). Test at the breakpoint edges.
- Never assume a phone. Apps can run in split-screen, freeform, or desktop-windowing modes at any window size.

## Insets and edge-to-edge
- Call `enableEdgeToEdge()` in the Activity and consume `WindowInsets` (`systemBars`, `ime`, `displayCutout`, `navigationBars`) in Compose.
- Use `Modifier.windowInsetsPadding(...)` or `safeDrawingPadding()`; do not hardcode status-bar heights.
- Keep scrollable content clear of the IME with `imePadding()` and `WindowInsets.ime`.
- Apps targeting API 35 are edge-to-edge by default on Android 15+. Apps targeting API 36 can no longer opt out: `windowOptOutEdgeToEdgeEnforcement` is disabled. Fix the layout instead.

## Orientation and resizability
- Apps targeting API 36, on displays with a smallest width of 600dp or more: Android 16 ignores `screenOrientation`, `resizeableActivity="false"`, `minAspectRatio`/`maxAspectRatio`, and `setRequestedOrientation()`. Games are exempt.
  - Layouts must work in every orientation and aspect ratio.
  - `PROPERTY_COMPAT_ALLOW_RESTRICTED_RESIZABILITY` is a temporary opt-out. It is removed for apps targeting API 37 (Android 17), where large-screen resizability and orientation support become mandatory (see the targetSdk 37 notes in references/quality-release.md).
- On phones, lock orientation only when the task truly requires it.

## Foldables and posture
- Observe `WindowInfoTracker.windowLayoutInfo` for `FoldingFeature`. Handle flat and half-opened states separately, with hinge-aware layouts.
- Do not put interactive controls or text across a hinge; use `FoldingFeature.bounds` to split panes.

## Back handling
- Predictive back and the targetSdk 36 `onBackPressed()` change: see references/navigation.md.

## Configuration changes and resizing
- Let the Activity be recreated on configuration changes, and keep state in the ViewModel, `SavedStateHandle`, and `rememberSaveable`.
- Declare `android:configChanges` only for changes you handle yourself (Compose recomposes with the new configuration). Never use it to hide state-loss bugs.
- Persist selection and form state across resize, rotation, and process death (see references/architecture.md).
- Use `androidx.window` for multi-window and desktop-windowing capabilities when targeting large screens.

## Verification
- Test on a phone, a tablet, and a foldable (or a resizable emulator), in split-screen, and at 200% font scale.
- Check landscape, RTL, and both Compact and Expanded widths for every new screen. Report any of these you did not run as "not verified".
