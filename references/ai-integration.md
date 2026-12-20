# AI and LLM integration in Android apps

Treat model output as untrusted input, exactly like a network response.

## Boundaries
- Keep authentication, authorisation, payments, and business rules outside the model. The model proposes; app code decides.
- Never put API keys or secrets in the app, prompts, or logs. Call your backend; do not embed provider keys in the APK.
- Do not send personal or sensitive user data to remote models without disclosure and consent. Prefer on-device models (ML Kit, Gemini Nano / AICore, MediaPipe) when data must stay local.
- Validate and sanitise every tool call or action the model suggests; require explicit user confirmation for destructive or costly actions.

## Structured output
- Request a schema (JSON schema / function calling) and validate the response against it before use.
- Parse defensively: tolerate missing fields and unknown enum values; fall back to a safe default.
- On validation failure, retry once with the error, then fall back to a non-AI path. Never render raw model output as HTML or execute it.
- Bound output length and token budgets; guard against prompt injection from user-supplied or fetched content.

## Runtime
- Set timeouts and cancellation; run requests off the main thread in the ViewModel/repository.
- Handle offline, rate limits, and provider errors with graceful degradation and a manual retry.
- Cache results where appropriate; show streaming progress and a cancel action for long generations.
- Log prompts/responses only in debug builds and redact user content.

## Quality
- Keep an eval set of representative prompts and expected behaviours; run it before changing models or prompts.
- Measure latency, cost, and failure rate; do not claim quality improvements without a before/after comparison.
- Disclose AI-generated content where the app or store policy requires it.
