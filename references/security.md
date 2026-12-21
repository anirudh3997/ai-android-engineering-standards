# Security and privacy

## Secrets
- Anything compiled into the app is public. Attackers can extract `BuildConfig` fields, resources, `resValue`, manifest placeholders, assets, NDK strings, and obfuscated values from the APK. Build-time injection (the Secrets Gradle Plugin, `local.properties`, CI variables) only keeps values out of git; it does not hide them.
- Real secrets stay on your server: LLM provider keys, admin and signing credentials, third-party API secrets. The app authenticates the user and receives short-lived, per-user tokens.
- For keys that must ship in the client (Maps, Firebase), restrict each key in the provider console to your package name and signing-certificate fingerprint, and back it with App Check or the Play Integrity API.
- Never log secrets, tokens, or personal data in any build type. Redact `Authorization` and `Cookie` headers with `HttpLoggingInterceptor.redactHeader(...)` and disable body logging in release.

## Network and TLS
- HTTPS only. Set `cleartextTrafficPermitted="false"` in the Network Security Config.
- Do not work around certificate errors; fix the certificate chain. Specifically:
  - Never add a custom `TrustManager` or `HostnameVerifier` that relaxes checks.
  - Never call `proceed()` in `WebViewClient.onReceivedSslError`.
  - Never trust user-installed CAs (`<certificates src="user"/>`) outside `<debug-overrides>`.
- Pin only with a rotation plan. Use a Network Security Config `<pin-set expiration="…">` with SPKI hashes for at least two keys (current plus backup, or the issuing CA). An expired pin set then falls back to normal validation instead of locking users out.

## Intents, deep links, and components
- Set `android:exported="false"` unless another app must start the component. API 31+ requires an explicit value for components with intent filters. Protect exported components with permissions where you can.
- Android 16 Safer Intents: apps targeting API 36 can opt in to stricter intent matching (explicit intents must match the target's intent filters, and intents without an action are rejected) with `android:intentMatchingFlags="enforceIntentFilter"`. Enable it for exported components.
- Intent redirection: never start an `Intent`, `PendingIntent`, or URI taken from extras, a deep link, or a notification payload. If you must forward, build a new explicit `Intent` to an allowlisted component and strip `FLAG_GRANT_*` flags.
- `PendingIntent`: use `FLAG_IMMUTABLE` with an explicit component (`setClass`/`setPackage`). Use `FLAG_MUTABLE` only when the system must fill in data (inline reply, bubbles), and keep the base intent explicit.
- Validate every deep-link argument before use. Use verified App Links (`android:autoVerify="true"` plus `assetlinks.json`) for account and auth flows, because other apps can claim custom schemes.
- OAuth goes through Custom Tabs with PKCE, never a WebView.

## WebView
- Load bundled content with `WebViewAssetLoader` over `https://appassets.androidplatform.net`, not `file://`.
- Set `allowFileAccess`, `allowContentAccess`, `allowFileAccessFromFileURLs`, and `allowUniversalAccessFromFileURLs` to `false`. Enable JavaScript only when the page needs it.
- Prefer `WebViewCompat.addWebMessageListener` with explicit `allowedOriginRules` over `addJavascriptInterface`. The latter is exposed to every frame and every page the WebView navigates to.
- In `shouldOverrideUrlLoading`, parse the `Uri` and compare scheme and host exactly; never use `contains`/`startsWith` on the URL string. Never `Intent.parseUri(...)` and start an untrusted `intent:` URL.
- Keep Safe Browsing enabled.

## Files, URIs, and providers
- Treat incoming `content://` URIs and their metadata as attacker input ("Dirty Stream").
  - Never use `OpenableColumns.DISPLAY_NAME` as a file path; generate your own file name.
  - Before any write or unzip, check `File(base, name).canonicalPath.startsWith(base.canonicalPath + File.separator)`.
- `FileProvider` paths are narrow subdirectories, never `<root-path>` or `path="."`.
- Providers are `exported="false"` with scoped `grantUriPermissions`. Use parameterized `selection` arguments in queries.

## Storage, Keystore, and backup
- Encrypt sensitive data with an AES-GCM key held in Android Keystore, or with Tink using a Keystore-wrapped keyset. Use a random IV for every encryption.
- Do not add `EncryptedSharedPreferences` or `MasterKey`. Jetpack Security (`androidx.security:security-crypto`) is deprecated, so plan a migration for any data already stored with it.
- Biometric-gated secrets:
  - Use `setUserAuthenticationRequired(true)` and `BiometricPrompt` with a `CryptoObject`, and decrypt inside the success callback. A prompt without a `CryptoObject` is only a UI gate.
  - A `CryptoObject` requires `BIOMETRIC_STRONG` (Class 3) authenticators; `BIOMETRIC_WEAK` cannot unlock Keystore keys.
  - Use StrongBox when available and fall back on `StrongBoxUnavailableException`.
- Handle `KeyPermanentlyInvalidatedException`, and decryption failures after a restore, by deleting the key and data and re-authenticating the user. Do not crash.
- Backups:
  - On API 31+, use `android:dataExtractionRules` with excludes in both `<cloud-backup>` and `<device-transfer>`. On API 30 and lower, use `android:fullBackupContent`.
  - Exclude token stores, encrypted preferences or databases, and anything tied to a Keystore key. Keystore keys do not move to a new device, so restored ciphertext cannot be decrypted.
  - On API 31+, `allowBackup="false"` alone does not stop device-to-device transfer.

## Screens and input
- Set `FLAG_SECURE` on screens that show OTPs, secrets, or payment details.
- Mark copied secrets as sensitive with `ClipDescription.EXTRA_IS_SENSITIVE` (API 33+).
- Protect high-risk confirm actions from overlays with `filterTouchesWhenObscured`, or with `Window.setHideOverlayWindows(true)` on API 31+.

## Auth and platform
- Use Credential Manager for passwords, passkeys, and Sign in with Google. Keep access tokens in memory, and encrypt refresh tokens with a Keystore key.
- The server enforces authorization and payments; the client is untrusted.
- Request the fewest permissions, in context, and handle denial. Prefer system pickers (see references/data-safety.md).
- Keep dependencies patched. Review third-party SDKs for permissions, transitive dependencies, and data collection (Google Play SDK Index).
- Supply chain: keep Gradle dependency verification (`gradle/verification-metadata.xml`) on when the project has it. Update it with `./gradlew --write-verification-metadata sha256` only for dependencies you intended to change, and never disable it to make a build pass. Use dependency locking for reproducible builds where the project uses it.
