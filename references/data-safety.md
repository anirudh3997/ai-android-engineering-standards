# Data safety and Play compliance

Keep the code's permissions and data collection aligned with the Play Data Safety form. Permissions and Data Safety are separate: the form declares data types the app collects or shares, whether or not a permission is involved.

## Permissions
- Request the fewest permissions, in context, and handle denial. Do not request permissions at first launch unless the feature needs them immediately.
- Photos and videos:
  - Use the system photo picker (`PickVisualMedia`). It needs no media permission.
  - Play's Photo and Video Permissions policy allows `READ_MEDIA_IMAGES`/`READ_MEDIA_VIDEO` only for apps whose core function needs broad media access, and those apps must file a declaration in Play Console.
  - If you do request them, handle Android 14+ partial access (`READ_MEDIA_VISUAL_USER_SELECTED`).
- Files: prefer `ACTION_OPEN_DOCUMENT` over broad storage access. Request `ACCESS_MEDIA_LOCATION` only if the feature needs EXIF location.
- Location: prefer `ACCESS_COARSE_LOCATION`. `ACCESS_FINE_LOCATION` needs a clear in-app rationale, and background location needs a Play declaration.
- Never declare a permission for a third-party SDK you do not need; remove the SDK or its manifest merge entry instead.
- Remove permissions from `AndroidManifest.xml` when a feature is removed, and check the merged manifest (Android Studio's Merged Manifest tab, or the `process<Variant>MainManifest` output).

## Data Safety form
- Every data type the app collects, shares, or processes must match the form's answers: account info, location, contacts, photos/videos, files, health, messages, app activity, diagnostics. "Collected" means transmitted off the device, so uploading a profile photo means declaring Photos as collected, even when the photo picker needs no permission.
- Strip EXIF metadata (location, device) from images before upload, or declare the location data you send.
- If code adds analytics, crash reporting, ads, or an SDK that collects identifiers, update the form in the same release.
- Disclose whether data is encrypted in transit, whether users can request deletion, and whether data is shared with third parties.
- Do not collect data you do not use; data minimisation is both a privacy and a Play requirement.

## Account deletion
- If users can create an account in the app, Play requires that they can also delete the account and its data. Deletion must be available both in the app and from a web URL that you enter in Play Console. Disclosure alone is not enough.

## Billing and store policy
- Play Billing: check the required Play Billing Library version in the policy table in references/quality-release.md before shipping billing changes.
- Handle pending purchases, acknowledge within 3 days, and restore purchases correctly. Verify purchase tokens on your server, and test with licence testers.
- Target API requirement: see references/quality-release.md.
- Deep links and intents: validate every entry point (see references/security.md).

## Checklist before release
- Manifest diff reviewed for new permissions and exported components.
- Data Safety form matches the release's actual collection and sharing.
- Privacy policy linked where required.
- SDKs reviewed for their own data collection and page-size compliance (see references/page-size.md).
