# Stability
## Play bad-behaviour thresholds
| Metric | Overall | Per device model |
|---|---|---|
| User-perceived crash rate | 1.09% | 8% |
| User-perceived ANR rate | 0.47% | 8% |

Treat these as ceilings, not targets.
## ANRs
- Input not handled within 5 s causes an ANR. Slow receivers and services can too.
- Watch for main-thread I/O, lock contention, large parsing, slow Binder calls and `SharedPreferences` commits.
- Use DataStore, StrictMode in debug, and `goAsync()` only for short receiver work.
- Diagnose with vitals traces and `ApplicationExitInfo`. Read what blocks the main thread, including the lock holder.
## Crashes
- Common causes: null platform values, lifecycle misuse, process death, list mutation across threads, OOM, `TransactionTooLargeException`, background foreground-service starts.
- Never pass large objects in Bundles; pass IDs.
- Room schema changes need tested migrations; no destructive fallback in production.
- Catch only exceptions you can handle. Record non-fatals without personal data.
## Fix process
Reproduce, find the root cause, add a failing test, fix, verify on affected API levels and devices. Upload mapping files for every release.
