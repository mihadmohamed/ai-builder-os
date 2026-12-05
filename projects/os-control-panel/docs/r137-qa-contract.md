# R137 QA authority and isolation contract

R137 revision 1 authorizes fixture repair and attributable classification. It does
not authorize changes to hosted-learning or concept hierarchy behavior. Their
existing assertions remain executable and their observed failures remain visible.

The broad baseline executes from a disposable checkout with a fresh home, registry,
runtime and no inherited provider credentials. Import-time runtime paths are
cleared between cases. Stable and seeded shuffled order use the same collected
suite. Source files in the working checkout are never used as writable fixtures.
Only the installed Python dependency environment is shared.

QA evidence lives under the resolved project's private controller runtime. Reports
are content addressed and immutable, with atomic project-locked publication. A
replay cannot move the latest pointer backwards. Reports contain source hashes,
test identities, outcome codes and exception fingerprints; no runner output,
exception text, user data or absolute machine paths. Full diagnostic output is
transient operator output, never canonical evidence.

A quarantine must specify an exact test and failure fingerprint, source hash,
owner, reason, evidence, timezone-aware expiry and removal condition. Expired,
changed-source and changed-failure entries cannot classify a new failure as known.
A known failure is always `KNOWN_FAILURES`, never `PASS`. Empty/all-skipped results
are unavailable, timeout or incomplete runs are blocked, source changes are stale,
and unmatched observed failures are regressions. These statuses project through
the existing Quality review interface into Delivery, release and PM evidence.
They do not bypass any release approval or suitability decision.

R139's broad-suite log established 16 observed failures/errors. R137 repairs the
live-document and controller-registration fixtures using explicit requirements
and pending tasks, preserving assertions. Hosted-learning landing/access/preview
and concept hierarchy expectations require a Product Director behavior decision;
any quarantine for them expires after seven days, with QA accountable for removal.
No additional failure may be automatically added to that accepted set.

Validation includes repeated clean runs, a seeded shuffle, isolated affected
modules, record integrity/idempotency/concurrency, exact quarantine expiry and
fingerprint checks, consumer consistency, malformed/privacy rejection and timeout.

## Verified baseline, 20 October 2026

Two clean runs and seed 137 agree on all 801 case identities, outcomes and failure
fingerprints: 793 passing, seven assertion failures and one error. The 15 focused
QA infrastructure checks pass. Running the affected modules separately preserves
the same two workspace hierarchy failures and six hosted-learning failures.
The exact report identities, source attribution and eight accountability entries
are in `r137-qa-baseline.json`; the full immutable records are private runtime data.

The quarantine expires at **27 October 2026, 00:00 UTC**. A real projection at that
boundary reports all eight as regressions. A mocked approval-persistence check
confirmed the release payload and Delivery projection use the same report identity
and `KNOWN_FAILURES` status as Quality and PM. It created no release approval.

The remaining product decisions concern the intended hosted-learning landing,
access request, preview enlargement and learning-plan navigation behavior, plus
concept family grouping and parent-step recommendation. Assertions are preserved;
resolution requires an explicitly authorized behavior or expectation change.

Run the baseline from the repository root:

```sh
.venv/bin/python projects/os-control-panel/tools/qa_baseline_runner.py --publish
.venv/bin/python projects/os-control-panel/tools/qa_baseline_runner.py --seed 137
```

A run with observed failures exits nonzero even when every failure is known.
Focused runs cannot replace the full project baseline. Legacy Quality reviews
remain inspectable, while the canonical full-suite record remains authoritative.
