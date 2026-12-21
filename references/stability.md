# Stability
## Play bad-behaviour thresholds
| Metric | Overall | Per device model |
|---|---|---|
| User-perceived crash rate | 1.09% | 8% |
| User-perceived ANR rate | 0.47% | 8% |

Treat these as ceilings, not targets. Source: https://developer.android.com/topic/performance/vitals
## ANRs
- An ANR occurs when input is not handled within 5 s. Slow receivers and services can also cause one.
- Watch for main-thread I/O, lock contention, large parsing, slow Binder calls, and `SharedPreferences` commits.
- Use DataStore and StrictMode in debug, and `goAsync()` only for short receiver work.
- Diagnose with vitals traces and `ApplicationExitInfo`. Read what blocks the main thread, including the lock holder.
## Crashes
- Common causes: null platform values, lifecycle misuse, process death, list mutation across threads, OOM, `TransactionTooLargeException`, and starting foreground services from the background. Foreground-service timeouts also cause crashes on targetSdk 35+ (see references/quality-release.md).
- Never pass large objects in Bundles; pass IDs.
- Room schema changes need tested migrations; no destructive fallback in production.
- Catch only exceptions you can handle. Record non-fatals without personal data.
## Room migrations
- Use `@Database(autoMigrations = [AutoMigration(from, to)])` for additive changes. Use an explicit `Migration(from, to)` for type changes, splits, and backfills. Test either with `MigrationTestHelper` against exported schemas (see references/examples.md).
- Keep schema JSON files in version control. Never use `fallbackToDestructiveMigration()` on production data.
- A new non-null column needs a default:
  - For AutoMigration, put `@ColumnInfo(defaultValue = …)` on the entity.
  - For a manual migration, use `ALTER TABLE … ADD COLUMN … NOT NULL DEFAULT …`, with a default that matches the entity. Room validates the schema and fails on a mismatch.
- Renames and deletions go in `AutoMigration(spec = …)` with `@RenameColumn`/`@DeleteColumn` on an `AutoMigrationSpec`, or in a manual migration.
- SQLite version traps in manual migrations. The SQLite bundled with Android depends on the API level, and OEMs can differ:
  - `ALTER TABLE … RENAME COLUMN` needs SQLite 3.25 (API 30+).
  - `ALTER TABLE … DROP COLUMN` needs SQLite 3.35 (API 34+).

  If `minSdk` is below these levels, prefer an AutoMigration: Room generates the table recreation for you. If you write it by hand, recreate the table (`CREATE TABLE new`, `INSERT INTO new SELECT …`, `DROP TABLE old`, `ALTER TABLE new RENAME TO old`) and also:
  - recreate every index declared on the entity (`CREATE INDEX` / `CREATE UNIQUE INDEX` with Room's `index_<table>_<column>` names), plus any triggers and views that used the table;
  - handle foreign keys. When foreign keys are enforced, `DROP TABLE` on a parent table deletes child rows through `ON DELETE CASCADE`. Disable enforcement for the migration, or migrate children first, then run `PRAGMA foreign_key_check`;
  - validate with `runMigrationsAndValidate(name, version, true)` and assert row counts before and after. Room's schema validation fails on missing indices ("Migration didn't properly handle …").
- Do complex changes in three steps: add and backfill the new column, switch reads to it, then drop the old column in a later version.
## Fix process
Reproduce, find the root cause, add a failing test, fix, and verify on the affected API levels and devices. Upload mapping files for every release.
