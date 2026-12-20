# Data safety and Play compliance

Keep the code's permissions and data collection aligned with the Play Data Safety form.

## Permissions
- Request the fewest permissions, in context, and handle denial. Do not request permissions at first launch unless the feature needs them immediately.
- Prefer scoped APIs: system photo picker (`PickVisualMedia`) over `READ_MEDIA_IMAGES`/`READ_EXTERNAL_STORAGE`; `ACTION_OPEN_DOCUMENT` over broad storage access; `ACCESS_MEDIA_LOCATION` only if EXIF location is needed.
- Location: prefer `ACCESS_COARSE_LOCATION`; `FINE_LOCATION` needs a clear in-app rationale and a Play declaration where required.
- Never declare a permission for a third-party SDK you do not need; remove the SDK or its manifest merge entry instead.
- Remove permissions from `AndroidManifest.xml` when a feature is removed; check merged manifests (`app/build/intermediates/merged_manifests`).

## Data Safety form
- Every data type the app collects, shares, or processes must match the form's answers: account info, location, contacts, photos/videos, files, health, messages, app activity, diagnostics.
- If code adds analytics, crash reporting, ads, or an SDK that collects identifiers, update the form in the same release.
- Disclose whether data is encrypted in transit, whether users can request deletion, and whether data is shared with third parties.
- Do not collect data you do not use; data minimisation is both a privacy and a Play requirement.

## Billing and store policy
- Play Billing: check the current required Play Billing Library version before shipping (Library 8+ required for updates from Aug 2026; verify on the Play Billing release notes).
- Handle pending purchases, acknowledgement within 3 days, and restore purchases correctly; test with licence testers.
- Target API requirement: see references/quality-release.md and verify the current target before release.
- Deep links and intents: validate every entry point; see references/security.md.

## Checklist before release
- Manifest diff reviewed for new permissions and exported components.
- Data Safety form matches the release's actual collection and sharing.
- Privacy policy linked where required.
- SDKs reviewed for their own data collection and page-size compliance (see references/page-size.md).
