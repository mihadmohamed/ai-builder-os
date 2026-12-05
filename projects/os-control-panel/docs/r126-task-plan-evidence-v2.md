# R126 task-plan evidence v2 contract

Status: implemented candidate; operational adoption remains inconclusive.

## Controller-owned selection

`target-aware-newest-first.v2` is the sole selector authority for targeted PM task-plan history. It scans complete canonical history before applying the 12-reference output bound. Target matching uses exact requirement identity, including bounded free-text matching, so `R1` does not match `R11`.

For every target, the selector builds a multi-hop closure over reviewed proposal, authorization, request, origin-request, run, implementation-run, diagnosis, and signal identifiers. It reserves these mandatory anchors before any contextual fill:

1. the latest exact target anchor;
2. the latest provable approved authorization;
3. the linked submitted proposal source for that authorization; and
4. the latest exact work request.

Remaining relevant capacity is filled newest-first. Valid ISO timestamps sort first; ties use event ID and canonical line position. Malformed non-anchor timestamps remain deterministic and last. Missing, malformed, or unprovable mandatory anchors make the product-history source unavailable. Mandatory anchors exceeding the cap produce an explicit lineage-overflow result; no partially authoritative references are returned.

## Privacy and provenance

References contain only reviewed safe scalar fields. `relationship` identifies the typed selector relationship and `lineage_identity` contains only allowlisted identity field names and values. Email addresses, assigned secrets or tokens, bearer values, and private `/Users` or `/home` paths are redacted. Raw prompts, transcripts, tool output, leases, and arbitrary event payload fields are never copied.

The source reports `source_total_count`, `scanned_count`, `relevant_count`, `relevant_omitted_count`, `lineage_omitted_count`, `source_truncated_count`, exact canonical-JSON payload bytes, and measurement provenance. Legacy `omitted_count` remains readable and represents safe source records not returned.

## Compatibility and rollback boundary

Legacy and v1 packets deserialize through defaulted fields and retained artifacts are not rewritten. Non-task-plan modes retain their prior 200-event and selection behavior. Only `pm.task_plan` advances to capability marker `2026-10-10.r126.candidate-v2`; existing baseline construction rejects mixed capability versions and monitoring isolates incompatible windows. Controller rollback requires an explicit policy/capability change, not UI state.

Implementation verification is not adoption. Adoption remains pending five compatible operational v2 runs, each with success, guardrail, and quality score 1.0, plus at least 50% attributable evidence-byte reduction and at least 20% median active-latency improvement. Task complexity and specialist consultation must be disclosed as confounders.

## Regression fixture matrix

The focused suite covers complete-history targets older than 200 events, approvals under more than 12 newer target events, multi-hop identity closure, mandatory-cap overflow, missing and malformed anchors, malformed timestamps, stable ties, exact `R1`/`R11` matching, relevant versus unrelated omissions, privacy redaction, byte reproducibility, legacy loading, unavailable sources, non-task-plan preservation, and v1/v2 baseline isolation.
