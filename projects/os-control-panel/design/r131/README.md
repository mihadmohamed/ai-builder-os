# R131 laboratory · rendered mockup v1

Requirement revision 1 is approved. **Rendered mockup approval is pending.**
Task 490 has produced a prototype, architecture contract, functionality map and
browser evidence; Tasks 491–496 have not begun. No application file was changed.

Open `prototype.html` through a loopback static server. The prototype uses only
local HTML/CSS/JS, illustrative fixtures and native dialogs. It makes no API calls,
stores no state, runs no experiment and creates no approval or production action.

## Review coverage

| Surface | Desktop | Mobile |
| --- | --- | --- |
| Experiment list and all six candidate classes | [View](experiments-desktop.png) | [View](experiments-mobile.png) |
| Approved diagnosis and sealed specification | [View](specification-desktop.png) | [View](specification-mobile.png) |
| Compatible baseline/candidate comparison | [View](comparison-desktop.png) | [View](comparison-mobile.png) |
| Insufficient evidence | [View](inconclusive-desktop.png) | [View](inconclusive-mobile.png) |
| Rejected candidate | [View](rejected-desktop.png) | [View](rejected-mobile.png) |
| Quarantined candidate | [View](quarantined-desktop.png) | [View](quarantined-mobile.png) |
| Superseded hypothesis and retained learning | [View](retained-desktop.png) | [View](retained-mobile.png) |
| Exact PM adoption review and rollback identity | [View](promotion-desktop.png) | [View](promotion-mobile.png) |
| Inactive monitoring | [View](monitoring-desktop.png) | [View](monitoring-mobile.png) |
| Illustrative regression and rollback recommendation | [View](monitoring-regression-desktop.png) | [View](monitoring-regression-mobile.png) |
| Controller unavailable and recovery | [View](unavailable-desktop.png) | [View](unavailable-mobile.png) |

## Validation

Browser plugin/skill unavailable; used installed Playwright Chromium without new
dependencies. Checked 1440×1040 desktop and 390×844 mobile. Page identity, meaningful
content, absence of framework error overlay, horizontal overflow, console errors
and screenshots passed for all eight core routes. Native dialogs and browser
interactions were exercised: empty search, status filter, opening comparison,
proposal preview, rejected/quarantined/inconclusive adoption stops, monitoring
regression and unavailable recovery. See `browser-validation.json`.

Visual inspection found the existing blue/navy web-console language preserved,
readable stacked mobile comparison, retained navigation and explicit example-data
labels. The mobile view rail scrolls horizontally while the page has no horizontal
overflow. Figures and identities are illustrative, except the labelled R137 QA
baseline. No actual product/economic benefit, model evaluation or live monitoring
is claimed. Real controller/API/application verification belongs after approval.

`isolation-feasibility.json` records a synthetic OS-restriction probe, including
failed startup profiles and the successful base-interpreter capability result.
It is a feasibility result, not production sandbox implementation or certification.
The [architecture](architecture.md) defines additional capability, escape, private
read, timeout and unsupported-platform checks required during implementation.

Approval should cover this prototype v1, desktop/mobile states, the architecture
boundaries and [functionality-preservation map](functionality-preservation-map.md).
It authorizes continued implementation within R131; it does not authorize adopting
an experiment, modifying production configuration, deployment, host reload or API use.
