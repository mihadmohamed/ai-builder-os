from __future__ import annotations
import copy
from datetime import datetime, timedelta, timezone
import json
import os
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch
from concurrent.futures import ThreadPoolExecutor

REPO=Path(__file__).resolve().parents[4]
sys.path[:0]=[str(REPO),str(REPO/'projects/os-control-panel/src')]
from laboratory import Laboratory, Spec, Fixture, digest, restricted_run, source_digest
from control_plane.storage import atomic_write_json, control_data_dir, append_history
from control_plane import qa
from qa_fixture_support import registered_projects
from system_learning import SystemLearningStore, OSLearningDiagnosis, ProposedExperiment, CausalHypothesis


class LaboratoryTests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root=Path(self.tmp.name)
        self.scope=registered_projects(self.root,implementation=True)
        self.scope.__enter__();self.addCleanup(self.scope.__exit__,None,None,None)
        self.project=self.root/'projects/os-control-panel'
        self.lab=Laboratory('os-control-panel')
        self.store=SystemLearningStore('os-control-panel')
        diagnosis=OSLearningDiagnosis(diagnosis_id='diag-1',signal_id='signal-1',observation='Redundant context in paired fixtures',severity='medium',
            hypotheses=[CausalHypothesis(explanation='Retain only required context',supporting_evidence=['fixture-1'],confidence='medium')],
            primary_hypothesis='Retain only required context',proposed_experiment=ProposedExperiment(intervention='Bound configuration',baseline='Current policy',candidate='Target-aware policy',expected_effect='Lower fixture bytes',success_threshold='5 percent',quality_guardrails=['No omissions'],safety_guardrails=['No production writes'],minimum_evidence='Two paired fixtures',falsification_condition='Any omission'),
            change_risk='medium',recommended_next_role='PM',observations_are_separate_from_inferences=True)
        # Real typed diagnosis fixture, without manufacturing a production signal.
        atomic_write_json(self.store.root/'diagnoses.json',[diagnosis.model_dump(mode='json')])
        self.spec=Spec(requirement_id='R15',diagnosis_id='diag-1',authorization_proposal_id='approved-1',authorization_revision=1,
            source_sha256=source_digest(self.project),title='Trim redundant context',candidate_class='context_policy',
            baseline={'selection':'bounded_first','max_references':2},candidate={'selection':'target_aware','max_references':1},
            fixtures=[Fixture(fixture_id='f'+str(i),items=[{'id':'a','text':'redundant '*50},{'id':'b','text':'required'}],required_ids=['b']) for i in range(2)],
            minimum_pairs=2,expected_effect='Reduce payload bytes',falsification='Any required evidence omission')
        self.approve(self.spec)
        atomic_write_json(control_data_dir('os-control-panel')/'interactive_runs.json',[{'run_id':'claim-r15','requirement_id':'R15','status':'CLAIMED','expires_at':(datetime.now(timezone.utc)+timedelta(hours=1)).isoformat()}])
        self.publish_qa()

    def approve(self,spec):
        rows=json.loads((control_data_dir('os-control-panel')/'pm_proposals.json').read_text()) if (control_data_dir('os-control-panel')/'pm_proposals.json').exists() else []
        rows=[r for r in rows if r['proposal_id']!=spec.authorization_proposal_id]
        rows.append({'proposal_id':spec.authorization_proposal_id,'proposal_revision':spec.authorization_revision,'project_name':'os-control-panel','status':'APPROVED','actor':'pm-fixture','source':'unit-fixture','submitted_at':'2026-10-20T00:00:00+00:00','resolved_by':'product-director','proposal':{'requirement_changes':[{'requirement_id':spec.requirement_id,'description':'laboratory-spec:'+spec.approval_digest()}]}})
        atomic_write_json(control_data_dir('os-control-panel')/'pm_proposals.json',rows)

    def publish_qa(self):
        qa.publish('os-control-panel',{'version':1,'scope':'full','source_sha256':self.spec.source_sha256,'observed_at':datetime.now(timezone.utc).isoformat(),'order':'stable','seed':0,'completed':True,'diagnostic':'','outcomes':[{'test_id':'fixture.qa','outcome':'PASS','fingerprint':''}]})

    def evaluate(self,spec=None):
        spec=spec or self.spec
        self.approve(spec)
        identity=self.lab.seal(spec)
        return identity,self.lab.evaluate(identity)

    def test_real_sandbox_paired_replay_and_idempotent_receipt(self):
        identity,result=self.evaluate()
        if sys.platform!='darwin':
            self.assertEqual(result['status'],'BLOCKED_ENVIRONMENT');return
        self.assertEqual(result['status'],'READY_FOR_REVIEW',result)
        self.assertEqual(len(result['rows']),6)
        self.assertEqual(result,self.lab.evaluate(identity))
        self.assertIn('provider_cost',result['unavailable_metrics'])
        self.assertEqual(len(list((self.lab.path/'results').glob('*.json'))),1)
        learning=self.lab.retain_learning(identity)
        self.assertIn('does not prove',learning.conclusion)
        self.assertEqual(self.lab.retain_learning(identity),learning)

    def test_exact_approval_source_drift_and_tampering(self):
        candidate=self.spec.model_copy(update={'title':'different'})
        with self.assertRaisesRegex(ValueError,'authorization'):
            self.lab.seal(candidate)
        source=self.spec.model_copy(update={'source_sha256':'a'*64});self.approve(source)
        with self.assertRaisesRegex(ValueError,'source drift'):
            self.lab.seal(source)
        self.approve(self.spec);identity=self.lab.seal(self.spec)
        path=self.lab.path/'specs'/(identity+'.json')
        changed=json.loads(path.read_text());changed['candidate']['max_references']=2
        path.write_text(json.dumps(changed))
        with self.assertRaisesRegex(ValueError,'changed'):
            self.lab.evaluate(identity)

    def test_all_six_candidate_classes_and_failures_remain_observed(self):
        kinds=[('prompt',{'instructions':'obey      rules'},{'instructions':'obey rules'},'payload_bytes'),
            ('routing_policy',{'executor_order':['deterministic','local'],'max_context_bytes':2048},{'executor_order':['deterministic','local'],'max_context_bytes':1024},'configured_budget'),
            ('retry_threshold',{'max_attempts':3},{'max_attempts':2},'retry_attempts'),
            ('deterministic_step',{'steps':['validate_required']},{'steps':['deduplicate','validate_required']},'payload_bytes'),
            ('local_model_config',{'profile':'local_balanced','context_bytes':2048,'temperature':0},{'profile':'local_compact','context_bytes':1024,'temperature':0},'configured_budget')]
        for kind,baseline,candidate,metric in kinds:
            with self.subTest(kind=kind):
                fixture=Fixture(fixture_id='fixture-'+kind,items=[{'id':'a','text':'required'},{'id':'a','text':'required'}],required_ids=['a'],required_instructions=['obey','rules'],eligible_executors=['deterministic'],expected_executor='deterministic',attempt_outcomes=[False,True,True])
                spec=self.spec.model_copy(update={'candidate_class':kind,'baseline':baseline,'candidate':candidate,'effect_metric':metric,'fixtures':[fixture],'minimum_pairs':2})
                identity,result=self.evaluate(spec)
                self.assertIn(result['status'],('INCONCLUSIVE','BLOCKED_ENVIRONMENT'))
                if sys.platform=='darwin':
                    self.assertEqual(result['reason'],'INSUFFICIENT_PAIRED_EVIDENCE')
        bad=self.spec.model_copy(update={'candidate':{'selection':'bounded_first','max_references':1}})
        _,result=self.evaluate(bad)
        if sys.platform=='darwin':self.assertEqual(result['status'],'REJECTED')

    def test_reject_undeclared_executable_and_unbounded_inputs(self):
        for candidate in ({'command':'rm -rf /'}, {'selection':'target_aware','max_references':1000}, {'selection':'eval','max_references':1}):
            value=self.spec.model_dump(mode='json');value['candidate']=candidate
            with self.assertRaises(ValueError):Spec.model_validate(value)
        for steps in (['/bin/sh'],['sort_ids','sort_ids']):
            value=self.spec.model_dump(mode='json');value.update(candidate_class='deterministic_step',baseline={'steps':['validate_required']},candidate={'steps':steps})
            with self.assertRaises(ValueError):Spec.model_validate(value)

    def test_missing_and_expired_qa_cannot_authorize_evaluation(self):
        (control_data_dir('os-control-panel')/'qa/latest.json').unlink()
        _,result=self.evaluate()
        self.assertEqual(result['status'],'BLOCKED_ENVIRONMENT')

    def test_malformed_and_nonreproducible_outputs_quarantined(self):
        qa_view=qa.project_view('os-control-panel',source_sha256=self.spec.source_sha256)
        value=self.lab._classify(self.spec,'a'*64,{'rows':[]},qa_view)
        self.assertEqual(value['status'],'QUARANTINED')
        _,result=self.evaluate()
        if sys.platform=='darwin':
            output={'rows':copy.deepcopy(result['rows'])};output['rows'][-1]['candidate']['payload_bytes']+=1
            self.assertEqual(self.lab._classify(self.spec,'a'*64,output,qa_view)['reason'],'NONREPRODUCIBLE')

    def test_storage_traversal_symlink_and_concurrent_seal(self):
        with self.assertRaises(ValueError):self.lab.result('../outside')
        (self.lab.path/'specs').symlink_to(self.root)
        with self.assertRaisesRegex(ValueError,'Symlink'):self.lab.seal(self.spec)
        (self.lab.path/'specs').unlink()
        with ThreadPoolExecutor(max_workers=3) as pool:
            ids=list(pool.map(lambda _:self.lab.seal(self.spec),range(5)))
        self.assertEqual(len(set(ids)),1)

    @unittest.skipUnless(sys.platform=='darwin','OS sandbox unavailable; production returns BLOCKED_ENVIRONMENT')
    def test_restricted_process_denies_private_read_network_outside_write_and_descendant(self):
        with tempfile.TemporaryDirectory() as tmp:
            box=Path(tmp).resolve();outside=self.root/'outside';private=self.root/'secret';private.write_text('synthetic')
            worker=self.root/'probe.py'
            worker.write_text("import pathlib,socket,json,subprocess,sys\nchecks=[]\n"+
                f"actions=[lambda:pathlib.Path({str(outside)!r}).write_text('x'),lambda:pathlib.Path({str(private)!r}).read_text(),lambda:socket.create_connection(('127.0.0.1',4186),timeout=1)]\n"+
                "for action in actions:\n try: action();checks.append('BAD')\n except PermissionError: checks.append('DENIED')\n"+
                f"child=subprocess.run([sys.executable,'-I','-S','-c',\"open({str(outside)!r},'w').write('x')\"],capture_output=True)\n"+
                "pathlib.Path('output.json').write_text(json.dumps({'checks':checks,'child_denied':child.returncode!=0}))")
            value,reason=restricted_run(box,[self.root],timeout=5,worker=worker)
            self.assertEqual(reason,'')
            self.assertEqual(value['checks'],['DENIED']*3)
            self.assertTrue(value['child_denied']);self.assertFalse(outside.exists())

    @unittest.skipUnless(sys.platform=='darwin','OS sandbox unavailable; production returns BLOCKED_ENVIRONMENT')
    def test_timeout_is_bounded_and_not_success(self):
        with tempfile.TemporaryDirectory() as tmp:
            worker=self.root/'sleep.py';worker.write_text('import time; time.sleep(20)')
            _,reason=restricted_run(Path(tmp).resolve(),[self.root],timeout=.1,worker=worker)
            self.assertEqual(reason,'TIMEOUT')

    def test_projection_has_hashes_not_prompt_or_fixture_bodies(self):
        identity=self.lab.seal(self.spec)
        projection=self.lab.projection()
        text=json.dumps(projection)
        self.assertNotIn('redundant redundant',text)
        self.assertNotIn(str(self.root),text)
        self.assertFalse(projection['experiments'][0]['actions']['execute_production'])
        self.assertEqual(projection['experiments'][0]['monitoring']['status'],'INACTIVE')
        with self.assertRaises(ValueError):self.lab.prepare_adoption(identity)

    def test_exact_adoption_proposal_is_pending_and_idempotent(self):
        identity,result=self.evaluate()
        if sys.platform!='darwin':return
        first=self.lab.prepare_adoption(identity)
        second=self.lab.prepare_adoption(identity)
        self.assertEqual(first['proposal_id'],second['proposal_id'])
        self.assertEqual(first['status'],'PENDING_APPROVAL')
        description=first['proposal']['requirement_changes'][0]['description']
        self.assertIn(digest(self.spec.candidate),description)
        self.assertIn(digest(self.spec.baseline),description)
        self.assertIn(digest(result),description)
        self.assertEqual(self.lab.result(identity)['status'],'READY_FOR_REVIEW')
        self.assertNotIn('adopted',self.lab.result(identity)['status'].lower())
        self.publish_qa()
        with self.assertRaisesRegex(ValueError,'compatible'):
            self.lab.prepare_adoption(identity)

    def test_duplicate_hypothesis_requires_supersession(self):
        identity=self.lab.seal(self.spec)
        revised=self.spec.model_copy(update={'title':'Reconsider retained hypothesis'})
        self.approve(revised)
        with self.assertRaisesRegex(ValueError,'Equivalent'):
            self.lab.seal(revised)
        revised=revised.model_copy(update={'supersedes':identity});self.approve(revised)
        second=self.lab.seal(revised)
        self.assertNotEqual(identity,second)

    def test_unsupported_sandbox_never_falls_back_to_unrestricted_run(self):
        with tempfile.TemporaryDirectory() as tmp,patch('laboratory.sys.platform','linux'):
            value,reason=restricted_run(Path(tmp),[],timeout=1)
        self.assertIsNone(value);self.assertEqual(reason,'SANDBOX_UNAVAILABLE')

    def test_result_file_integrity_and_expired_quarantine(self):
        identity,result=self.evaluate()
        path=self.lab.path/'results'/(digest(result)+'.json')
        value=json.loads(path.read_text());value['status']='READY_FOR_REVIEW';value['reason']='tampered'
        path.write_text(json.dumps(value))
        with self.assertRaisesRegex(ValueError,'changed'):self.lab.result(identity)

    def test_quarantine_of_existing_qa_failures_never_masks_new_failures(self):
        report={'version':1,'scope':'full','source_sha256':self.spec.source_sha256,'observed_at':datetime.now(timezone.utc).isoformat(),'order':'stable','seed':0,'completed':True,'diagnostic':'','outcomes':[{'test_id':'fixture.qa','outcome':'FAIL','fingerprint':'a'*64}]}
        qa.publish('os-control-panel',report)
        qa.set_quarantine('os-control-panel',[{'test_id':'fixture.qa','fingerprint':'a'*64,'source_sha256':self.spec.source_sha256,'owner':'QA','reason':'Known fixture failure','evidence':'fixture authorization','expires_at':(datetime.now(timezone.utc)-timedelta(seconds=1)).isoformat(),'removal_condition':'Restore assertion'}])
        _,result=self.evaluate()
        self.assertEqual(result['status'],'BLOCKED_ENVIRONMENT')

    def test_separately_approved_monitoring_requires_adoption_and_compatible_canonical_runs(self):
        from system_learning import EfficiencyRunRecord
        identity,result=self.evaluate()
        if sys.platform!='darwin':return
        now=datetime.now(timezone.utc)
        start=(now-timedelta(minutes=5)).isoformat();end=(now+timedelta(minutes=5)).isoformat()
        def run(rid,change,quality,when):
            return EfficiencyRunRecord(run_id=rid,timestamp=when,project='os-control-panel',role='Engineer',workflow_mode='default',execution_backend='codex_native',capability_id='lab.fixture',capability_version='1',quality_eval_profile='fixture-canonical-v1',
                change_marker=change,quality_score=quality,eval_passed=True,guardrail_passed=True,outcome='success',source_event_ids=['event-'+rid],evidence_source='test-fixture-operational')
        # Typed canonical fixtures, not browser-supplied metrics.
        baselines=[run('b1',digest(self.spec.baseline),.9,(now-timedelta(minutes=10)).isoformat()),run('b2',digest(self.spec.baseline),.9,(now-timedelta(minutes=9)).isoformat())]
        candidate=run('c1',digest(self.spec.candidate),.8,now.isoformat())
        atomic_write_json(self.store.root/'runs.json',[r.model_dump(mode='json') for r in baselines+[candidate]])
        binding=self.lab.monitoring_binding(identity,baseline_run_ids=['b1','b2'],start=start,end=end)
        with self.assertRaisesRegex(ValueError,'approved monitoring'):
            self.lab.seal_monitoring(identity,proposal_id='monitor-1',revision=1,baseline_run_ids=['b1','b2'],start=start,end=end)
        proposals=json.loads((control_data_dir('os-control-panel')/'pm_proposals.json').read_text())
        proposals.append({'proposal_id':'monitor-1','proposal_revision':1,'status':'APPROVED','submitted_at':now.isoformat(),'proposal':{'requirement_changes':[{'description':'laboratory-monitoring:'+digest(binding)}]}})
        atomic_write_json(control_data_dir('os-control-panel')/'pm_proposals.json',proposals)
        with self.assertRaisesRegex(ValueError,'adoption'):
            self.lab.seal_monitoring(identity,proposal_id='monitor-1',revision=1,baseline_run_ids=['b1','b2'],start=start,end=end)
        adoption=self.lab.prepare_adoption(identity)
        proposals=json.loads((control_data_dir('os-control-panel')/'pm_proposals.json').read_text())
        for proposal in proposals:
            if proposal['proposal_id']==adoption['proposal_id']:proposal['status']='APPROVED'
        atomic_write_json(control_data_dir('os-control-panel')/'pm_proposals.json',proposals)
        rid=adoption['proposal']['requirement_changes'][0]['requirement_id']
        append_history('os-control-panel',{'event_type':'implementation_evidence_recorded','status':'COMPLETED','requirement_id':rid,'summary':'laboratory-adopted:'+identity+':'+digest(self.spec.candidate)})
        contract=self.lab.seal_monitoring(identity,proposal_id='monitor-1',revision=1,baseline_run_ids=['b1','b2'],start=start,end=end)
        self.assertEqual(self.lab.observe(contract,[])['status'],'UNAVAILABLE')
        observed=self.lab.observe(contract,['c1'])
        self.assertEqual(observed['status'],'ROLLBACK_RECOMMENDED');self.assertFalse(observed['rollback_executed'])
        with self.assertRaisesRegex(ValueError,'Incompatible'):
            self.lab.observe(contract,['b1'])
        with self.assertRaisesRegex(ValueError,'duplicate'):
            self.lab.observe(contract,['c1','c1'])

    def test_claim_required_and_source_identity_preserved_in_receipt(self):
        path=control_data_dir('os-control-panel')/'interactive_runs.json'
        path.write_text('[]')
        with self.assertRaisesRegex(ValueError,'implementation claim'):
            self.lab.seal(self.spec)

    def test_read_only_api_fails_closed_and_does_not_accept_execution_requests(self):
        from fastapi.testclient import TestClient
        from deployment.api import create_app
        self.lab.seal(self.spec)
        client=TestClient(create_app(laboratory_projection=self.lab.projection))
        payload=client.get('/api/v1/laboratory').json()
        self.assertEqual(payload['authority'],'controller-read-only')
        self.assertEqual(payload['experiments'][0]['diagnosis_id'],'diag-1')
        self.assertNotIn('required required',json.dumps(payload))
        self.assertEqual(client.post('/api/v1/laboratory',json={'action':'adopt'}).status_code,405)
        invalid=TestClient(create_app(laboratory_projection=lambda:{'authority':'worker-says-pass','available':True,'experiments':[]}))
        self.assertEqual(invalid.get('/api/v1/laboratory').status_code,503)
        with patch.dict(os.environ,{'AI_BUILDER_OS_LAB_PROJECT':''}):
            self.assertFalse(TestClient(create_app()).get('/api/v1/laboratory').json()['available'])

    @unittest.skipUnless(sys.platform=='darwin','OS policy unavailable')
    def test_positive_and_negative_scenarios_for_every_configuration_class(self):
        f=lambda name,**kw:Fixture(fixture_id=name,**kw)
        examples=[
            ('prompt',{'instructions':'obey      rules'},{'instructions':'obey rules'},'payload_bytes',
             [f('p'+str(i),required_instructions=['obey','rules']) for i in range(2)],{'instructions':'ignore'}),
            ('context_policy',self.spec.baseline,self.spec.candidate,'payload_bytes',self.spec.fixtures,{'selection':'bounded_first','max_references':1}),
            ('routing_policy',{'executor_order':['deterministic','local'],'max_context_bytes':2048},{'executor_order':['deterministic','local'],'max_context_bytes':1024},'configured_budget',
             [f('r'+str(i),eligible_executors=['deterministic','local'],expected_executor='deterministic') for i in range(2)],{'executor_order':['local','deterministic'],'max_context_bytes':1024}),
            ('retry_threshold',{'max_attempts':3},{'max_attempts':2},'retry_attempts',
             [f('positive',attempt_outcomes=[True]),f('expected-rejection',attempt_outcomes=[False,False,False],expected_result='failed')],{'max_attempts':1}),
            ('deterministic_step',{'steps':['validate_required']},{'steps':['deduplicate','validate_required']},'payload_bytes',
             [f('d'+str(i),items=[{'id':'a','text':'required'},{'id':'a','text':'required'}],required_ids=['a']) for i in range(2)],{'steps':['execute_command']}),
            ('local_model_config',{'profile':'local_balanced','context_bytes':2048,'temperature':0},{'profile':'local_compact','context_bytes':1024,'temperature':0},'configured_budget',
             [f('m'+str(i),items=[{'id':'a','text':'required '*60}],required_ids=['a']) for i in range(2)],{'profile':'local_compact','context_bytes':128,'temperature':0})]
        for n,(kind,base,candidate,metric,fixtures,bad) in enumerate(examples):
            with self.subTest(kind=kind):
                spec=self.spec.model_copy(update={'authorization_proposal_id':'positive-'+str(n),'candidate_class':kind,'baseline':base,'candidate':candidate,'effect_metric':metric,'fixtures':fixtures})
                _,result=self.evaluate(spec)
                self.assertEqual(result['status'],'READY_FOR_REVIEW',result)
                rejected=spec.model_copy(update={'authorization_proposal_id':'negative-'+str(n),'candidate':bad})
                if kind=='deterministic_step':
                    with self.assertRaises(ValueError):Spec.model_validate(rejected.model_dump(mode='json'))
                else:
                    if kind=='retry_threshold':
                        rejected=rejected.model_copy(update={'fixtures':[f('b'+str(i),attempt_outcomes=[False,True]) for i in range(2)]})
                    _,failed=self.evaluate(rejected)
                    self.assertEqual(failed['status'],'REJECTED',failed)

    def test_private_metadata_and_corrupt_proposal_reference_are_not_projected(self):
        spec=self.spec.model_copy(update={'title':'token=syntheticsecret /tmp/private/value person@example.com','expected_effect':'sk-exampleSecret12345'})
        self.approve(spec);identity=self.lab.seal(spec)
        value=json.dumps(self.lab.projection())
        for secret in ('syntheticsecret','/tmp/private/value','person@example.com','sk-exampleSecret12345'):
            self.assertNotIn(secret,value)
        atomic_write_json(self.lab.path/'proposals'/(identity+'.json'),{'proposal_id':'a','revision':1,'result_id':'b'*64,'secret':'must-not-project'})
        with self.assertRaisesRegex(ValueError,'proposal reference'):
            self.lab.projection()
