# R128 functionality-preservation map

| Existing requirement or behavior | Proposed location or treatment | Preservation rule |
| --- | --- | --- |
| Workspace, New Project, Operations and Learn navigation | Existing top-level navigation remains present; Context packages is reached from Operations | Do not rename, remove or reorder existing top-level destinations solely for R128 |
| Agents, Requirements, Delivery and Quality project navigation | Existing project navigation remains reachable from every context view | R128 adds no replacement project workflow |
| Requirement and task canonical truth | Mandatory lineage and provenance rows link to R128, its approved proposal and task identity | UI is read-only and cannot edit canonical product files |
| Approval and external-action boundaries | Mandatory lineage rail and conflict/exclusion states | Missing or oversized approval evidence blocks assembly; UI cannot approve work |
| Implementation claim and lease authority | Package work identity and redacted controller status | Never render lease credentials or let package controls alter a claim |
| R112–R117 context attribution and outcome evidence | Composition, Evidence limits and Outcomes views | Preserve existing attribution records and distinguish OS contribution from unknown host context |
| R126 target-aware mandatory lineage | Mandatory lineage rail and fail-closed overflow state | Exact target, authorization, proposal-source and work-request anchors remain mandatory |
| Operations agent/workflow health | Context packages appears as a bounded Operations sub-surface | Existing Operations views and statuses remain available and unchanged |
| Delivery progress and terminal evidence | Package rows reference work identity and outcome; Delivery remains the execution view | Context packages does not become a second delivery or run-management system |
| Quality and learning evidence | Outcomes view shows compatible-window evidence and unavailable sources | No adoption from byte reduction alone; incompatible windows are not pooled |
| Privacy-safe UI projection | Provenance, exclusions and evidence-limit metadata | No raw prompts, hidden reasoning, credentials, lease tokens or unrelated private content |
| Exact and graph retrieval | Default package assembly path | Minimum functionality never depends on embeddings |
| Optional local semantic retrieval | Explicit available/unavailable state | Similarity cannot establish truth or cross a namespace |
| Cache reuse | Budget and reuse section with hit/miss/bypass reason | Reuse requires complete fingerprint compatibility and cannot hide contradictions |
| Bounded insufficient-context recovery | Expansion history | Expansion has typed reasons and hard round/reference/byte ceilings |
| Desktop accessibility | Tables, lineage rail, keyboard focus and labelled states | Status is not conveyed by colour alone; controls and rows have accessible names |
| Mobile accessibility | Ordered list/disclosure rows with 44 px targets | No required evidence is removed; primary content avoids horizontal scrolling |

## State coverage

The concept set covers fresh, stale, unavailable, conflict, cache hit, cache bypass, semantic unavailable, mandatory-lineage overflow, successful expansion, denied expansion, privacy exclusion, telemetry unavailable and inconclusive outcome states. Empty and corrupt-index states use the same explicit-unavailable pattern and must be added as deterministic fixtures during implementation rather than invented as silent empty screens.

