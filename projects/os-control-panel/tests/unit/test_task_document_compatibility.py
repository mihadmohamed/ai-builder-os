from __future__ import annotations
from dataclasses import asdict, replace
import importlib.util
from pathlib import Path
import re
import tempfile
import unittest
from types import SimpleNamespace
from unittest.mock import patch
import workspace

ROOT=Path(__file__).resolve().parents[4]

def block(number=1,status="DONE",kind=None,link=None,body="Goal:\nKeep old history.",newline="\n"):
    lines=[f"## Task {number}: Task {number}",""]
    if kind is not None:lines.append(f"Type: {kind}")
    lines.append(f"Status: {status}")
    if link is not None:lines.append(f"Requirement: {link}")
    return newline.join(lines+["",body.replace("\n",newline),""])

class TaskCompatibilityTests(unittest.TestCase):
    def test_legacy_and_modern_are_independent_and_unknown_not_invented(self):
        source="# Tasks\n\n"+block(body="Goal:\nOld.\n\nRequirements:\n- At least 20 emails")+"\n"+block(2,"TODO","Feature Task","R2")
        d=workspace._parse_task_document(source)
        self.assertEqual([t.number for t in d.tasks],[1,2])
        self.assertEqual(d.tasks[0].task_type,"")
        self.assertEqual(d.tasks[0].requirements,())
        self.assertIn("Requirements:\n- At least 20 emails",d.tasks[0].body)
        self.assertFalse(workspace.task_is_executable(d.tasks[0]))
        self.assertIn("missing_type",d.tasks[0].metadata_issues)
        self.assertEqual(workspace.render_task_document(d),source)
        self.assertNotIn("_source_raw",asdict(d.tasks[0]))

    def test_lf_crlf_and_no_final_newline_roundtrip(self):
        for nl in ("\n","\r\n"):
            for trailing in (True,False):
                source="# Tasks"+nl+nl+block(newline=nl)+nl+block(2,"DONE","Design Task","R1",newline=nl)
                if not trailing:source=source.rstrip("\r\n")
                self.assertEqual(workspace.render_task_document(workspace._parse_task_document(source)),source)

    def test_modern_change_preserves_legacy_slice(self):
        legacy=block()+"\n---\n\n"
        source="# Tasks\n\n"+legacy+block(2,"TODO","Feature Task","R2")
        d=workspace._parse_task_document(source)
        changed=workspace.TaskDocument(d.intro,(d.tasks[0],replace(d.tasks[1],status="DONE")))
        rendered=workspace.render_task_document(changed)
        self.assertTrue(rendered.startswith("# Tasks\n\n"+legacy))
        self.assertEqual(workspace._parse_task_document(rendered).tasks[1].status,"DONE")

    def test_active_missing_or_invalid_metadata_fails_closed(self):
        for source in [block(status="TODO",link="R1"),block(status="IN_PROGRESS",kind="Feature Task"),block(status="TODO",kind="Design Task",link="R1"),block(status="UNKNOWN"),block(status="TODO",kind="Feature Task",link="R1 garbage"),block(status="TODO",kind="Feature Task",link="R1,R1")]:
            with self.subTest(source=source),self.assertRaises(ValueError):workspace._parse_task_document(source)

    def test_whitespace_only_active_title_fails_closed(self):
        source=block(status="TODO",kind="Feature Task",link="R1")
        source=source.replace(source.splitlines()[0],"## Task 1:   ")
        with self.assertRaisesRegex(ValueError,"Task 1.*missing title"):
            workspace._parse_task_document(source)

    def test_duplicate_active_identity_and_metadata_rejected(self):
        for source in [block()+block(1,"TODO","Feature Task","R1"),block().replace("Status: DONE","Status: DONE\nStatus: TODO"),"## Task x: broken\n\nStatus: DONE\n", "## Task 1:\nStatus: DONE\n"]:
            with self.subTest(source=source),self.assertRaises(ValueError):workspace._parse_task_document(source)

    def test_terminal_duplicate_retained_with_explicit_diagnostic(self):
        source=block()+block()
        d=workspace._parse_task_document(source)
        self.assertEqual(len(d.tasks),2)
        self.assertTrue(all("duplicate_terminal_identity" in t.metadata_issues for t in d.tasks))
        self.assertTrue(all(not workspace.task_is_executable(t) for t in d.tasks))
        self.assertEqual(workspace.render_task_document(d),source)

    def test_task_zero_exception_is_not_extended(self):
        d=workspace._parse_task_document(block(0,"TODO",link="R0"))
        self.assertEqual(d.tasks[0].task_type,"Validation Task")
        self.assertFalse(d.tasks[0].task_type_explicit)
        with self.assertRaises(ValueError):workspace._parse_task_document(block(1,"TODO",link="R1"))

    def test_adjacent_headings_no_blank_separator(self):
        source="# Tasks\n\n## Task Rules\n\n- Keep tasks concrete.\n\n"+block()+block(2)
        d=workspace._parse_task_document(source)
        self.assertEqual([t.number for t in d.tasks],[1,2])
        self.assertNotIn("## Task 2",d.tasks[0].body)
        self.assertEqual(workspace.render_task_document(d),source)

    def test_real_parentmate_read_only_and_every_heading_retained(self):
        path=ROOT/"projects/parentmate/product/tasks.md"
        before=path.read_bytes();source=before.decode()
        d=workspace._parse_task_document(source)
        self.assertEqual([t.number for t in d.tasks],[int(n) for n in re.findall(r"^## Task (\d+):",source,re.M)])
        self.assertEqual(len(d.tasks),17)
        self.assertEqual(workspace.render_task_document(d).encode(),before)
        self.assertEqual(path.read_bytes(),before)

    def test_diagnostic_has_project_and_task(self):
        with tempfile.TemporaryDirectory() as tmp:
            path=Path(tmp)/"tasks.md";path.write_text(block(status="TODO"))
            with patch.object(workspace,"_tasks_path",return_value=path):
                with self.assertRaisesRegex(ValueError,"demo: Task 1"):
                    workspace.load_task_document("demo")

    def test_supervisor_isolates_invalid_project_and_never_launches_its_run(self):
        path=ROOT/"projects/os-control-panel/tools/execution_supervisor.py"
        spec=importlib.util.spec_from_file_location("r140_supervisor_test",path);module=importlib.util.module_from_spec(spec);spec.loader.exec_module(module)
        invalid=SimpleNamespace(project_name="bad",run_id="bad-run",status="QUEUED",launch_state="SCHEDULED")
        with patch.object(module,"verify_source"),patch.object(module,"check_contract"),patch.object(module.os,"waitpid",side_effect=ChildProcessError),patch.object(module.WorkflowController,"list_projects",return_value=["bad","good"]),patch.object(module.WorkflowController,"reconcile_expired_interactive_unavailability",return_value={}),patch.object(module.WorkflowController,"reconcile_managed_implementation_terminals",side_effect=lambda name: (_ for _ in ()).throw(ValueError("bad: Task 1 missing Type")) if name=="bad" else 0),patch.object(module,"list_implementation_runs",return_value=[invalid]),patch.object(module,"reconcile_implementation_runs") as reconcile,patch.object(module,"launch_scheduled_implementation") as launch,patch.object(module,"_record_event") as event:
            module.supervise_once()
            reconcile.assert_called_once_with("good");launch.assert_not_called()
            self.assertTrue(any(c.kwargs.get("project_name")=="bad" and c.args[0]=="terminal_reconciliation_failed" for c in event.call_args_list))

if __name__=="__main__":unittest.main()
