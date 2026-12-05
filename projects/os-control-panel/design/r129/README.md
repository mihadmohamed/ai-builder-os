# R129 local-intelligence mockup

Status: awaiting Product Director approval

These Task 458 artifacts validate the local-intelligence trust model and complete desktop/mobile operator journey before application implementation.

## Concept set

- `local-intelligence-desktop-v2.png` — corrected capability matrix and Qwen profile detail grounded in current local availability; resource admission remains explicitly not measured.
- `local-intelligence-states-desktop.png` — deterministic validation fixtures for drift/suspension, resource pressure, unavailable runtime, insufficient evidence and no-ping-pong fallback.
- `local-intelligence-mobile-v2.png` — corrected mobile inventory and profile-detail hierarchy with operable disclosure links and 44 px controls.
- `visual-direction.png` — built-in image-generation concept used as a direction reference; implementation fidelity is governed by the rendered HTML captures above.
- `prototype.html` and `prototype.css` — inspectable static prototype used to render the concepts; these files are design artifacts, not application code.
- `architecture.md` — controller authority, identity, evidence, privacy, resource, eligibility, drift and fallback decisions.
- `functionality-preservation-map.md` — mapping from R120, R128, current Operations behavior and the existing deployment web app to the proposed route.

## Product direction

The operator surface belongs in the existing deployment web application under `/operations/local-intelligence`. It must not be added to the Streamlit dashboard. Existing deployment routes and current Streamlit behavior remain unchanged.

## Current-machine truth represented

- Apple M4, arm64, 16 GB unified memory;
- Ollama 0.34.0 on loopback;
- installed `qwen3.5:9b-q4_K_M`, not loaded during inspection;
- no compatible installed embedding, reranking or alternate local runtime profile;
- no comparable R129 shadow outcomes yet, so the detected Qwen profile is explicitly not route-eligible.

## Approval boundary

Approval of these artifacts authorizes Task 458 completion and makes them the visual/functional reference for Task 463. It does not authorize application implementation, production routing, downloads, licence acceptance, storage expansion, API-backed execution, service exposure, deployment or publication. Canonical R129 runtime metadata must be amended from Streamlit to the deployment web app before Task 458 can be approved.
