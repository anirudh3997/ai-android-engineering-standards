# Performance
Measure on a release build and a low-end physical device. Measure, change one thing, measure again.
## Cold start
- Android vitals counts a cold start of 5 s or more as slow. Set a much tighter budget of your own.
- Keep `Application.onCreate` minimal. Lazy-load or defer SDKs; audit content providers that auto-initialise.
- No blocking I/O or `runBlocking` at startup.
- Use the SplashScreen API without artificial delays.
- Render cached or skeleton content first; call `reportFullyDrawn()` when usable.
- Generate Baseline and Startup Profiles; verify with Macrobenchmark.
## Rendering
- Frame budget is about 16 ms at 60 Hz and 8 ms at 120 Hz.
- Defer state reads using lambda modifiers (`modifier.graphicsLayer {}`) to prevent unnecessary Composition re-runs.
- Profile with Perfetto, JankStats, ProfilingManager (Android 15+) and Layout Inspector recomposition counts.
## Memory
- Do not hold Activity or View references in singletons or long coroutines.
- Unregister listeners. Use LeakCanary in debug.
- Downsample bitmaps and watch memory and low-memory kills in Android vitals.
## Size
- Enable R8 full mode and resource shrinking; keep rules narrow. Ship an App Bundle.
## Battery
- Prefer WorkManager to wake locks, alarms and polling.
- Vitals flags wake locks totalling 2 hours in 24 hours, in over 5% of sessions.
