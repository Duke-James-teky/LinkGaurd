# OpenAI Assistant rollout

## What this branch changes

- Selects OpenAI as LinkGuard's preferred assistant provider while keeping the global provider gate closed by default.
- Uses the OpenAI Responses API with `gpt-6.3-astra` for assistant text.
- Requests input and output moderation on Responses calls.
- Sets `store=false` on Responses requests. This is a request-level storage setting; it does **not** mean the organization has Zero Data Retention (ZDR), and it does not override default abuse-monitoring retention.
- Adds a gated GPT Image generation endpoint using `gpt-image-2.6-flare`.
- Saves generated output in LinkGuard's private, expiring image store and charges it against the existing per-user daily image quota.
- Keeps image understanding and GPT-Live voice disabled. Image understanding needs a separate child-safety image-handling decision; GPT-Live needs realtime transcript monitoring and intervention before it is exposed to minors.

## Current fail-closed defaults

The following are deliberate defaults in `backend/app/core/config.py` and `backend/.env.example`:

```dotenv
AI_ASSISTANT_ENABLED=true
AI_PROVIDER=openai
AI_PROVIDER_ALLOWED=false

OPENAI_API_KEY=
OPENAI_BASE_URL=https://api.openai.com/v1
OPENAI_ASSISTANT_MODEL=gpt-6.3-astra
OPENAI_MODERATION_MODEL=omni-moderation-latest
OPENAI_IMAGE_MODEL=gpt-image-2.6-flare

AI_IMAGE_GENERATION_ENABLED=false
AI_LIVE_VOICE_ENABLED=false
```

The model choice does not activate the integration. The global gate and feature-specific gates remain closed until the API organization owner has completed a documented review.

## Provider account and secrets

- A responsible adult/API organization owner must own the provider account, accept the applicable API agreement, configure billing and usage alerts, and review whether the use case is permitted.
- Put `OPENAI_API_KEY` only in the backend host's secret environment (Render service environment). Never put it in a Vite variable, frontend code, Git, a browser bundle, issue, screenshot, or chat message.
- After saving a secret, redeploy the backend. Never paste the key into the repository or this conversation.
- Image generation is metered. The existing database quota currently permits five image actions per free user per UTC day. It is intentionally not unlimited.

## Child-safety and privacy gate

LinkGuard is intended for a youth-accessible audience. Before opening the provider gate, the responsible organization owner should review the current OpenAI API Services Agreement, the under-18 API guidance, local privacy/child-consent laws, appropriate disclosures, age assurance, moderation, reporting and escalation, and account-level data controls.

For personal data of children under 13 (or the applicable age of digital consent), OpenAI's API guidance requires Zero Data Retention to be implemented before processing that data. A request-level `store=false` setting is not a substitute for an approved ZDR arrangement. This code does not yet implement an age/guardian-consent workflow or a complete under-13 access restriction, so it must not be represented as ready for a public 10+ launch.

## GPT-Live voice is a later phase

The official GPT-Live browser flow uses WebRTC and a trusted backend to create sessions. A youth-facing rollout also needs a backend monitoring path for input and output transcript events, policy checks, prompt/output interventions, clear microphone disclosures, consent, and tested handling of unsafe or interrupted speech. LinkGuard's current recorded-voice endpoint deliberately sends no audio to a provider and returns an unavailable response. Do not set `AI_LIVE_VOICE_ENABLED=true` until those controls are implemented, tested and reviewed.

## Verification

Automated tests in this branch mock provider responses; they do not use a live API key, spend money, or prove that the Render account has access to the selected model. A real provider smoke test, approved organization settings, usage limits, and browser testing are still required before deployment.
