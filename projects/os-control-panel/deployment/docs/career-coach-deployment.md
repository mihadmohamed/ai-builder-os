# Career Coach Assistant deployment readiness

Inspection date: 9 September 2026. This is read-only evidence from the registered private repository at main commit `b8b64a528f3e33ad1ce6de619f2c3ddc19d28d50`. No Career Coach files, secrets, data, or deployment state were changed.

## Current implementation

- Framework/runtime: Next.js 16.3.1, React 19.2.7, TypeScript; production scripts are `next build` and `next start`.
- Persistence/authentication: hosted Supabase Postgres and Supabase SSR authentication with RLS.
- AI dependency: OpenAI API, with `store=false` documented elsewhere in the project; it does not use the local LLM abstraction.
- Environment contract: Supabase public URL/key, server-only Supabase service role and OpenAI key, model, retention, and three fail-closed privacy/real-data flags are documented in `.env.example`.
- Existing operational endpoint: `/api/privacy-readiness`, intentionally fail-closed and capable of returning 503.
- Existing assumptions: Vercel-oriented private deployment runbook and hosted Supabase; no Docker deployment artifacts appear in the repository tree.

## Deployment-contract gaps

| Contract area | Current result | Required adaptation |
|---|---|---|
| DC1 identity | Partial | Add `deployment.yaml` with stable local-production identity and source path |
| DC2 build | FAIL | Add multi-stage production Dockerfile using `npm ci`, `next build`, and `next start`/standalone output |
| DC3 descriptor | FAIL | Declare port, service, shared network, dependencies, and restart policy |
| DC4 environment | PASS for documentation | Provision values outside Git and preserve all privacy gates |
| DC5 health | FAIL | Add a separate general `/health`; do not reuse fail-closed privacy readiness |
| DC6 persistence | Declared externally | State that durable data remains in Supabase and no local app volume is required |
| DC7 database | Exception required | R122 defaults to shared local PostgreSQL, while R1 requires London-region Supabase/RLS. Preserve Supabase unless Product Director approves a governed migration; do not silently move data |
| DC8 route | FAIL | Select a stable Tailscale-private Caddy hostname |
| DC9 restart | FAIL | Add `unless-stopped` in the manifest |
| DC10 version | Partial | Use Git SHA/build id in the manifest and image labels |
| Local LLM | Not compliant | Decide whether to retain the approved OpenAI boundary or adapt through the local provider abstraction; either path needs explicit product/security review |

## Safety constraints for adaptation

Keep invite-only authentication, RLS, 20-day transcript retention, human review, export/deletion, consent, fail-closed real-data flags, and secret boundaries unchanged. Database migration and production deployment are separate governed actions. A working local page is not sufficient acceptance evidence.

## R4 compatibility follow-up

The approved parallel R4 deployment retains Supabase and OpenAI as explicit external exceptions. R122 now supports that boundary without pretending local PostgreSQL or Ollama are active: declare each provider under `dependencies.external`, make Supabase the owner of persistent state, and list only runtime-variable names plus non-secret HTTPS reachability metadata. Operator output identifies unavailable providers by id and never persists URLs, credentials, or response bodies.

Career Coach is a prefix-aware Next.js application. Its private Caddy path must use `routing.path_mode: preserve`; disposable applications retain the backward-compatible `strip` default. The application image must be built for the same declared base path. This change does not authorize editing Career Coach, supplying secrets, registering the manifest, reloading Caddy, or deploying a candidate.
