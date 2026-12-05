# R138 private phone deployment gate

These artifacts define the Task 475 release-experience contract. R138 does not redesign the R130 execution workspace; it places the already-approved R122/R129/R130 web surfaces inside the real private `/deployments/` route and proves the phone, unavailable, failure and rollback-safe states before production packaging or host mutation.

## Review routes

- `prototype.html` — desktop private-route overview
- `prototype.html?view=phone` — authorised-phone entry and Operations navigation
- `prototype.html?view=unavailable` — fail-closed unavailable projection
- `prototype.html?view=recovery` — release health failure with the installed release preserved

## Rendered evidence

- `private-route-desktop.png` — private desktop entry with the approved R130 execution workspace
- `private-route-phone.png` — authorised-phone destination chooser plus the approved R130 mobile overview and node detail
- `private-route-unavailable.png` — controller projection unavailable without cached or invented evidence
- `private-route-recovery.png` — candidate rejection with the installed release and unrelated apps preserved

## Approval boundary

Approval confirms the rendered route model and [functionality-preservation map](functionality-preservation-map.md). It permits Tasks 476–478 to continue, but it does not approve installation, Caddy reload, LaunchAgent restart, release-pointer promotion, reboot, publication, or any public/network expansion. The exact Mac deployment remains separately gated immediately before mutation.

The implementation must retain the approved R130 content, typography, state colors, table/detail structure and mobile hierarchy. No new Streamlit UI is introduced.
