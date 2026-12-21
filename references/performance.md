# Performance
Measure on a release or profileable build and a low-end physical device. Measure, change one thing, measure again. Debug builds of Compose are not representative.
## Cold start
- Android vitals counts a cold start of 5 s or more as slow. Set a much tighter budget of your own.
- Keep `Application.onCreate` minimal. Lazy-load or defer SDKs, and audit content providers that auto-initialise.
- No blocking I/O or `runBlocking` at startup.
- Use the SplashScreen API without artificial delays.
- Render cached or skeleton content first, and call `reportFullyDrawn()` when the screen is usable.
- Generate Baseline and Startup Profiles, and verify them with Macrobenchmark.
- Measurement recipe:
  1. Run a Macrobenchmark with `StartupTimingMetric` and `StartupMode.COLD` on a release-like build (minified, not debuggable) and note the median and P90 of `timeToInitialDisplayMs`.
  2. Capture a Perfetto startup trace (Android Studio profiler or `adb shell perfetto` with the `am` and `wm` categories), and read `bindApplication`, `activityStart`, and the first `Choreographer#doFrame` slices.
  3. Check that `reportFullyDrawn()` fires when content is usable; `timeToFullDisplayMs` should appear in the benchmark results.
  4. Change one thing and rerun with the same device and iteration count.
## Rendering
- The frame budget is about 16 ms at 60 Hz and 8 ms at 120 Hz.
- Defer state reads with lambda modifiers (`Modifier.graphicsLayer {}`, `Modifier.offset {}`) so they skip the composition phase.
- Avoid passing a new collection instance on every recomposition (see references/kotlin-compose.md).
- Profile with Perfetto, JankStats, ProfilingManager (Android 15+), Macrobenchmark `FrameTimingMetric`, and Layout Inspector recomposition counts.
## Memory
- Do not hold Activity or View references in singletons or long-running coroutines.
- Unregister listeners. Use LeakCanary in debug builds.
- Downsample bitmaps, and watch memory use and low-memory kills in Android vitals.
## Size
- R8 full mode is on by default (AGP 8.0+); keep it on, with minification and resource shrinking, and narrow keep rules (see references/gradle.md). Ship an App Bundle.
## Battery
- Prefer WorkManager to wake locks, alarms, and polling.
- Vitals flags wake locks that total 2 hours or more in 24 hours, in over 5% of sessions.
