"""Read-only terminal projection; never infer lineage from human-written prose."""
from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Literal


@dataclass(frozen=True)
class DiagnosisRoute:
    outcome: Literal['actionable', 'consumed', 'satisfied', 'superseded', 'ambiguous']
    reason: str
    evidence: tuple[str, ...] = ()


def diagnosis_route(request: Any, *, signals: list[dict], diagnoses: list[dict],
                    experiments: list[dict]) -> DiagnosisRoute:
    """Project one namespace-scoped queue identity against irreversible signal state.

    A signal's terminal transition is controller-owned and irreversible. It
    consumes the review recommendation, without asserting delivery or adoption.
    Terminal experiment evidence refines the label; it never authorizes work.
    Missing/duplicate/conflicting identities must request inspection, not replay.
    """
    if any(not isinstance(row, dict) for rows in (signals, diagnoses, experiments) for row in rows):
        return DiagnosisRoute('ambiguous', 'Malformed lineage record.')
    signal_id = str(request.payload.get('signal_id', ''))
    provenance = request.payload.get('opportunity_provenance', 'production_detected')
    identity_key = 'seed_id' if provenance == 'audit_seed' else 'signal_id'
    matches = [x for x in signals if x.get(identity_key) == signal_id]
    ds = [x for x in diagnoses if x.get('diagnosis_id') == request.diagnosis_id]
    if not signal_id or len(matches) != 1 or len(ds) != 1:
        return DiagnosisRoute('ambiguous', 'Missing or multiply matching signal/diagnosis identity.')
    signal, diagnosis = matches[0], ds[0]
    if (diagnosis.get('signal_id') != signal_id
            or signal.get('project') != request.project_name
            or signal.get('capability_id') != request.payload.get('capability_id')
            or diagnosis.get('opportunity_provenance', 'production_detected')
            != request.payload.get('opportunity_provenance', 'production_detected')):
        return DiagnosisRoute('ambiguous', 'Signal, capability or diagnosis provenance does not match.')
    linked = [x for x in experiments if x.get('diagnosis_id') == request.diagnosis_id]
    ids = [x.get('experiment_id') for x in linked]
    if (len(linked) > 1 or len(ids) != len(set(ids)) or any(not x for x in ids)
            or any(x.get('signal_id') != signal_id for x in linked)):
        return DiagnosisRoute('ambiguous', 'Conflicting experiment lineage.')
    refs = (signal_id, request.diagnosis_id, *sorted(ids))
    status = signal.get('status')
    if provenance == 'audit_seed' and status in {'insufficient_evidence', 'rejected'}:
        return DiagnosisRoute('consumed', 'Audit outcome is terminal for this diagnosis; no experiment is authorized.', refs)
    if status in {'resolved', 'dismissed'}:
        if any(x.get('status') not in {'adopted', 'rejected', 'inconclusive', 'rolled_back'} for x in linked):
            return DiagnosisRoute('ambiguous', 'Terminal signal conflicts with unfinished experiment.', refs)
        if status == 'dismissed':
            return DiagnosisRoute('superseded', 'Signal is terminally dismissed; review is no longer actionable.', refs)
        if linked:
            return DiagnosisRoute('satisfied', 'Resolved signal and exact terminal experiment consume the review path.', refs)
        return DiagnosisRoute('consumed', 'Signal is terminally resolved; no delivery or adoption is inferred.', refs)
    if status not in {'open', 'diagnosing', 'experimenting'}:
        return DiagnosisRoute('ambiguous', 'Unknown signal lifecycle state.', refs)
    return DiagnosisRoute('actionable', 'The exact diagnosis remains unresolved.', refs)
