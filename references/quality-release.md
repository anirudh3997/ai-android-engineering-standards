# Testing
- Unit: use cases, ViewModels, mappers, with `runTest` and fakes.
- Integration: Room migrations with `MigrationTestHelper`, network with MockWebServer.
- UI: critical flows only. Every bug fix gets a regression test.
- Test libraries: follow the project. If it uses JUnit + Truth/AssertJ + Turbine, stay with that. Use Kotest only in projects already using Kotest.
# Review
Check correctness, lifecycle, threading, error paths, security, then style. Keep pull requests small.
# Gradle
- Kotlin DSL, version catalog, KSP where supported, configuration and build caches.
- See references/gradle-kmp.md for version catalogs, convention plugins, and R8 keep-rule debugging.
# Release
- Play target API rules change on a schedule. Last reviewed 2026-12-20: new apps and updates on phones must target API 36 (extension to 1 Nov 2026 can be requested); existing apps need API 35 to stay available to new users. Verify the current policy before releasing.
- Apps with native code targeting API 35+ must support 16 KB page sizes on 64-bit devices; from 1 Feb 2027 Play blocks updates that do not.
- Test the minified release build.
- Use feature flags and staged rollout; define halt thresholds and watch vitals.
- Keep old API versions working: users do not update at once.
