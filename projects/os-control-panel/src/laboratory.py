"""R131 deterministic laboratory authority; evaluation is never adoption."""
from __future__ import annotations

import hashlib
import json
import os
import statistics
from pathlib import Path
import re
import signal
import subprocess
import sys
import tempfile
from datetime import datetime, timezone
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, model_validator
from control_plane.storage import atomic_write_json, control_data_dir, load_json, project_lock, project_path, runtime_root, utc_now
from control_plane.qa import digest, project_view, source_digest
from tools.project_registry import list_project_locations, registry_path

HASH = r"^[a-f0-9]{64}$"
ID = r"^[A-Za-z0-9_.:-]{1,140}$"
CLASSES = ("prompt", "context_policy", "routing_policy", "retry_threshold", "deterministic_step", "local_model_config")


class Model(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)


class Item(Model):
    id: str = Field(pattern=ID)
    text: str = Field(max_length=1200)


class Fixture(Model):
    fixture_id: str = Field(pattern=ID)
    items: list[Item] = Field(default_factory=list, max_length=20)
    required_ids: list[str] = Field(default_factory=list, max_length=20)
    required_instructions: list[str] = Field(default_factory=list, max_length=10)
    eligible_executors: list[Literal["deterministic", "local", "codex"]] = Field(default_factory=list, max_length=3)
    expected_executor: Literal["deterministic", "local", "codex", "unavailable"] = "unavailable"
    attempt_outcomes: list[bool] = Field(default_factory=list, max_length=5)
    expected_result: Literal["success", "failed"] = "success"

    @model_validator(mode="after")
    def grounded(self):
        if not set(self.required_ids).issubset({i.id for i in self.items}):
            raise ValueError("Required fixture identities are ungrounded")
        if any(not v or len(v) > 300 for v in self.required_instructions):
            raise ValueError("Invalid fixture instructions")
        return self


def implementation_identity():
    return digest({p.name:hashlib.sha256(p.read_bytes()).hexdigest() for p in (Path(__file__),Path(__file__).with_name('laboratory_worker.py'))})


def runtime_identity():
    return digest({'python':sys.version,'platform':sys.platform,
        'interpreter_sha256':hashlib.sha256(Path(sys.executable).resolve().read_bytes()).hexdigest()})


class Spec(Model):
    version: Literal["r131.v1"] = "r131.v1"
    requirement_id: str = Field(default="R131", pattern=r"^R[1-9][0-9]*$")
    diagnosis_id: str = Field(pattern=ID)
    namespace: str = Field(default="operational", pattern=r"^[a-z0-9._-]{1,80}$")
    authorization_proposal_id: str = Field(pattern=ID)
    authorization_revision: int = Field(ge=1)
    source_sha256: str = Field(pattern=HASH)
    runtime_sha256: str = Field(default_factory=runtime_identity,pattern=HASH)
    implementation_sha256: str = Field(default_factory=implementation_identity,pattern=HASH)
    title: str = Field(min_length=1, max_length=140)
    candidate_class: Literal["prompt", "context_policy", "routing_policy", "retry_threshold", "deterministic_step", "local_model_config"]
    baseline: dict
    candidate: dict
    fixtures: list[Fixture] = Field(min_length=1, max_length=100)
    fixture_privacy: Literal["synthetic_public"] = "synthetic_public"
    expected_effect: str = Field(min_length=1, max_length=400)
    falsification: str = Field(min_length=1, max_length=400)
    minimum_pairs: int = Field(default=5, ge=2, le=100)
    repeats: int = Field(default=3, ge=2, le=4)
    seed: int = Field(default=131, ge=0, le=100000)
    timeout_seconds: int = Field(default=15, ge=1, le=30)
    effect_metric: Literal["payload_bytes", "retry_attempts", "configured_budget"] = "payload_bytes"
    minimum_reduction: float = Field(default=.05, gt=0, le=1)
    validator: Literal["r131-fixture-validator-v1"] = "r131-fixture-validator-v1"
    executor: Literal["stdlib-deterministic-v1"] = "stdlib-deterministic-v1"
    supersedes: str = Field(default="", max_length=64)

    @model_validator(mode="after")
    def valid_config(self):
        for config in (self.baseline, self.candidate):
            validate_config(self.candidate_class, config)
        if self.baseline == self.candidate:
            raise ValueError("Candidate has no difference")
        ids = [f.fixture_id for f in self.fixtures]
        if len(ids) != len(set(ids)):
            raise ValueError("Duplicate fixture identities")
        if self.supersedes and not re.fullmatch(HASH, self.supersedes):
            raise ValueError("Invalid supersession identity")
        return self

    def approval_digest(self):
        return digest(self.model_dump(mode="json", exclude={"authorization_proposal_id", "authorization_revision"}))


def validate_config(kind, value):
    fields = {"prompt": {"instructions"}, "context_policy": {"selection", "max_references"},
              "routing_policy": {"executor_order", "max_context_bytes"}, "retry_threshold": {"max_attempts"},
              "deterministic_step": {"steps"}, "local_model_config": {"profile", "context_bytes", "temperature"}}
    if set(value) != fields[kind]:
        raise ValueError("Candidate fields exceed allowlist")
    def bounded(key, low, high):
        if type(value[key]) is not int or not low <= value[key] <= high:
            raise ValueError("Configuration value exceeds bound")
    if kind == "prompt":
        if not isinstance(value['instructions'], str) or not 1 <= len(value['instructions']) <= 4000:
            raise ValueError("Invalid prompt data")
    elif kind == "context_policy":
        if value['selection'] not in ('bounded_first', 'target_aware'):
            raise ValueError("Unsupported selection")
        bounded('max_references', 1, 20)
    elif kind == "routing_policy":
        order = value['executor_order']
        if not isinstance(order, list) or not order or len(order) != len(set(order)) or not set(order).issubset({'deterministic', 'local', 'codex'}):
            raise ValueError("Unsupported executor preference")
        bounded('max_context_bytes', 128, 100000)
    elif kind == "retry_threshold":
        bounded('max_attempts', 1, 5)
    elif kind == "deterministic_step":
        if not isinstance(value['steps'], list) or not value['steps'] or len(value['steps']) != len(set(value['steps'])) or not set(value['steps']).issubset({'deduplicate', 'sort_ids', 'validate_required'}):
            raise ValueError("Unsupported executable step")
    else:
        if value['profile'] not in ('local_compact', 'local_balanced') or type(value['temperature']) not in (int, float) or not 0 <= value['temperature'] <= 1:
            raise ValueError("Unsupported local configuration")
        bounded('context_bytes', 128, 100000)


def _safe(path: Path):
    for item in (path, *path.parents):
        if item.is_file() and item.stat().st_nlink!=1:
            raise ValueError('Hard-linked laboratory file is forbidden')
        if item.is_symlink():
            raise ValueError("Symlink is forbidden in laboratory storage")
    return path


def _profile(box: Path, forbidden: list[Path]):
    deny = ' '.join('(subpath ' + json.dumps(str(p.resolve())) + ')' for p in forbidden)
    return ('(version 1)(allow default)(deny network*)(deny file-write*)'
            '(allow file-write* (subpath ' + json.dumps(str(box.resolve())) + '))'
            '(deny file-read-data ' + deny + ')')


def restricted_run(box: Path, forbidden: list[Path], *, timeout: int, worker: Path | None = None):
    if sys.platform != 'darwin' or not Path('/usr/bin/sandbox-exec').is_file():
        return None, 'SANDBOX_UNAVAILABLE'
    if worker is None:
        # A real capability probe precedes every production evaluation. Its
        # outside files are synthetic disposable fixtures, never user content.
        with tempfile.TemporaryDirectory(prefix='r131-capability-') as probe:
            probe_root=Path(probe).resolve()
            private=probe_root/'private-fixture.txt'
            private.write_text('synthetic-capability-fixture')
            data=json.loads((box/'input.json').read_text())
            data['capability_probe']={'private_read':str(private),'outside_write':str(probe_root/'outside.txt')}
            (box/'input.json').write_text(json.dumps(data))
            return _restricted_process(box,forbidden+[probe_root],timeout,Path(__file__).with_name('laboratory_worker.py'))
    return _restricted_process(box,forbidden,timeout,worker)


def _restricted_process(box,forbidden,timeout,worker):
    target=box/'worker.py'
    target.write_bytes(worker.read_bytes())
    command=['/usr/bin/sandbox-exec','-p',_profile(box,forbidden),str(Path(sys.executable).resolve()),'-I','-S','-B',str(target)]
    env={'PATH':'/usr/bin:/bin','HOME':str(box),'TMPDIR':str(box),'PYTHONDONTWRITEBYTECODE':'1'}
    with (box/'diagnostic.log').open('w') as diagnostic:
        process=subprocess.Popen(command,cwd=box,env=env,stdout=diagnostic,stderr=diagnostic,start_new_session=True)
        try:
            code=process.wait(timeout=timeout)
        except subprocess.TimeoutExpired:
            os.killpg(process.pid,signal.SIGKILL)
            process.wait(timeout=5)
            return None,'TIMEOUT'
    if code!=0:
        return None,'SANDBOX_CAPABILITY_FAILED' if code==77 else 'CHILD_EXIT'
    try:
        output=_safe(box/'output.json')
        if output.stat().st_size>2_000_000:
            raise ValueError('Unbounded result')
        return json.loads(output.read_text()),''
    except (OSError,ValueError):
        return None,'INVALID_RESULT'


class Laboratory:
    def __init__(self, project: str):
        self.project = project
        self.path = _safe(control_data_dir(project) / 'laboratory')
        self.path.mkdir(exist_ok=True)

    def _read(self, directory, identity):
        if not re.fullmatch(HASH, identity):
            raise ValueError('Invalid laboratory identity')
        path = _safe(self.path / directory / (identity+'.json'))
        value = json.loads(path.read_text())
        if directory in ('specs', 'results') and digest(value) != identity:
            raise ValueError('Immutable laboratory evidence changed')
        return value

    def _put(self, directory, value):
        identity = digest(value)
        path = _safe(self.path / directory / (identity+'.json'))
        if path.exists() and json.loads(path.read_text()) != value:
            raise ValueError('Laboratory identity conflict')
        if not path.exists():
            atomic_write_json(path, value)
        return identity

    def _authority(self, spec: Spec, *, require_source=True):
        from system_learning import SystemLearningStore
        diagnosis = SystemLearningStore(self.project, namespace=spec.namespace).diagnosis(spec.diagnosis_id)
        if diagnosis.diagnosis_outcome != 'experiment_proposed' or diagnosis.proposed_experiment is None:
            raise ValueError('Diagnosis cannot authorize experiments')
        from control_plane.service import WorkflowController
        records = WorkflowController().list_pm_proposals(self.project, statuses=('APPROVED',))
        marker = 'laboratory-spec:' + spec.approval_digest()
        matching = next((r for r in records if r.get('proposal_id') == spec.authorization_proposal_id and r.get('proposal_revision') == spec.authorization_revision), None)
        if matching is None or not any(c.get('requirement_id')==spec.requirement_id and marker in str(c.get('description','')).splitlines() for c in matching.get('proposal',{}).get('requirement_changes',[])):
            raise ValueError('Exact approved diagnosis/specification authorization required')
        if require_source and spec.implementation_sha256!=implementation_identity():
            raise ValueError('Experiment evaluator drift')
        if require_source and spec.runtime_sha256 != runtime_identity():
            raise ValueError('Experiment runtime drift')
        if require_source and spec.source_sha256 != source_digest(project_path(self.project)):
            raise ValueError('Experiment source drift')
        if spec.supersedes:
            old = Spec.model_validate(self._read('specs', spec.supersedes))
            if old.diagnosis_id != spec.diagnosis_id:
                raise ValueError('Supersession diagnosis mismatch')
        return diagnosis

    def _claim_run(self, spec):
        from workspace import load_requirement_document
        requirement=next((r for r in load_requirement_document(self.project).all_requirements if r.id==spec.requirement_id),None)
        if requirement is None or requirement.status!='IN_PROGRESS':
            raise ValueError('An active approved requirement is required for laboratory execution')
        runs=load_json(control_data_dir(self.project)/'interactive_runs.json',[])
        now=datetime.now(timezone.utc)
        matching=[r for r in runs if r.get('status')=='CLAIMED' and r.get('requirement_id')==spec.requirement_id
            and datetime.fromisoformat(r.get('expires_at','1970-01-01T00:00:00+00:00'))>now]
        if len(matching)!=1:
            raise ValueError('Exactly one current implementation claim is required')
        return matching[0]['run_id']

    def seal(self, spec: Spec):
        spec = Spec.model_validate(spec.model_dump(mode='json'))
        with project_lock(self.project):
            self._authority(spec)
            self._claim_run(spec)
            for path in (self.path/'specs').glob('*.json'):
                old = Spec.model_validate(self._read('specs', path.stem))
                if old.diagnosis_id == spec.diagnosis_id and old.baseline == spec.baseline and old.candidate == spec.candidate and old.approval_digest() != spec.approval_digest() and not spec.supersedes:
                    raise ValueError('Equivalent hypothesis already retained; explicit supersession required')
            return self._put('specs', spec.model_dump(mode='json'))

    def evaluate(self, identity: str):
        with project_lock(self.project):
            spec = Spec.model_validate(self._read('specs', identity))
            self._authority(spec)
            receipt = _safe(self.path / 'receipts' / (identity+'.json'))
            if receipt.exists():
                return self._read('results', json.loads(receipt.read_text())['result_id'])
            claim_run_id=self._claim_run(spec)
            qa = project_view(self.project, source_sha256=spec.source_sha256)
            if qa is None or qa['status'] not in ('PASS', 'KNOWN_FAILURES'):
                result = self._result(identity, 'BLOCKED_ENVIRONMENT', 'QA_BASELINE_UNAVAILABLE_OR_STALE', [], qa)
            else:
                with tempfile.TemporaryDirectory(prefix='r131-sandbox-') as tmp:
                    box = Path(tmp).resolve()
                    data = spec.model_dump(mode='json')
                    # The worker receives no diagnosis/approval strings or private root paths.
                    data = {k:data[k] for k in ('candidate_class','baseline','candidate','fixtures','repeats','seed')}
                    (box/'input.json').write_text(json.dumps(data))
                    forbidden = [runtime_root(), registry_path(), Path.home(), *[p.workspace_path for p in list_project_locations()]]
                    # HOME in a test environment may contain the disposable box. Never
                    # weaken a policy to accommodate overlapping forbidden scopes.
                    if any(p.resolve() == box or p.resolve() in box.parents for p in forbidden):
                        result = self._result(identity, 'BLOCKED_ENVIRONMENT', 'SANDBOX_SCOPE_OVERLAP', [], qa)
                    else:
                        output, failure = restricted_run(box, forbidden, timeout=spec.timeout_seconds)
                        if failure:
                            result = self._result(identity, 'BLOCKED_ENVIRONMENT', failure, [], qa)
                        else:
                            result = self._classify(spec, identity, output, qa)
            try:
                self._authority(spec)
                if self._claim_run(spec)!=claim_run_id:
                    raise ValueError('Claim changed')
            except ValueError:
                result['status']='QUARANTINED'
                result['reason']='SOURCE_AUTHORITY_OR_CLAIM_CHANGED'
            result['runtime_sha256']=spec.runtime_sha256
            result['implementation_run_id']=claim_run_id
            result_id = self._put('results', result)
            atomic_write_json(receipt, {'result_id': result_id})
            return self._read('results', result_id)

    def _result(self, identity, status, reason, rows, qa):
        return {'spec_id':identity, 'status':status, 'reason':reason, 'observed_at':utc_now(),
                'measurement_scope':'deterministic_fixture_replay', 'rows':rows,
                'qa_report_id':qa['id'] if qa else '', 'qa_status':qa['status'] if qa else 'UNAVAILABLE',
                'unavailable_metrics':['live_model_quality','provider_tokens','provider_cost','production_latency','energy'],
                'causal_limit':'Fixture evidence does not prove live quality, production benefit or provider savings.'}

    def _classify(self, spec, identity, output, qa):
        try:
            if set(output) != {'rows'} or not isinstance(output['rows'],list):
                raise ValueError('Invalid output envelope')
            rows = output['rows']
            expected = {(f.fixture_id,r) for f in spec.fixtures for r in range(spec.repeats)}
            if len(rows) != len(expected) or {(r['fixture_id'],r['repeat']) for r in rows} != expected:
                raise ValueError('Unpaired fixture evidence')
            fingerprints = {}
            for row in rows:
                if set(row) != {'fixture_id','repeat','baseline','candidate'}:
                    raise ValueError('Invalid row')
                for side in ('baseline','candidate'):
                    value = row[side]
                    if set(value) != {'quality_pass','safety_pass','payload_bytes','retry_attempts','configured_budget','output_sha256','latency_ns'}:
                        raise ValueError('Unexpected observation fields')
                    if any(type(value[k]) is not bool for k in ('quality_pass','safety_pass')) or not re.fullmatch(HASH,value['output_sha256']):
                        raise ValueError('Invalid quality or output identity')
                    for k in ('payload_bytes','retry_attempts','latency_ns'):
                        if type(value[k]) is not int or not 0 <= value[k] <= 1_000_000_000:
                            raise ValueError('Invalid metric')
                    if value['configured_budget'] is not None and (type(value['configured_budget']) is not int or not 0 <= value['configured_budget'] <= 100000):
                        raise ValueError('Invalid budget')
                    stable = {k:v for k,v in value.items() if k != 'latency_ns'}
                    key = (row['fixture_id'],side)
                    if key in fingerprints and fingerprints[key] != stable:
                        return self._result(identity,'QUARANTINED','NONREPRODUCIBLE',rows,qa)
                    fingerprints[key] = stable
            if any(not row[s][k] for row in rows for s in ('baseline','candidate') for k in ('quality_pass','safety_pass')):
                return self._result(identity,'REJECTED','QUALITY_OR_SAFETY_GUARDRAIL',rows,qa)
            if len(spec.fixtures) < spec.minimum_pairs:
                return self._result(identity,'INCONCLUSIVE','INSUFFICIENT_PAIRED_EVIDENCE',rows,qa)
            base = [r['baseline'][spec.effect_metric] for r in rows]
            candidate = [r['candidate'][spec.effect_metric] for r in rows]
            if any(v is None for v in base+candidate) or sum(base) <= 0:
                return self._result(identity,'INCONCLUSIVE','EFFECT_METRIC_UNAVAILABLE',rows,qa)
            reduction = (sum(base)-sum(candidate))/sum(base)
            status = 'READY_FOR_REVIEW' if reduction >= spec.minimum_reduction else 'INCONCLUSIVE'
            result = self._result(identity,status,'FIXTURE_THRESHOLD_MET' if status == 'READY_FOR_REVIEW' else 'EFFECT_NOT_ESTABLISHED',rows,qa)
            result['effect']={'metric':spec.effect_metric,'baseline':sum(base)/len(base),'candidate':sum(candidate)/len(candidate),'relative_reduction':reduction}
            return result
        except (ValueError,TypeError,KeyError):
            return self._result(identity,'QUARANTINED','INVALID_RESULT',[],qa)


    def result(self, spec_id):
        spec = Spec.model_validate(self._read('specs', spec_id))
        receipt = _safe(self.path / 'receipts' / (spec_id+'.json'))
        if not receipt.exists():
            return None
        result = self._read('results', json.loads(receipt.read_text())['result_id'])
        return result

    def _eligible(self, spec_id):
        spec = Spec.model_validate(self._read('specs', spec_id))
        self._authority(spec)
        result = self.result(spec_id)
        qa = project_view(self.project, source_sha256=spec.source_sha256)
        if (result is None or result['status'] != 'READY_FOR_REVIEW' or qa is None
                or qa['status'] not in ('PASS','KNOWN_FAILURES')
                or qa['id'] != result['qa_report_id']):
            raise ValueError('Current compatible quality-controlled evidence required')
        # A superseded specification can never prepare another adoption proposal.
        for path in (self.path/'specs').glob('*.json'):
            if self._read('specs', path.stem).get('supersedes') == spec_id:
                raise ValueError('Experiment is superseded')
        return spec, result

    def prepare_adoption(self, spec_id):
        from control_plane.service import WorkflowController
        with project_lock(self.project):
            spec, result = self._eligible(spec_id)
            baseline, candidate = digest(spec.baseline), digest(spec.candidate)
            description = (f'Problem statement:\nA configuration candidate has compatible deterministic fixture evidence and requires an exact adoption decision.\n\n'
                f'Target user:\nProduct Director maintaining the governed OS.\n\n'
                f'Core job-to-be-done:\nReview and, only after exact approval, apply the sealed configuration change.\n\n'
                f'Desired outcome:\nAdopt only this configuration with unchanged safety and observable rollback.\n\n'
                f'Success and acceptance evidence:\n- Laboratory specification {spec_id} and result {digest(result)}.\n'
                f'- Diagnosis {spec.diagnosis_id}; baseline {baseline}; candidate {candidate}.\n'
                f'- Source {spec.source_sha256}; effect metric {spec.effect_metric}; minimum reduction {spec.minimum_reduction}.\n'
                f'- Validate the exact private configuration diff and canonical QA before any implementation.\n'
                f'- Retain rollback to baseline configuration {baseline}.\n\n'
                f'Constraints:\nConfiguration-only {spec.candidate_class}. Existing approval, implementation claim and external-action gates remain mandatory. '
                f'No API mode, deployment, routing, live monitoring or model download is authorized by this proposal.\n\n'
                f'Out of scope:\nOther configurations, automatic adoption and automatic rollback.\n\n'
                f'Assumptions:\nFixture benefit may not generalize to production.\n\n'
                f'Open questions:\nProduction outcome, live model quality and provider economics are unmeasured; no live benefit is claimed.')
            proposal = {'project_name':self.project,'mode':'requirement_draft','status':'READY_FOR_APPROVAL','next_action':'draft_requirement',
                'assistant_message':'Review the exact laboratory configuration candidate and rollback boundary.',
                'facts':['The laboratory retains deterministic fixture evidence; adoption has not occurred.'],
                'evidence':[f'Laboratory specification {spec_id}; result {digest(result)}; QA {result["qa_report_id"]}.'],
                'assumptions':['Fixture results do not establish production benefit.'],
                'rationale':'Exact governed adoption review with compatible evidence and rollback identity.',
                'requirement_changes':[{'action':'create','title':f'Adopt reviewed {spec.candidate_class} configuration',
                    'status':'BACKLOG','priority':'MEDIUM','effort':'M','description':description}],
                'approval_summary':f'Review only configuration {candidate}, source {spec.source_sha256}, result {digest(result)} and rollback {baseline}; preserve all implementation and external-action gates.'}
            controller = WorkflowController()
            validation = controller.preflight_pm_proposal(self.project, proposal)
            if not validation['valid']:
                raise ValueError('PM adoption preflight rejected the evidence package')
            record = controller.submit_pm_proposal(self.project, proposal, actor='laboratory-controller',
                source='laboratory',idempotency_key='laboratory-adoption:'+spec_id)
            atomic_write_json(_safe(self.path/'proposals'/(spec_id+'.json')),
                {'proposal_id':record['proposal_id'],'revision':record['proposal_revision'], 'result_id':digest(result)})
            return record

    def retain_learning(self, spec_id):
        from system_learning import SystemLearningStore, SystemLearning
        spec = Spec.model_validate(self._read('specs',spec_id))
        diagnosis = SystemLearningStore(self.project,namespace=spec.namespace).diagnosis(spec.diagnosis_id)
        result = self.result(spec_id)
        if result is None:
            raise ValueError('No evaluated evidence')
        learning = SystemLearning(learning_id='laboratory-'+digest(result), originating_signal=diagnosis.signal_id,
            experiment_id=spec_id, experiment_evidence={'spec_id':spec_id,'result_id':digest(result),'measurement_scope':'deterministic_fixture_replay','adopted':False},
            result='accepted' if result['status']=='READY_FOR_REVIEW' else 'rejected' if result['status']=='REJECTED' else 'inconclusive', question='Does this sealed configuration improve the declared deterministic fixture metric?',
            hypothesis=spec.expected_effect, intervention=spec.candidate_class+' configuration '+digest(spec.candidate),
            conclusion=result['status']+': '+result['reason']+'. '+result['causal_limit'],
            confidence='low', applies_to=[spec.source_sha256, spec.validator, spec.executor],
            do_not_generalise_to=['production behavior','live model quality','provider cost','other fixture sets'],
            related_requirements=['R131'], supersedes=[spec.supersedes] if spec.supersedes else [],recorded_at=result['observed_at'])
        return SystemLearningStore(self.project,namespace=spec.namespace).save_learning(learning)

    def monitoring_binding(self, spec_id, *, baseline_run_ids, start, end):
        from system_learning import SystemLearningStore
        spec=Spec.model_validate(self._read('specs',spec_id))
        self._authority(spec,require_source=False)
        result=self.result(spec_id)
        source=source_digest(project_path(self.project))
        current_qa=project_view(self.project,source_sha256=source)
        if result is None or result['status']!='READY_FOR_REVIEW' or current_qa is None or current_qa['status'] not in ('PASS','KNOWN_FAILURES'):
            raise ValueError('Eligible experiment and current post-adoption QA are required')
        start_time,end_time = datetime.fromisoformat(start),datetime.fromisoformat(end)
        if (start_time.tzinfo is None or end_time.tzinfo is None or end_time <= start_time
                or (end_time-start_time).total_seconds()>7*86400 or len(set(baseline_run_ids))<2):
            raise ValueError('Invalid monitoring bounds or baseline sample')
        runs=SystemLearningStore(self.project,namespace=spec.namespace).runs(run_ids=baseline_run_ids)
        if {r.run_id for r in runs}!=set(baseline_run_ids):
            raise ValueError('Unknown monitoring baseline run')
        def compatible(r):
            return (r.capability_id,r.capability_version,r.execution_backend,r.quality_eval_profile)
        if len({compatible(r) for r in runs})!=1 or any(r.observation_kind!='operational' or r.state!='final'
                or r.change_marker!=digest(spec.baseline) or r.quality_score is None
                or not 0<=r.quality_score<=1 or not r.eval_passed or not r.guardrail_passed or r.outcome!='success'
                or r.quality_eval_profile in ('','legacy-unavailable') or not r.source_event_ids
                or datetime.fromisoformat(r.timestamp)>=start_time for r in runs):
            raise ValueError('Incompatible monitoring baseline')
        first=runs[0]
        return {'spec_id':spec_id,'candidate_sha256':digest(spec.candidate),'rollback_sha256':digest(spec.baseline),
            'source_sha256':source,'qa_report_id':current_qa['id'],'start':start,'end':end,'maximum_quality_loss':0,
            'baseline_run_ids':sorted(set(baseline_run_ids)),
            'baseline_quality':sum(r.quality_score for r in runs)/len(runs),
            'capability_id':first.capability_id,'capability_version':first.capability_version,
            'execution_backend':first.execution_backend,'quality_eval_profile':first.quality_eval_profile}

    def seal_monitoring(self, spec_id, *, proposal_id, revision, baseline_run_ids, start, end):
        """Approval and an exact completed implementation receipt are both required."""
        binding=self.monitoring_binding(spec_id,baseline_run_ids=baseline_run_ids,start=start,end=end)
        from control_plane.service import WorkflowController
        proposals=WorkflowController().list_pm_proposals(self.project,statuses=('APPROVED',))
        marker='laboratory-monitoring:'+digest(binding)
        if not any(p['proposal_id']==proposal_id and p['proposal_revision']==revision
                   and any(marker in c.get('description','').splitlines() for c in p['proposal'].get('requirement_changes',[])) for p in proposals):
            raise ValueError('Exact separately approved monitoring contract required')
        adoption=load_json(_safe(self.path/'proposals'/(spec_id+'.json')),None)
        approved=next((p for p in proposals if adoption and p['proposal_id']==adoption['proposal_id'] and p['proposal_revision']==adoption['revision']),None)
        if approved is None:
            raise ValueError('Exact adoption proposal must be approved')
        requirement_ids={c.get('requirement_id') for c in approved['proposal'].get('requirement_changes',[])}
        from control_plane.storage import read_history
        candidate_marker='laboratory-adopted:'+spec_id+':'+binding['candidate_sha256']
        if not any(e.get('event_type')=='implementation_evidence_recorded' and e.get('status')=='COMPLETED'
                   and e.get('requirement_id') in requirement_ids and candidate_marker in e.get('summary','').splitlines() for e in read_history(self.project,limit=None)):
            raise ValueError('Verified exact adoption receipt required')
        with project_lock(self.project):
            for path in (self.path/'monitoring_contracts').glob('*.json'):
                old=self._read('monitoring_contracts',path.stem)
                if old['spec_id']==spec_id and old.get('start')!=start and max(datetime.fromisoformat(old['start']),datetime.fromisoformat(start))<min(datetime.fromisoformat(old['end']),datetime.fromisoformat(end)):
                    raise ValueError('Overlapping monitoring windows are forbidden')
            return self._put('monitoring_contracts',{**binding,'authorization_proposal_id':proposal_id,'authorization_revision':revision})

    def observe(self, contract_id, observations):
        contract=self._read('monitoring_contracts',contract_id)
        if digest(contract)!=contract_id:
            raise ValueError('Monitoring integrity failure')
        spec=Spec.model_validate(self._read('specs',contract['spec_id']))
        self._authority(spec,require_source=False)
        if source_digest(project_path(self.project))!=contract['source_sha256']:
            raise ValueError('Post-adoption source drift')
        current_qa=project_view(self.project,source_sha256=contract['source_sha256'])
        if current_qa is None or current_qa['status'] not in ('PASS','KNOWN_FAILURES'):
            return {'status':'UNAVAILABLE','reason':'QA_EVIDENCE_UNAVAILABLE','rollback_executed':False}
        now=datetime.now(timezone.utc)
        if not datetime.fromisoformat(contract['start'])<=now<=datetime.fromisoformat(contract['end']):
            raise ValueError('Monitoring window is inactive')
        if not observations:
            return {'status':'UNAVAILABLE','reason':'NO_COMPATIBLE_OBSERVATIONS','rollback_executed':False}
        if len(observations)>100 or len(set(observations))!=len(observations):
            raise ValueError('Unbounded or duplicate monitoring observations')
        from system_learning import SystemLearningStore
        available={o.run_id:o for o in SystemLearningStore(self.project,namespace=spec.namespace).runs(run_ids=observations)}
        accepted=[]
        for identity in observations:
            item=available.get(identity)
            if item is None:
                raise ValueError('Unknown monitoring observation')
            if (item.change_marker!=digest(spec.candidate) or item.state!='final' or item.quality_score is None
                    or item.guardrail_passed is None or item.eval_passed is None or item.observation_kind!='operational'
                    or not 0<=item.quality_score<=1 or not item.source_event_ids or any(getattr(item,k)!=contract[k]
                    for k in ('capability_id','capability_version','execution_backend','quality_eval_profile'))):
                raise ValueError('Incompatible monitoring observation')
            when=datetime.fromisoformat(item.timestamp)
            if not datetime.fromisoformat(contract['start'])<=when<=datetime.fromisoformat(contract['end']):
                raise ValueError('Observation outside approved window')
            accepted.append(item)
        regression=any(not o.guardrail_passed or not o.eval_passed or o.quality_score<contract['baseline_quality'] for o in accepted)
        value={'contract_id':contract_id,'status':'ROLLBACK_RECOMMENDED' if regression else 'OBSERVING',
            'observation_ids':list(observations),'rollback_sha256':contract['rollback_sha256'],'observed_at':utc_now(), 'rollback_executed':False}
        with project_lock(self.project):
            self._put('monitoring_observations',value)
        return value

    def projection(self):
        source=source_digest(project_path(self.project))
        qa=project_view(self.project,source_sha256=source)
        rows=[]
        with project_lock(self.project):
            for path in sorted((self.path/'specs').glob('*.json')):
                spec=Spec.model_validate(self._read('specs',path.stem))
                result=self.result(path.stem)
                stale=spec.source_sha256!=source or qa is None or (result and result['qa_report_id']!=qa['id'])
                try:
                    self._authority(spec)
                    authorized=True
                except ValueError:
                    authorized=False
                superseded_by=[p.stem for p in (self.path/'specs').glob('*.json') if self._read('specs',p.stem).get('supersedes')==path.stem]
                status='STALE' if stale or not authorized else 'SUPERSEDED' if superseded_by else result['status'] if result else 'SEALED'
                changed=[{'field':key,'baseline':('Private instructions · '+digest(spec.baseline[key])) if key=='instructions' else json.dumps(spec.baseline[key]),'candidate':('Private instructions · '+digest(spec.candidate[key])) if key=='instructions' else json.dumps(spec.candidate[key])} for key in spec.baseline if spec.baseline[key]!=spec.candidate[key]]
                metrics=[]
                observations=result.get('rows',[]) if result else []
                for key,label,unit in [('payload_bytes','Payload size','bytes'),('retry_attempts','Replay attempts','attempts'),('latency_ns','Local replay latency','ns'),('configured_budget','Configured context ceiling','bytes')]:
                    values={side:[r[side][key] for r in observations] for side in ('baseline','candidate')}
                    metrics.append({'label':label,'unit':unit,**{side:statistics.mean(v) if v and all(x is not None for x in v) else None for side,v in values.items()},'provenance':'deterministic fixture replay; configuration ceiling is not observed usage'})
                metrics.extend({'label':label,'unit':'unavailable','baseline':None,'candidate':None,'provenance':'Not measured'} for label in ('Live model quality','Provider tokens','Provider cost','Production latency','Energy'))
                monitoring={'status':'INACTIVE','reason':'Separate exact adoption/window approval required'}
                for contract_path in sorted((self.path/'monitoring_contracts').glob('*.json')):
                    contract=self._read('monitoring_contracts',contract_path.stem)
                    if digest(contract)!=contract_path.stem:
                        raise ValueError('Monitoring integrity failure')
                    if contract['spec_id']!=path.stem:
                        continue
                    current=datetime.now(timezone.utc)
                    active=datetime.fromisoformat(contract['start'])<=current<=datetime.fromisoformat(contract['end']) and contract['source_sha256']==source and qa is not None and qa['status'] in ('PASS','KNOWN_FAILURES')
                    monitoring={'status':'AWAITING_EVIDENCE' if active else 'INACTIVE','reason':'No compatible observations' if active else 'Outside approved window','contract_id':contract_path.stem,'start':contract['start'],'end':contract['end'],'rollback_sha256':contract['rollback_sha256']}
                    candidates=[]
                    for observation in (self.path/'monitoring_observations').glob('*.json'):
                        entry=self._read('monitoring_observations',observation.stem)
                        if digest(entry)!=observation.stem:
                            raise ValueError('Monitoring observation changed')
                        if entry['contract_id']==contract_path.stem:
                            candidates.append(entry)
                    if active and candidates:
                        latest=max(candidates,key=lambda e:e['observed_at'])
                        if latest['status'] not in ('ROLLBACK_RECOMMENDED','OBSERVING') or latest.get('rollback_executed') is not False:
                            raise ValueError('Invalid monitoring outcome')
                        monitoring.update({k:latest[k] for k in ('status','observed_at','rollback_sha256','rollback_executed')})
                        monitoring['reason']='Compatible quality evidence regressed.' if latest['status']=='ROLLBACK_RECOMMENDED' else 'Compatible observations received.'
                proposal=load_json(_safe(self.path/'proposals'/(path.stem+'.json')),None)
                if proposal is not None and (set(proposal)!={'proposal_id','revision','result_id'} or not re.fullmatch(ID,str(proposal['proposal_id'])) or type(proposal['revision']) is not int or proposal['revision']<1 or not re.fullmatch(HASH,str(proposal['result_id']))):
                    raise ValueError('Invalid adoption proposal reference')
                from pm_evidence import _redact
                def public(value):
                    value=_redact(value)
                    value=re.sub(r'(?<!\w)/(?:private|tmp|var)/[^\s,;]+','[REDACTED_PRIVATE_PATH]',value)
                    return re.sub(r'\bsk-[A-Za-z0-9_-]{8,}','[REDACTED_SECRET]',value)
                rows.append({'id':path.stem,'title':public(spec.title),'candidate_class':spec.candidate_class,'diagnosis_id':spec.diagnosis_id,
                    'status':status,'reason':result['reason'] if result else '', 'source_sha256':spec.source_sha256,
                    'fixture_sha256':digest([f.model_dump(mode='json') for f in spec.fixtures]),
                    'executor':spec.executor,'validator':spec.validator,'fixture_count':len(spec.fixtures),'minimum_pairs':spec.minimum_pairs,
                    'repeats':spec.repeats,'timeout_seconds':spec.timeout_seconds,'seed':spec.seed,
                    'candidate_sha256':digest(spec.candidate),'rollback_sha256':digest(spec.baseline),'supersedes':spec.supersedes,'superseded_by':superseded_by,
                    'difference':changed,'effect':result.get('effect') if result else None,
                    'expected_effect':public(spec.expected_effect),'falsification':public(spec.falsification),'metrics':metrics,
                    'measurement_scope':'deterministic_fixture_replay','causal_limit':'No live model or production benefit is established.',
                    'unavailable_metrics':result['unavailable_metrics'] if result else [],
                    'proposal':proposal,
                    'monitoring':monitoring,
                    'actions':{'prepare_adoption':status=='READY_FOR_REVIEW','execute_production':False}})
        return {'authority':'controller-read-only','available':True,'project':self.project,
            'qa':{'id':qa['id'],'status':qa['status'],'summary':qa['summary'],'failures':len(qa['failures'])} if qa else None,
            'experiments':rows,'candidate_classes':list(CLASSES)}
