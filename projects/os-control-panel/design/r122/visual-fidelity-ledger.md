# R122 visual fidelity ledger

Comparison date: 9 September 2026

Approved references: `deployment-desktop.png`, `deployment-mobile.png`, and `deployment-recovery-mobile.png`.

Implementation evidence: `implementation-desktop.png` and `implementation-mobile.png` from the standalone app at `deployment-console/`.

| Area | Approved intent | Implementation result | Outcome |
|---|---|---|---|
| Application boundary | Dedicated web application with its own navigation shell | React application and API are independent of Streamlit; `src/app.py` is unchanged | PASS |
| Desktop hierarchy | Page title and action, then readiness/current/timeline, history/recovery/logs, and migration warning | Same hierarchy and three-column proportions at 1440 px | PASS |
| Deployment state | Healthy live version remains visually distinct from failed candidate | Green healthy markers, red candidate failure, explicit “Live application unaffected” copy | PASS |
| Rollback safety | Rollback target, route impact, progress, and database warning remain visible | All four appear in the recovery view; rollback and migration controls remain separate | PASS |
| Logs and history | Bounded stage tabs and compact release history | Tabbed monospace logs and selectable release history retained | PASS |
| Mobile flow | Single-column recovery path with large actions and no horizontal overflow | 390 px layout follows the approved sequence with full-width actions | PASS |
| Responsive cards | Recovery action and log remain bounded cards | Mobile breakpoint explicitly restores card borders and radii | PASS after correction |
| Accessibility | Clear state text must not rely on colour alone | Icons, labels, headings, focus rings, button names, and textual statuses are present | PASS |
| Operator interaction | Deploy action opens a bounded review and preflight path | Unique deploy action opens an accessible dialog; preflight reports its outcome without mutating live state | PASS |
| Runtime data | Approved cards must remain useful outside preview mode | Readiness, lifecycle, versions, history, failures, and migration risk map from the deployment API/state; recovery versions are not hard-coded | PASS |
| Browser quality | Responsive implementation should load without browser errors | Desktop and 390 px mobile checks report no console errors; mobile document width equals viewport width | PASS |

The implementation intentionally omits phone status-bar chrome from the product UI; that chrome belongs to the device, not the webpage.
