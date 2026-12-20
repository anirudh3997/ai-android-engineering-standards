# Review and release

## Review
Check correctness, lifecycle, threading, error paths, security, then style. Keep pull requests small.

## Release
- Play target API rules change on a schedule. Last reviewed 2026-12-20: new apps and updates on phones must target API 36 (extension to 1 Nov 2026 can be requested); existing apps need API 35 to stay available to new users. Verify the current policy before releasing.
- Apps with native code targeting API 35+ must support 16 KB page sizes on 64-bit devices; from 1 Feb 2027 Play blocks updates that do not. See references/page-size.md and `scripts/check_elf_alignment.sh`.
- Play Billing: check the current required Play Billing Library version before shipping billing changes (Library 8+ is required for updates from Aug 2026 — verify on the Play Billing release notes).
- Test the minified release build.
- Changes that affect permissions or data collection must match the Play Data Safety form; see references/data-safety.md.
- Use feature flags and staged rollout; define halt thresholds and watch vitals (thresholds in references/stability.md).
- Keep old API versions working: users do not update at once.
- Keep `last_reviewed` and this file in sync when Play rules change.
