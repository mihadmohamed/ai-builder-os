from __future__ import annotations

from concurrent.futures import ThreadPoolExecutor
from dataclasses import replace
from datetime import datetime, timedelta, timezone
import inspect
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import time
import unittest
from unittest.mock import patch

import workspace
from control_plane import WorkflowController
from control_plane.storage import control_data_dir, load_json
from tools.project_registry import ProjectLocation, register_project
from worker_contract import (CONTRACT_VERSION, WorkerContractError, check_contract,
                             source_fingerprint, validate_update_contract, verify_source)

PROJECT = Path(__file__).resolve().parents[2]
TOOLS = PROJECT / 'tools'
if str(TOOLS) not in sys.path:
    sys.path.insert(0, str(TOOLS))
import execution_supervisor as supervisor
import run_requirement_implementation as worker


class WorkerContractTests(unittest.TestCase):
    def test_real_entrypoint_contract_in_clean_process(self):
        result = subprocess.run([sys.executable, str(TOOLS / 'run_requirement_implementation.py'), '--check-contract'],
                                capture_output=True, text=True, timeout=20)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertTrue(json.loads(result.stdout)['compatible'])

    def test_exact_unexpected_keyword_regression_is_rejected_before_launch(self):
        def legacy_update(run_id, *, status=None):
            pass
        with self.assertRaises(WorkerContractError):
            validate_update_contract(legacy_update, workspace.ImplementationRun)
        fixture = json.loads((PROJECT / 'tests/fixtures/r139/startup-contract-regression.json').read_text())
        self.assertEqual(fixture['source_run_id'], 'e61eab75-e065-429e-9f9d-99ddd75b60e5')
        with self.assertRaises(TypeError):
            inspect.signature(legacy_update).bind('fixture', **{fixture['unexpected_keyword']: 'gpt-fixture'})

    def test_added_or_removed_producer_fields_fail_closed(self):
        for producer in ['update_implementation_run("r", unexpected_field="x")', 'pass']:
            with self.subTest(producer=producer), self.assertRaises(WorkerContractError):
                validate_update_contract(workspace.update_implementation_run, workspace.ImplementationRun, producer=producer)

    def test_new_required_consumer_field_is_detected(self):
        def changed(*args, **kwargs):
            pass
        original = inspect.signature(workspace.update_implementation_run)
        required = inspect.Parameter('new_required_field', inspect.Parameter.KEYWORD_ONLY)
        changed.__signature__ = original.replace(parameters=[*original.parameters.values(), required])
        with self.assertRaises(WorkerContractError):
            validate_update_contract(changed, workspace.ImplementationRun)

    def test_source_mismatch_and_missing_source_fail_closed(self):
        for expected in ['', '0' * 64]:
            with self.assertRaises(WorkerContractError):
                verify_source(expected)
        verify_source(source_fingerprint())

    def test_stale_supervisor_never_scans_or_launches(self):
        with patch.object(supervisor, 'PROCESS_SOURCE_SHA256', '0' * 64), \
             patch.object(supervisor, '_record_event') as record, \
             patch.object(supervisor, 'list_implementation_runs') as runs:
            self.assertEqual(supervisor.supervise_once(), 0)
            runs.assert_not_called()
            self.assertEqual(record.call_args.args[0], 'supervisor_reload_required')


class WorkerStartupTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.project = self.root / 'project'
        product = self.project / 'product'
        product.mkdir(parents=True)
        (product / 'requirements.md').write_text('# Product Requirements\n\n## Active Requirements\n\n### R1 — Harmless fixture\n\nStatus: IN_PROGRESS\nPriority: HIGH\nEffort: S\nDescription:\nValidate a harmless fixture.\n\n---\n\n## Backlog (Not yet prioritised)\n\n## Rules\nOne active requirement.\n')
        (product / 'tasks.md').write_text('# Tasks\n\n## Task 1: Harmless validation\n\nType: Validation Task\nStatus: TODO\nRequirement: R1\n\nGoal:\nValidate a harmless fixture.\n')
        (self.project / 'memory.md').write_text('# Memory\n')
        env = patch.dict(os.environ, {
            'AI_BUILDER_OS_RUNTIME_ROOT': str(self.root / 'runtime'),
            'AI_BUILDER_OS_PROJECT_REGISTRY': str(self.root / 'registry.json'),
        })
        env.start()
        self.addCleanup(env.stop)
        register_project(ProjectLocation(project_id='r139-fixture', name='demo', display_name='Demo',
                                         mode='attached_repository', workspace_path=self.project,
                                         ownership='self', visibility='private', repository='fixture/demo'))
        self.controller = WorkflowController()
        self.request = self.controller.create_codex_work_request(
            'demo', 'Harmless fixture', requested_by='test', source='unit', requirement_id='R1',
            request_kind='implementation', payload={'task_numbers': [1]},
        )
        self.controller.claim_codex_work_request('demo', self.request.request_id, actor='test')
        # Only defer spawning during unit fixture construction. E2E uses real Popen later.
        with patch.object(workspace, 'launch_scheduled_implementation',
                          side_effect=lambda rid: next(x for x in workspace.list_implementation_runs('demo') if x.run_id == rid)):
            raw = self.controller.register_managed_implementation_handoff('demo', self.request.request_id, actor='test')
        self.run_id = raw['run_id']
        self.attempt_id = raw['attempt_id']

    def current(self):
        return next(x for x in workspace.list_implementation_runs('demo') if x.run_id == self.run_id)

    def failure(self, code='WORKER_SOURCE_INCOMPATIBLE', stage='source_check', source='0' * 64):
        return workspace.record_worker_startup_failure(self.run_id, self.attempt_id, stage=stage, code=code,
                                                       source_sha256=source)

    def test_real_updater_persists_model_metadata(self):
        run = workspace.update_implementation_run(self.run_id, managed_model='gpt-fixture',
                                                   managed_model_selection_reason='catalog_default')
        self.assertEqual(run.managed_model, 'gpt-fixture')
        self.assertEqual(self.current().managed_model_selection_reason, 'catalog_default')
        self.assertTrue(check_contract()['compatible'])

    def test_specific_cause_survives_reconciliation(self):
        run = self.failure()
        workspace.reconcile_implementation_runs('demo')
        self.controller.reconcile_managed_implementation_terminals('demo')
        self.assertEqual(self.current().safe_code, run.safe_code)
        self.assertEqual(self.current().startup_evidence['stage'], 'source_check')
        self.assertNotIn('/Users/', json.dumps(self.current().startup_evidence))
        self.assertEqual(self.current().status, workspace.WORKER_INFRASTRUCTURE_FAILURE)

    def test_only_one_concurrent_compatible_source_recovery(self):
        self.failure()
        with ThreadPoolExecutor(max_workers=6) as pool:
            results = list(pool.map(lambda _: workspace.recover_compatible_worker_startup(self.run_id), range(12)))
        self.assertEqual(sum(result is not None for result in results), 1)
        self.assertEqual(self.current().status, workspace.WAITING_FOR_EXECUTOR)
        self.assertEqual(self.current().startup_evidence['retry_count'], 1)
        with ThreadPoolExecutor(max_workers=6) as pool:
            claimed = list(pool.map(lambda _: workspace.claim_waiting_implementation_resume(self.run_id), range(12)))
        self.assertEqual(sum(result is not None for result in claimed), 1)
        self.assertNotEqual(self.current().attempt_id, self.attempt_id)
        self.assertEqual(self.current().safe_code, '')
        self.assertNotIn('code', self.current().startup_evidence)
        workspace.reconcile_implementation_runs('demo')
        self.assertEqual(self.current().status, 'QUEUED')

    def test_unchanged_incompatibility_unknown_and_dispatch_never_auto_retry(self):
        self.failure(source=source_fingerprint())
        self.assertIsNone(workspace.recover_compatible_worker_startup(self.run_id))
        for code, stage in [('WORKER_STARTUP_UNKNOWN', 'model_metadata'), ('WORKER_STARTUP_TRANSIENT', 'dispatch')]:
            workspace.update_implementation_run(self.run_id, status='QUEUED')
            self.failure(code, stage)
            self.assertIsNone(workspace.recover_compatible_worker_startup(self.run_id))

    def test_live_bound_worker_is_never_recovered(self):
        workspace.update_implementation_run(self.run_id, worker_pid=os.getpid())
        workspace.record_worker_startup_failure(
            self.run_id, self.attempt_id, stage='binding', code='WORKER_STARTUP_TRANSIENT',
            source_sha256=source_fingerprint(), worker_pid=os.getpid(),
        )
        self.assertIsNone(workspace.recover_compatible_worker_startup(self.run_id))

    def test_untrusted_source_diagnostic_does_not_leak_paths_or_secrets(self):
        self.failure(source='/private/user token=secret')
        evidence = self.current().startup_evidence
        self.assertEqual(evidence['source_sha256'], '')
        self.assertIsNone(workspace.recover_compatible_worker_startup(self.run_id))

    def test_startup_failure_routes_to_specific_inspection(self):
        self.failure()
        decision = self.controller.next_action('demo')
        self.assertEqual(decision.context['safe_code'], 'WORKER_SOURCE_INCOMPATIBLE')
        self.assertIn('paused', decision.why)

    def test_stale_attempt_cannot_overwrite_failure(self):
        with self.assertRaises(RuntimeError):
            workspace.record_worker_startup_failure(self.run_id, 'wrong', stage='binding',
                                                    code='WORKER_STARTUP_UNKNOWN', source_sha256=source_fingerprint())
        self.assertEqual(self.current().status, 'QUEUED')

    def test_terminal_queue_and_changed_canonical_source_block_recovery(self):
        self.failure()
        self.controller.resolve_codex_work_request('demo', self.request.request_id, actor='test',
                                                   status='CANCELLED', summary='Fixture cancelled')
        self.assertIsNone(workspace.recover_compatible_worker_startup(self.run_id))

    def test_changed_requirement_blocks_recovery(self):
        self.failure()
        path = self.project / 'product/requirements.md'
        path.write_text(path.read_text().replace('Validate a harmless fixture.', 'Changed scope.'))
        self.assertIsNone(workspace.recover_compatible_worker_startup(self.run_id))

    def test_retry_exhaustion_and_existing_output_block_recovery(self):
        self.failure()
        output = Path(self.current().output_path)
        output.parent.mkdir(parents=True, exist_ok=True)
        output.write_text('unmatched output')
        self.assertIsNone(workspace.recover_compatible_worker_startup(self.run_id))
        output.unlink()
        self.assertIsNotNone(workspace.recover_compatible_worker_startup(self.run_id))
        workspace.update_implementation_run(self.run_id, status='QUEUED')
        self.failure()
        self.assertIsNone(workspace.recover_compatible_worker_startup(self.run_id))

    def test_post_bind_exception_uses_real_failure_sink_and_hides_exception_text(self):
        workspace.update_implementation_run(self.run_id, launch_state='LAUNCHING')
        client = type('BrokenClient', (), {'availability': lambda _: (_ for _ in ()).throw(TypeError('secret /private/path token=do-not-store'))})()
        argv = ['worker', '--run-id', self.run_id, '--project-name', 'demo', '--requirement-id', 'R1', '--attempt-id', self.attempt_id]
        with patch.object(sys, 'argv', argv), patch.dict(os.environ, {'AI_BUILDER_OS_WORKER_SOURCE_SHA256': source_fingerprint()}), \
             patch.object(worker, 'CodexAppServerClient', return_value=client):
            self.assertEqual(worker.main(), 1)
        run = self.current()
        self.assertEqual(run.safe_code, 'WORKER_STARTUP_UNKNOWN')
        self.assertEqual(run.startup_evidence['stage'], 'availability')
        for forbidden in ['secret', '/private/path', 'do-not-store']:
            self.assertNotIn(forbidden, json.dumps(workspace._load_implementation_runs('demo')))

    def test_failure_after_fresh_claim_suspends_authority_before_recovery(self):
        from types import SimpleNamespace
        from executor_continuity import CodexAvailability, CodexModelSelection
        workspace.update_implementation_run(self.run_id, launch_state='LAUNCHING')
        client = SimpleNamespace(
            availability=lambda: CodexAvailability(available=True, observed_at=datetime.now(timezone.utc).isoformat()),
            managed_model_selection=lambda: CodexModelSelection('', 'gpt-fixture', 'catalog_default'),
        )
        argv = ['worker', '--run-id', self.run_id, '--project-name', 'demo', '--requirement-id', 'R1', '--attempt-id', self.attempt_id]
        with patch.object(sys, 'argv', argv), patch.dict(os.environ, {'AI_BUILDER_OS_WORKER_SOURCE_SHA256': source_fingerprint()}), \
             patch.object(worker, 'CodexAppServerClient', return_value=client), \
             patch.object(worker, 'build_requirement_implementation_prompt', side_effect=OSError('private diagnostic')):
            self.assertEqual(worker.main(), 1)
        run = self.current()
        self.assertEqual(run.startup_evidence['stage'], 'prompt_setup')
        self.assertEqual(run.safe_code, 'WORKER_STARTUP_TRANSIENT')
        authority = load_json(control_data_dir('demo') / 'interactive_runs.json', [])
        self.assertEqual(len(authority), 1)
        self.assertEqual(authority[0]['status'], 'SUSPENDED')
        self.assertNotIn('lease_token', authority[0])
        self.assertIsNone(workspace.recover_compatible_worker_startup(self.run_id))
        with patch.object(workspace, '_worker_process_alive', return_value=False):
            recovered = workspace.recover_compatible_worker_startup(self.run_id)
        self.assertIsNotNone(recovered)
        self.assertEqual(recovered.startup_evidence['retry_count'], 1)

    def wait_for(self, status):
        deadline = time.monotonic() + 20
        while time.monotonic() < deadline:
            run = self.current()
            if run.status == status:
                if run.worker_pid:
                    try:
                        os.waitpid(run.worker_pid, os.WNOHANG)
                    except ChildProcessError:
                        pass
                return run
            time.sleep(.05)
        self.fail(f'Worker did not reach {status}: {self.current().status}')

    def test_real_process_wait_refresh_resume_claim_and_harmless_completion(self):
        self.real_process_flow()

    def test_real_process_compatible_startup_recovery_acquires_one_fresh_claim(self):
        self.real_process_flow(recover_startup=True)

    def real_process_flow(self, *, recover_startup=False):
        # External account/model calls alone are fixtures. Binding, updater,
        # scheduler, process execution, claims and terminal reconciliation are real.
        cli = self.project / 'fixture-codex'
        report = {'summary': 'Harmless local fixture completed.', 'files_changed': [],
                  'tests': ['Local process fixture passed.'], 'completed_task_numbers': [1]}
        cli.write_text(f'#!{sys.executable}\nimport sys,json\nfrom pathlib import Path\n'
                       f'Path(sys.argv[sys.argv.index("-o")+1]).write_text({json.dumps(json.dumps(report))})\n'
                       'print(json.dumps({"type":"turn.completed","usage":{"input_tokens":0,"output_tokens":0}}))\n')
        cli.chmod(0o700)
        harness = self.project / 'run_requirement_implementation.py'
        harness.write_text(f'''import sys
from pathlib import Path
sys.path.insert(0, {str(TOOLS)!r})
import run_requirement_implementation as worker
from executor_continuity import CodexAvailability,CodexModelSelection
from datetime import datetime,timezone,timedelta
from tools.project_registry import resolve_project
class FixtureClient:
    def availability(self):
        return CodexAvailability(available=(resolve_project("demo").workspace_path / "available").exists(), observed_at=datetime.now(timezone.utc).isoformat())
    def managed_model_selection(self):
        return CodexModelSelection("", "gpt-fixture", "catalog_default")
worker.CodexAppServerClient = FixtureClient
worker._resolve_codex_executable = lambda: Path({str(cli)!r})
raise SystemExit(worker.main())
''')
        command = lambda rid, project, requirement, attempt: [sys.executable, str(harness), '--run-id', rid,
                    '--project-name', project, '--requirement-id', requirement, '--attempt-id', attempt]
        children = []
        popen = subprocess.Popen
        def capture_child(*args, **kwargs):
            process = popen(*args, **kwargs)
            children.append(process)
            return process
        def reap_children():
            for process in children:
                try:
                    process.wait(timeout=5)
                except subprocess.TimeoutExpired:
                    process.kill()
                    process.wait(timeout=5)
        self.addCleanup(reap_children)
        with patch.object(workspace, '_implementation_command', side_effect=command), \
             patch.object(workspace.subprocess, 'Popen', side_effect=capture_child):
            if recover_startup:
                self.failure()
                self.assertEqual(supervisor.supervise_once(), 0)
            else:
                workspace.launch_scheduled_implementation(self.run_id)
            waiting = self.wait_for(workspace.WAITING_FOR_EXECUTOR)
            self.assertEqual(waiting.attempt_count, 0)
            (self.project / 'available').touch()
            # Advance only the synthetic fixture's due time, never real account limits.
            workspace.update_implementation_run(self.run_id, retry_after=(datetime.now(timezone.utc) - timedelta(seconds=1)).isoformat())
            from executor_continuity import CodexAvailability
            available = CodexAvailability(available=True, observed_at=datetime.now(timezone.utc).isoformat())
            with patch.object(workspace.CodexAppServerClient, 'availability', return_value=available):
                self.assertEqual(supervisor.supervise_once(), 1)
            finished = self.wait_for('COMPLETED')
        self.assertEqual(finished.attempt_count, 1)
        self.assertEqual(finished.managed_model, 'gpt-fixture')
        if recover_startup:
            self.assertEqual(finished.startup_evidence['retry_count'], 1)
        claims = [x for x in self.controller.history('demo', limit=100) if x.get('event_type') == 'implementation_claimed']
        evidence = [x for x in self.controller.history('demo', limit=100) if x.get('event_type') == 'implementation_evidence_recorded']
        self.assertEqual(len(claims), 1)
        self.assertEqual(len(evidence), 1)
        self.assertEqual(evidence[0]['status'], 'COMPLETED')
        self.assertEqual(workspace.load_requirement_document('demo').all_requirements[0].status, 'DONE')
        self.assertEqual(self.controller.next_action('demo').next_role, 'None')


if __name__ == '__main__':
    unittest.main()
