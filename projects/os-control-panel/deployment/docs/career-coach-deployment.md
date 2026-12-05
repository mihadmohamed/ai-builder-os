# Career Coach Assistant deployment readiness and acceptance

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

## Final governed acceptance

Final acceptance date: 15 September 2026. The readiness table above remains the original pre-adaptation snapshot; the following results record the subsequently approved Career Coach R4 implementation and private-host validation. The evidence is intentionally limited to durable identifiers and non-sensitive outcomes. It excludes credentials, private hostnames, device identities, provider identifiers, persistent records, and unbounded logs.

| R122 acceptance area | Result | Evidence |
| --- | --- | --- |
| Task 423: contract adaptation | PASS | Career Coach R4 added a production-only multi-stage Next.js image, canonical `deployment.yaml`, bounded `/health`, documented environment names, explicit external Supabase/OpenAI dependencies, external persistence ownership, prefix-preserving routing, immutable version metadata, and `restart: always`. Repository and R122 platform evaluations passed without changing product or privacy behavior. |
| Initial and update deployment | PASS | Governed R4 Task 27 run `fd8e10ec-4695-4724-b9d5-a18b95090582` deployed through the canonical R122 workflow and promoted the harmless update to `r4-private-v2`; current and last-known-good are v2 and previous is v1. |
| Build and candidate-health failures | PASS | The same run proved that a controlled build failure and an unhealthy candidate left the live v2 release unchanged. |
| Post-promotion rollback | PASS | The same run induced a route-validation failure after promotion, restored v2, revalidated it, and recorded `ROLLBACK_SUCCEEDED` with no persistent-data rollback. |
| Stable private routing | PASS | R122 repair run `0110fe77-df4f-4fbb-974c-ede724285de8` proved both the exact application path and descendant paths while leaving deployment state and rollback history unchanged. |
| Container and host recovery | PASS | R4 remediation run `d164e203-550a-4a2d-90cb-6d7865088f48` established reboot-safe restart policy. The later operator verification returned `R4_TASK28_POST_REBOOT_OK` after a Mac reboot with no manual application start. |
| Tailscale and no-development-tool operation | PASS | Durable operator confirmation event `1899ada5-09fd-4e75-9f35-a3c763573c19` records that the real application was usable from an authorised iPhone over Tailscale after reboot and before Codex, VS Code, or Terminal were opened. |
| Persistent state | PASS | A privacy-safe Supabase Auth fingerprint remained unchanged across deployment, failed candidates, rollback, container restart, and Mac reboot. No database restore or migration was performed. |
| Security and hosted-service preservation | PASS | Authentication redirection and fail-closed privacy readiness remained intact; synthetic data only was used; secrets stayed outside Git; private-only exposure was preserved; the existing Vercel deployment remained unchanged. |
| Operator handoff | PASS | The eight portable documents in this directory cover contract, lifecycle, rollback, state, onboarding, Career Coach, troubleshooting, and operations. Career Coach's separately governed R4 operations and acceptance records provide project-specific commands and evidence. |

These results satisfy R122 Tasks 423-425 through the required cross-project governance boundary. The Career Coach deployment remains a parallel Tailscale-private deployment; it does not replace or mutate the existing hosted service.
