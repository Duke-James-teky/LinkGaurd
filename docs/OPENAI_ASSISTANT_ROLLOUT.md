# LinkGuard Assistant rollout

## Default chat provider

LinkGuard's default conversational provider is Google Gemini 3.5 Flash-Lite
(`gemini-3.5-flash-lite`). The backend already implements the Gemini
`generateContent` API. One shared API key is held by the backend; end users
do not need their own provider accounts or keys.

The assistant endpoint is authenticated. Any signed-in LinkGuard user can use
it; access is not restricted to administrators. Per-user daily limits are
enforced by the backend. Anonymous chat is not enabled.

## Deliberate provider approval gate

The default remains fail-closed:

```dotenv
AI_ASSISTANT_ENABLED=true
AI_PROVIDER=gemini
AI_PROVIDER_ALLOWED=false
GEMINI_API_KEY=
GEMINI_MODEL=gemini-3.5-flash-lite
GEMINI_BASE_URL=https://generativelanguage.googleapis.com/v1beta
```

Changing the model or provider does not approve the provider. A responsible
adult/API organization owner must own and manage the provider account, review
the current provider terms, confirm that this youth-accessible use case is
permitted, and complete the required privacy, child-consent, age-assurance,
disclosure, moderation, reporting/escalation and data-retention review before
opening `AI_PROVIDER_ALLOWED`.

Google's Gemini API free-tier access is project/account dependent and subject
to quotas. It is not a guarantee of unlimited or permanent free service.
Check the exact model availability and current limits in the API project before
launch. Do not enable paid billing or increase quotas without the owner's
approval.

## Key handling

- Store `GEMINI_API_KEY` only as a secret environment variable on the backend
  service (for example, the private environment settings of the Render API).
- Never put the key in the frontend, a `VITE_*` variable, Git, a public issue,
  screenshot, or chat message.
- Do not send the provider key to individual users.
- Set `AI_PROVIDER=gemini` and the approved key on the backend service only.
  Keep `AI_PROVIDER_ALLOWED=false` until the review above is complete.

## Safety and feature limits

- Gemini chat requests use explicit safety thresholds for harassment, hate
  speech, sexually explicit content and dangerous content. Google's core
  protections remain active.
- The assistant system prompt also requires age-appropriate responses and
  prohibits requests for children's contact details, exact location, passwords,
  verification codes or private school records.
- LinkGuard's deterministic scanner remains authoritative for risk scores and
  verdicts. The assistant may explain scan results, but it does not create a
  verdict.
- Image understanding remains unavailable. Image generation is a separate,
  metered OpenAI feature and stays disabled by default.
- Voice transcription and live voice stay disabled. Do not turn them on until
  audio handling, transcript monitoring/intervention, consent and youth-safety
  review are implemented and approved.

## Verification

Automated tests mock provider responses. They do not contact Gemini, prove
project-level access, or incur API usage. Before launch, the responsible
organization owner must perform a small test using a synthetic, non-personal
prompt, confirm the project's quota and billing state, check failure handling,
and review the privacy/disclosure experience.

A request-level storage option is not a substitute for reviewing the provider's
actual data-retention terms and any applicable legal requirements.
