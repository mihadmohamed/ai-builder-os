# R128 mockup visual review

## Review outcome

The Product Director approved the concept set on 11 October 2026. Generated sample identities, dates and source names remain illustrative only; production copy and records must come from controller-owned state and the approved R128 lineage.

## Coverage reviewed

1. Desktop inventory preserves dense scanability with a selected-row/detail pattern rather than a card grid.
2. Mandatory lineage is visually ahead of optional evidence and remains visible in both desktop and mobile concepts.
3. Bytes, budget and cache reuse are labelled without inventing token counts or complete prompt coverage.
4. Exclusions, conflicts and unavailable evidence remain first-class rather than being hidden in tooltips.
5. Exception states block or fall back explicitly; they do not silently omit approval evidence.
6. Mobile tables become labelled disclosure rows while retaining status, budget, lineage, sources and evidence limits.
7. The corrected exception concept removes package creation, rebuild and expansion mutation controls from the read-only surface.

## Known concept inaccuracies to correct in implementation

- Generated sample task numbers, dates, source names and hashes are placeholders, not canonical evidence.
- The two desktop concepts show alternative responsive navigation treatments. Implementation must reuse the existing Streamlit navigation helpers and add no unrelated destination.
- The earlier `context-packages-desktop.png` and `context-packages-exceptions-desktop.png` drafts contain mutation controls and are explicitly rejected. Only the `-v2` desktop concepts are proposed for approval.
- The mobile concept's compact top navigation is a responsive rendering target, not authority to change the existing information architecture.

## Approval checklist

- Information architecture and read-only Operations placement are acceptable.
- Desktop overview/detail hierarchy is acceptable.
- Desktop stale, overflow, conflict, fallback and expansion states are acceptable.
- Mobile list/detail ordering and disclosure behavior are acceptable.
- Functionality-preservation map is complete.
- Architecture boundaries are acceptable.
