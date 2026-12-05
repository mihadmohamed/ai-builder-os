# R138 visual review

The R138 mockup deliberately reuses the approved R130 true-white visual system. The new material is limited to private-route context, responsive destination navigation and deployment-safe status messaging.

## Fidelity ledger

| Comparison point | Approved evidence | R138 render | Decision |
| --- | --- | --- | --- |
| Global/project shell | R130 desktop overview | Same two-rail shell and Operations selection | Preserved |
| Execution graph hierarchy | R130 overview and inspector | Existing exact render is framed by private route context | Preserved |
| Mobile hierarchy | R130 paired overview/detail phones | Phone entry keeps compact header, destination list and direct graph route | Preserved |
| Palette and typography | White, navy, blue, semantic states | Same tokens and system font stack | Preserved |
| Authority copy | Controller-authoritative / read-only | Repeated at route and unavailable boundaries | Preserved |
| Failure semantics | R122 live-preservation and R130 fail-closed states | Candidate failure explicitly keeps installed release live | Preserved |
| Route scope | Existing `/deployments/` private path | Visible in route bar; no hostname disclosed | Preserved |

No image-generation pass was used because this is a small deployment adaptation inside an already-approved design system, not a new visual direction. No deliberate visual deviations remain.

## Verification record

- Compared all four R138 renders at native resolution with the approved R130 desktop and mobile source images.
- Verified the final content-addressed candidate on its isolated loopback server in desktop and 390 × 844 phone viewports.
- Verified the desktop Operations subnavigation exposes both Local intelligence and Execution graphs, and the mobile menu exposes Deployments, Local intelligence and Execution graphs.
- Verified the candidate unavailable state is controller-read-only, reports `NO_EXECUTION_GRAPH_RUNTIME`, and renders no cached or invented graph.
- Verified that the browser emitted no warning or error console messages for the final desktop and phone candidate states.
- Verified deterministic cache-busting identities for the candidate JavaScript and stylesheet assets.
- Confirmed the private-route adaptation preserves the R130 copy hierarchy, typography, white/navy/blue palette, controller-authority boundary, mobile overview/detail structure and fail-closed semantics.
