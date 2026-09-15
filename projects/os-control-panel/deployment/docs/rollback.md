# Rollback

Rollback switches application code and routing; it never restores a database backup or reverses schema changes.

Automatic behavior:

- build failure: no candidate exists and live is untouched;
- candidate health failure: candidate is stopped and live stays routed;
- Caddy validation failure: no route change occurs;
- reload failure: the prior snippet is restored under lock;
- post-promotion health failure: route returns to the previous slot, previous health is verified, and `ROLLBACK_SUCCEEDED` or `ROLLBACK_FAILED` is recorded.

Manual rollback creates a new auditable deployment attempt targeting the previous healthy image. It requires exact rollback authorization and refuses to proceed when no previous deployment is available.

If `ROLLBACK_FAILED`, do not change persistent data. Inspect rollback and application logs, confirm the prior image/container exists, validate Caddy, and restore the known-good route using a newly approved operator action.

Backward-incompatible migrations reduce rollback safety and block during preflight unless separately authorized.
