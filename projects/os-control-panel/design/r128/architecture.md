# R128 context architecture

## Decision

R128 introduces one controller-owned, versioned `ContextPackage` boundary. Canonical Markdown and controller history remain authoritative. Package manifests, indexes, embeddings, summaries and caches are derived, disposable projections that must be reproducible from their attributed sources.

## Identity and compatibility

The package identity binds:

- project and repository namespace;
- requirement, task and work-request identity;
- role, mode and capability identity;
- ordered source references and their content hashes;
- selection-policy fingerprint;
- capability and semantic-profile fingerprint when applicable;
- privacy-policy fingerprint;
- compatibility version;
- expansion parent and round.

The manifest records separate source-set, policy, capability, privacy and compatibility fingerprints. A cache hit requires equality across every relevant fingerprint. A package ID alone must not hide which dimension changed.

## Authority and precedence

Selection applies the repository's canonical truth order: requirements, tasks, memory/rules, append-only history, then runtime evidence. Mandatory target, authorization, claim and source-state anchors are reserved before optional material. If required anchors are unavailable, privacy-incompatible or exceed the package budget, assembly fails closed.

Deduplication may collapse byte-identical derived material, but it must preserve:

- the authoritative reference;
- contrary or superseded evidence;
- precedence and relationship labels;
- approval and lease boundaries;
- source hashes and freshness.

Semantic similarity never establishes authority and cannot displace mandatory lineage.

## Privacy and isolation

Every source and query is bound to project, repository, visibility and privacy namespaces at ingestion and retrieval. Public artifacts cannot contain private-project material. Packages store references and aggregate measurements rather than prompts, hidden reasoning, credentials, lease tokens or unrelated private content. UI projections reveal bounded metadata and redacted summaries only.

## Index and cache lifecycle

The exact/graph index is the minimum viable retrieval path. It is rebuildable and reports missing, stale, corrupt and incompatible generations explicitly. Index corruption or deletion cannot damage canonical state.

Cache publication is atomic. Readers either receive a complete compatible entry or a miss. Hash collisions, malformed entries and partial writes cause a bypass and safe rebuild. Invalidation is incremental but complete across source, policy, capability, compatibility, privacy and authorization changes.

## Optional local semantics

The semantic adapter is local, replaceable and optional. Results retain source identity, score semantics, model/profile fingerprint and privacy namespace. Unavailable, incompatible or low-confidence semantic execution falls back deterministically to exact and graph retrieval. No model is downloaded or publicly served by R128.

## Bounded expansion

Typed insufficient-context feedback may create a child package with a recorded reason, added references and budget effect. Expansion is bounded by configured round, reference and byte ceilings. Repeated evidence is suppressed. Mandatory anchors remain reserved in every round. Reaching a ceiling records a denied expansion; it does not silently grow conversation history.

## Measurement and adoption

The engine measures named OS contributions in their real units. Characters and bytes are not described as tokens. Host-managed context remains explicitly unavailable unless the host provides attributable telemetry. Baseline and candidate windows must share compatible capability and policy versions.

Adoption requires successful quality-controlled outcomes without guardrail, retry, latency or downstream-rework regression. Lower bytes or apparent cache reuse alone cannot authorize adoption. Missing telemetry is isolated as unavailable rather than converted to zero.

## Failure behavior

- Missing mandatory lineage: fail closed.
- Budget overflow by mandatory lineage: block assembly; do not omit approvals.
- Stale source hashes: mark stale and require controller-owned rebuild.
- Corrupt index/cache: bypass, rebuild and retain canonical truth.
- Semantic failure: exact/graph fallback with explicit status.
- Telemetry failure: preserve execution result and mark the measurement unavailable.
- Cross-namespace result: reject and record privacy-safe failure evidence.

