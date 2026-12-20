# Security and privacy
- HTTPS only; configure Network Security Config. Pin certificates only with backup pins and a rotation plan.
- Encrypt sensitive data with keys in Android Keystore. Exclude it from backups.
- `android:exported="false"` unless required; validate every intent and deep link.
- Use immutable `PendingIntent` unless mutation is needed.
- Disable risky WebView settings and JavaScript bridges for untrusted content.
- Request the fewest permissions, in context, and handle denial.
- Server enforces authorisation and payments; the client is untrusted.
# Accessibility
- Touch targets at least 48 dp.
- Meaningful content descriptions; null for decoration.
- Support large font scales, TalkBack order and sufficient contrast.
- Never rely on colour alone.
