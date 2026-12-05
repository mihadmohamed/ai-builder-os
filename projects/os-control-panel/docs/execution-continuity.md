# Codex execution continuity

R119 extends the approved R118 experience to every governed Codex-native implementation. `CodexWorkRequest` remains queue authority while one project-scoped `ImplementationRun` is the logical execution and continuity authority. The controller registers or reuses that run before model execution; a managed wrapper acquires a fresh bounded implementation claim for each attempt and keeps lease material only in process memory.

When the local Codex executor reports an authoritative temporary usage limit, the run moves to `WAITING_FOR_EXECUTOR` without terminal evidence. The wrapper releases its attempt claim, and the logical run continues to hold the existing one-active-run coordination slot.

## Runtime contract

- Availability comes from the supported local Codex App Server `account/rateLimits/read` method through `codex app-server proxy`.
- Before a managed launch, the wrapper reads the supported App Server `model/list` catalog. It uses the configured model only when that model is present for the active account; otherwise it passes the catalog's single declared default explicitly to `codex exec`. A missing or ambiguous default fails closed before an implementation claim is consumed.
- The executable resolution order is `AI_BUILDER_OS_CODEX_PATH`, the current `PATH`, `~/.local/bin/codex`, then `~/.codex/bin/codex`.
- A reported reset uses the latest reset across every exhausted window plus a small buffer. Missing reset timestamps and App Server recovery use persisted, deterministically jittered 15, 30, then 60 minute checks with a 60-minute ceiling.
- Structured JSONL is preferred over machine signals, which are preferred over supported App Server availability, which is preferred over bounded versioned signatures. Exit code `2` alone is never terminal evidence.
- A temporary usage/rate/plan/capacity result enters `WAITING_FOR_EXECUTOR`. An App Server outage is also non-terminal and receives bounded rechecks. An ambiguous rejection after a thread, token use, work event, completion output, or unparseable protocol output enters `NEEDS_INSPECTION`; it is never blindly replayed.
- The exact ChatGPT-account unsupported-model diagnostic is treated as pre-execution only when its structured protocol contains no assistant or command work, consumes zero tokens, and leaves completion output empty. Error protocol items alone are diagnostic evidence, not substantive implementation. Legacy runs misclassified before this parser rule may be terminally reconciled only through an exact approved proposal, immutable failed queue outcome, empty bounded logs, and a fresh matching replacement claim; reconciliation never replays the old authority.
- A rejection is `PRE_EXECUTION_RETRYABLE` only when the executor created no thread, consumed zero tokens, emitted no work events, and left both protocol and completion output empty. The logical run permits at most two automatic retries with fresh bounded leases. Near-exhausted primary and secondary windows are both considered; a reported reset wins over the short 30-second then 2-minute fallback. A third zero-work rejection becomes `PRE_EXECUTION_RETRY_EXHAUSTED` and requires inspection.
- Lost worker identity before substantive work is shown as `WORKER_INFRASTRUCTURE_FAILURE`. If substantive work may have begun, it becomes `NEEDS_INSPECTION` instead.
- Reset-credit availability is information-only. The supervisor never consumes a reset credit.
- Each resumed attempt starts in a fresh Codex execution context and re-reads canonical requirements, tasks, history, repository instructions, and worktree state.
- The supervisor also scans every registered project for an expired direct implementation lease that still belongs to one claimed implementation request. It never pre-empts a live lease. If supported App Server evidence reports Codex exhaustion, the controller revokes the expired credential, journals the exact request/run handoff, and creates a managed `WAITING_FOR_EXECUTOR` run without launching work. If App Server availability cannot be consulted, the same expired authority enters bounded infrastructure waiting. If Codex is available or canonical task scope has drifted, replay fails closed for inspection.
- An expired-interactive handoff preserves the original controller run as lineage but never reuses its credential. After reset, the normal compare-and-swap resume renews the exact queue claim, validates requirement/task fingerprints and terminal-evidence absence, creates one fresh attempt, and acquires one fresh bounded implementation claim inside the managed worker.
- Continuity state lives under each registered project's private runtime directory and its controller lock. The supervisor enumerates the project registry; one malformed or stale project does not stop checks for healthy projects.
- Migration is idempotent by run ID. Terminal legacy history is preserved, waiting records are revalidated, and unverifiable queued/running records fail closed. The old file remains a read-only fallback for one release.
- Completion ordering is controller evidence, continuity terminal state, then queue resolution. A bounded JSON report validates project-relative paths, linked task numbers, test strings, and size before any closure.
- Web-app browser reconciliation runs only when the managed report actually completes one or more claimed tasks. A valid mockup-gate report with no completed tasks remains a successful handoff for Product Director review and is not converted into an implementation failure by optional verifier tooling.
- Persisted diagnostics are bounded and redacted. Protocol frames, raw logs, credentials, account identifiers, and coordination secrets are not stored in the availability snapshot.
- `get_next_action` reports an exact managed `NEEDS_INSPECTION` run ahead of its still-claimed queue item, so an operator is never told that frozen work is actively implementing.

The supervisor does not scrape prompts or reconstruct private conversation logs. Recovery is based only on controller-owned request/lease state and supported bounded availability evidence. This keeps the Career Coach R5 failure mode recoverable without making local Codex session files an authority source.

## Supervisor commands

Run one due check without installing a service:

```shell
PYTHONPATH="$PWD/projects/os-control-panel/src:$PWD" .venv/bin/python projects/os-control-panel/tools/execution_supervisor.py --once
```

Preview the per-user LaunchAgent property list:

```shell
.venv/bin/python projects/os-control-panel/tools/manage_execution_supervisor.py render
```

The management tool also provides `install`, `uninstall`, and `status`. Installation, reload, or activation is an explicit operator action and is intentionally not performed as part of R119 code acceptance. After releasing updated code, an operator must separately reload the installed LaunchAgent (for example by an approved `bootout`/`bootstrap` cycle) before the resident process uses it. The generated agent runs as the logged-in user, uses resolved absolute paths, has a minimal environment, discards unbounded standard streams, and writes a bounded redacted event log under the private runtime root.

R125 adds `validate` and `reload` actions. Validation performs a clean import check and emits a deterministic source fingerprint before any service change. Every cycle records bounded policy, schema, classifier, process-start, and source-fingerprint metadata so a post-reload operator can detect source drift without exposing runtime content. If the installed plist already points to the current source, an approved `launchctl kickstart -k` reload is sufficient and avoids rewriting the plist.

## Known-defect recovery

Historical recovery is exact-run and allowlist based. The controller accepts only a failed run whose sole terminal evidence is the legacy `Codex exited with code 2.` classification, contains no changed files, tests, or completed tasks, retains canonical lineage, and belongs to a requirement still eligible for implementation. Completed requirements, cancellations, policy/auth/configuration failures, substantive outcomes, missing lineage, and arbitrary failures are rejected. An eligible recovery requires an exact Product Director authorization event, appends supersession history, and creates a fresh request through the normal queue; historical records are never rewritten. A historical run whose requirement was later completed is classified `COMPLETED_PRODUCT_OUTCOME` and remains immutable.

## Safe manual retry

The control panel's **Check availability and retry now** action refreshes App Server state. It cannot bypass a blocking window, retry-after, requirement eligibility, or controller coordination. When the scheduled retry time arrives and availability has returned, an atomic compare-and-swap claim creates one fresh worker attempt; competing checks cannot launch duplicates.

When a user has already applied an available Codex usage reset, `describe_verified_reset_resume` can seal one exact waiting managed run for review. `resume_waiting_implementation_after_verified_reset` requires that exact Product Director approval, a fresh supported App Server availability result with no blocking window, unchanged source hashes and authorization lineage, an eligible claimed request, and no live or competing worker. It clears the obsolete retry time, advances the same run by one attempt, and delegates launch ownership to the existing compare-and-swap path. Rejection, cancellation, stale state, unavailable capacity, or a failed locked revalidation leaves the waiting run unchanged. A private transaction journal and one privacy-safe history event make retries idempotent and converge interruption after the state transition without creating duplicate attempts.

## Troubleshooting and compatibility

- `codex app-server daemon version` must be supported by the selected CLI.
- `codex app-server proxy --help` must expose the control-socket proxy.
- Managed `codex exec` uses `--approve-for-me` without also passing an explicit `--sandbox` value. Current CLIs make those flags mutually exclusive; `--approve-for-me` already routes approval through the workspace-write sandbox, while passing both rejects the process before a thread can start.
- The managed child receives stdin from `/dev/null`. A LaunchAgent may otherwise expose a pipe that remains open; `codex exec` treats piped stdin as additional prompt content and can wait indefinitely for EOF before creating a thread.
- If App Server health checks fail, the client performs bounded start/restart recovery and returns to a delayed waiting state rather than launching substantive execution.
- `CODEX_APP_SERVER_UNAVAILABLE` is an infrastructure recovery state, not quota evidence. Only an authoritative App Server snapshot or tightly recognized Codex rejection produces `CODEX_USAGE_LIMIT`.
- If CLI resolution fails, set `AI_BUILDER_OS_CODEX_PATH` to the absolute path of an executable standalone Codex CLI. Set it when running the supervisor manager's `render` or `install` action so the generated LaunchAgent contains it. An existing installation must be regenerated and reloaded to pick up the setting.
- A PID is not treated as attempt identity. Persisted attempt IDs, timestamps, heartbeat fields, and atomic state transitions prevent stale workers from authorizing a second attempt.
- The Recovery views deliberately show only safe category, code, attempt, availability, gate, and timing fields. Prompts, raw output, account identity, credentials, cookies, paths, and leases remain unavailable to the UI.
