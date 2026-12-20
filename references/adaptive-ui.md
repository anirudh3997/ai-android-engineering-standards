# Adaptive UI, windows, and insets

## Window Size Classes
- Use Material 3 Window Size Classes via `currentWindowAdaptiveInfo().windowSizeClass`, not hardcoded boolean tablet checks or raw `screenWidthDp` comparisons.
- Width breakpoints: Compact <600dp, Medium 600–840dp, Expanded ≥840dp. Use height classes the same way for short/medium/tall layouts.
- Drive layout decisions (single pane, list-detail, navigation rail) from the class, then test at the breakpoint edges.
- Never assume a phone: apps can run in split-screen, freeform, or desktop-windowing modes with arbitrary window sizes.

## Insets and edge-to-edge
- Call `enableEdgeToEdge()` in the Activity and consume `WindowInsets` (`systemBars`, `ime`, `displayCutout`, `navigationBars`) in Compose.
- Use `Modifier.windowInsetsPadding(...)` or `safeDrawingPadding()`; do not hardcode status-bar heights.
- Keep scrollable content clear of the IME; use `imePadding()` and `WindowInsets.ime`.
- Edge-to-edge is enforced for apps targeting Android 15+; opt-out is deprecated. Fix layout, do not opt out.

## Foldables and posture
- Observe `WindowInfoTracker.windowLayoutInfo` for `FoldingFeature`; separate states for flat vs half-opened, and hinge-aware layouts.
- Do not put interactive controls or text across a hinge; use `FoldingFeature.bounds` to split panes.
- Avoid locking orientation on large-screen-capable apps when the task does not require it.

## Predictive back
- Support predictive back (`android:enableOnBackInvokedCallback="true"`) and handle system back with `OnBackPressedDispatcher` / `PredictiveBackHandler` instead of overriding `onBackPressed()`.
- Only intercept back when there is state to dismiss (e.g. a search mode); fall through otherwise so the system can animate to home.

## Resizable windows and configuration changes
- Handle `android:configChanges` by letting Compose recompose with the new size, not by restarting the Activity manually.
- Persist selection and form state across resize, rotation, and process death (`SavedStateHandle`, `rememberSaveable`).
- Use `androidx.window` for multi-window and desktop-windowing capabilities when targeting large screens.

## Verification
- Test on phone, tablet, foldable (or a resizable emulator), in split-screen, and at 200% font scale.
- Check Landscape, RTL, and both Compact and Expanded widths for every new screen.
