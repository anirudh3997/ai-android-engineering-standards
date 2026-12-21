# Accessibility
- Touch targets at least 48 dp. Material 3 `IconButton` and `Modifier.minimumInteractiveComponentSize()` enforce this.
- Meaningful content descriptions from `stringResource(...)`; `null` for decoration.
- Support large font scales (use `sp`, not `dp`, for text), TalkBack order and sufficient contrast.
- Never rely on colour alone.
- Use semantic roles and headings for screen readers; test with TalkBack.
- Keep state and errors announced; do not trap focus in remapped keyboard or D-pad navigation.
- Prefer `clickable`/`semantics` over raw gesture handlers so the action is exposed to accessibility services.

# Localization
- Keep user-facing strings in `strings.xml`; use plurals and placeholders correctly.
- Avoid concatenating translated fragments. Use format strings and `stringResource`.
- Support RTL layouts with start/end attributes; test with a pseudolocale and RTL.
- Format dates, numbers, and currency with locale-aware APIs.
- Do not hardcode currency symbols, date patterns, or unit suffixes in Kotlin or Compose.
