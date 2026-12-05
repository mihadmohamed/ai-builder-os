# R128 context-package mockup

Status: approved by Product Director on 11 October 2026

These rendered concepts and the linked architecture and preservation map are the Task 451 validation artifacts. They define the proposed operator experience for inspecting controller-owned context packages before the production context engine or application surface is implemented.

## Concept set

- `context-packages-desktop-v2.png` — desktop package inventory and selected-package overview, including composition, mandatory lineage, provenance, budget, reuse, exclusions, conflicts and evidence limits. This corrected version is explicitly read-only.
- `context-packages-exceptions-desktop-v2.png` — desktop stale, overflow, cache-bypass, semantic-unavailable, bounded-expansion, exclusion and telemetry-unavailable states. This corrected version is read-only; earlier unapproved drafts are not part of the proposed visual contract.
- `context-packages-mobile.png` — mobile inventory and package-detail order, with tables transformed into labelled disclosure rows rather than a card grid.
- `architecture.md` — controller authority, identity, precedence, privacy, lifecycle, invalidation, expansion and measurement decisions.
- `functionality-preservation-map.md` — mapping from R128 and existing OS behavior to the proposed surface.
- `visual-review.md` — concept QA, responsive coverage and known generator inaccuracies that implementation must correct.

## Information architecture

The proposed surface is a read-only projection inside Operations. It does not create, rebuild, mutate, approve or route packages. The primary flow is:

1. filter and select a package by project, role, mode and freshness;
2. understand the work identity, freshness, budget and cache state;
3. inspect composition and mandatory approval lineage;
4. inspect authoritative provenance, exclusions, conflicts and expansion history;
5. inspect quality/outcome evidence and explicit unavailable measurements.

Desktop uses a package inventory beside an open detail canvas. Mobile orders status, budget, evidence limits and mandatory lineage before optional disclosure sections. Required evidence is never hidden solely to save space.

## Design system

- Background: true white.
- Text: dark navy with cool-gray secondary text.
- Accent: cobalt for selection and navigation.
- Semantic states: green fresh/reused, amber stale/conflict, red blocked/failure, gray unavailable.
- Containers: open tables, lists, lineage rails and bounded callouts; no decorative dashboard grid.
- Typography: editorial sans-serif with deliberate compact control text.
- Geometry: subtle cool-gray borders, small radii and minimal shadow.
- Mobile: 44 px minimum targets, one-column disclosure order and no primary horizontal scrolling.

## Allowed prominent copy

- Context packages
- Package detail
- Provenance
- Outcomes
- Composition
- Mandatory lineage
- Budget and reuse
- Exclusions
- Conflicts
- Expansion history
- Evidence limits
- Host-managed context is unavailable
- Mandatory lineage exceeds the budget
- Cache bypassed: capability fingerprint changed
- Local semantic retrieval unavailable — exact and graph retrieval used

## Approval boundary

The Product Director approved these artifacts in chat on 11 October 2026; durable intent event `b1b8b96a-b4d8-4775-b4da-85ef8de6a96d` records the exact gate. This approval authorizes Task 451 completion and makes this concept set the visual and functional reference for later R128 implementation. It does not authorize production routing changes, API-backed execution, model download, deployment, publication, or mutation of existing controller approvals and leases. Tasks 452–455 may implement the non-UI engine under the active R128 claim; Task 456 remains bound to this visual contract.
