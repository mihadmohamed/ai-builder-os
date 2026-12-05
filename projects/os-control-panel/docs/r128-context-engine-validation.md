# R128 context-engine validation

## Scope

This evidence covers the approved Task 451 mockups, architecture and functionality-preservation map, followed by Tasks 452–457. The implementation adds a versioned, privacy-safe context-package contract, deterministic assembly, content-addressed reuse, bounded expansion, rebuildable exact/graph retrieval, an optional local semantic adapter, claim-time integration, and a read-only Operations projection.

## Operational sample

- Project: `os-control-panel`
- Requirement: `R128`
- Package: `f8266c0d2aa34b9e15f77fbb9c939ccdee700ac940255d2c8f1d32faae914690`
- Selected sources: 6
- Selected bytes: 56,927 of a 64,000-byte ceiling
- Explicit exclusions: 10
- Mandatory lineage: requirement, approved task scope, approval event and implementation claim
- Token/provider-cache telemetry: unavailable
- Host-managed hidden context: unavailable and not represented as zero

The sample demonstrates that the controller can assemble and persist an attributable package for real governed work. It does not, by itself, establish an operating-economics improvement.

## Verification boundaries

- The index stores structural terms, paths, symbols, imports, hashes and sizes. It does not persist arbitrary document-body tokens.
- Project and repository namespaces are checked during assembly and retrieval. Mandatory lineage fails closed on namespace, privacy or budget violations.
- Cache compatibility includes source-universe, selection-policy, capability, privacy and compatibility-version fingerprints.
- Corrupt cache records are isolated and reported; they are not reused as evidence.
- Dependency retrieval performs one deterministic, project-bounded graph hop from exact or term matches.
- Semantic retrieval is optional. An unavailable or failing adapter falls back to deterministic exact/graph retrieval.
- Expansion is bounded to two rounds and twelve sources per round, with typed reasons and parent-package lineage.
- The dashboard is read-only and exposes no assemble, approve or rerun control.

## Adoption decision

**Inconclusive.** Adoption as an efficiency improvement requires at least five comparable successful outcomes, compatible capability windows, attributable context-byte reduction, and no quality, guardrail, latency or downstream-rework regression. Those outcome windows and provider token/cache signals do not yet exist. The implementation is therefore enabled as measurable infrastructure, while any claim of economic benefit remains gated on later evidence.

