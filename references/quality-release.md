# Review and release

## Review
Check correctness, lifecycle, threading, error paths, and security, then style. Keep pull requests small.

## Policy facts (as of 2026-12-21; verify before release)
These are the dated facts the skill relies on. Other files link here instead of repeating them. Quote the as-of date when you answer from this table, and check the source when you have web access.

| Topic | Requirement | Source |
|---|---|---|
| Target API: new apps and updates (phones) | Must target API 36 (Android 16) since 31 Aug 2026. The extension window (to 1 Nov 2026) has closed. | https://support.google.com/googleplay/android-developer/answer/11926878 |
| Target API: existing apps | Must target API 35+ to stay available to new users on newer Android versions. | same page |
| Target API: Wear OS, Android TV, Automotive, XR | These form factors have different requirements; check the source page. | same page |
| 16 KB page sizes | Apps with native code targeting API 35+ must support 16 KB pages on 64-bit devices. From 1 Feb 2027 Play blocks updates that do not. | https://developer.android.com/guide/practices/page-sizes |
| Play Billing Library | PBL 8+ is required for new apps and updates (the PBL 7 deadline was 31 Aug 2026). PBL 8 must in turn be replaced by 31 Aug 2027. | https://developer.android.com/google/play/billing/deprecation-faq |
| Vitals thresholds | Crash and ANR bad-behaviour thresholds are in references/stability.md. | https://developer.android.com/topic/performance/vitals |
| Android 16 behaviour changes | See the targetSdk checklist below. | https://developer.android.com/about/versions/16/behavior-changes-16 |
| Android 15 behaviour changes | See the targetSdk checklist below. | https://developer.android.com/about/versions/15/behavior-changes-15 |
| Android 17 (API 37) behaviour changes | Preview checklist below. The Play deadline for targeting API 37 is not announced (unverified as of 2026-12-21). | https://developer.android.com/about/versions/17/behavior-changes-17 |

## targetSdk bump checklist
Raising targetSdk to 35 (Android 15), if not done yet:
- Edge-to-edge is enforced. Handle insets on every screen (references/adaptive-ui.md).
- `dataSync` and `mediaProcessing` foreground services may run for at most 6 hours in 24 hours.
  - Implement `Service.onTimeout(...)` and call `stopSelf()` promptly; a service that keeps running after the timeout crashes the app.
  - Once the limit is used up, new starts throw `ForegroundServiceStartNotAllowedException`. Prefer WorkManager for long work.
- `BOOT_COMPLETED` receivers can no longer start `dataSync`, `camera`, `mediaPlayback`, `phoneCall`, `mediaProjection`, or `microphone` foreground services.

Raising targetSdk to 36 (Android 16):
- Predictive back is on by default: `onBackPressed()` is not called and `KEYCODE_BACK` is not dispatched. Migrate to `OnBackPressedCallback` (Views) or `BackHandler` (Compose) before bumping (references/navigation.md).
- The edge-to-edge opt-out (`windowOptOutEdgeToEdgeEnforcement`) is disabled.
- On large screens (smallest width 600dp or more), orientation, aspect-ratio, and resizability restrictions are ignored. Test layouts in both orientations and in resizable windows (references/adaptive-ui.md).
- `elegantTextHeight` is ignored. Check for clipped text in scripts such as Arabic, Thai, and Indic languages.
- Read the full behaviour-change pages linked above for anything else that touches APIs the app uses.
- Test on an Android 16 emulator or device with the new target, and report device checks you did not run as "not verified".

Preparing for targetSdk 37 (Android 17). This is a preview list; read the behaviour-changes page before relying on it:
- Large-screen resizability and orientation support become mandatory. `PROPERTY_COMPAT_ALLOW_RESTRICTED_RESIZABILITY` no longer opts out, so finish the adaptive-layout work from the API 36 list first.
- Local-network access needs the `ACCESS_LOCAL_NETWORK` runtime permission. Request it in context, and handle denial for LAN discovery, casting, and IoT features.
- Reflection that modifies `static final` fields is blocked. Check libraries and test code that patch constants through reflection.
- Recheck SMS one-time-password flows against the page's timing changes, and prefer the SMS Retriever or SMS User Consent APIs.

## Release
- Test the minified release build.
- Apps with native code: run `bash <skill-dir>/scripts/check_elf_alignment.sh` on the release APK or AAB (references/page-size.md).
- Changes that affect permissions or data collection must match the Play Data Safety form; see references/data-safety.md.
- Use feature flags and staged rollout. Define halt thresholds and watch vitals (thresholds in references/stability.md).
- Keep old API versions working, because users do not all update at once.
