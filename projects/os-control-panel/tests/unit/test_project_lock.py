from __future__ import annotations

import multiprocessing
import os
import tempfile
import threading
import unittest
from pathlib import Path
from unittest.mock import patch

import control_plane.storage as storage
from tools.project_registry import ProjectLocation, register_project


def _acquire_project_lock_in_child(
    project_name: str,
    started: multiprocessing.synchronize.Event,
    acquired: multiprocessing.synchronize.Event,
) -> None:
    started.set()
    with storage.project_lock(project_name):
        acquired.set()


class ProjectLockTests(unittest.TestCase):
    def setUp(self) -> None:
        self.temporary = tempfile.TemporaryDirectory()
        self.root = Path(self.temporary.name)
        self.environment_patch = patch.dict(
            os.environ,
            {
                "AI_BUILDER_OS_PROJECT_REGISTRY": str(self.root / "registry.json"),
                "AI_BUILDER_OS_RUNTIME_ROOT": str(self.root / "runtime"),
            },
            clear=False,
        )
        self.environment_patch.start()
        for name in ("alpha", "beta"):
            project_root = self.root / "projects" / name
            product_root = project_root / "product"
            product_root.mkdir(parents=True)
            (product_root / "requirements.md").write_text(
                "# Product Requirements\n\n## Active Requirements\n\n"
                "Add active requirements here.\n\n---\n\n"
                "## Backlog (Not yet prioritised)\n\n"
                "Add backlog requirements here.\n",
                encoding="utf-8",
            )
            (product_root / "tasks.md").write_text("# Tasks\n", encoding="utf-8")
            (project_root / "memory.md").write_text("# Memory\n", encoding="utf-8")
            register_project(
                ProjectLocation(
                    project_id=f"project-lock-{name}",
                    name=name,
                    display_name=name.title(),
                    mode="attached_repository",
                    workspace_path=project_root,
                    visibility="private",
                    ownership="self",
                    repository=f"owner/{name}",
                )
            )
        self.repo_patch = patch.object(storage, "REPO_ROOT", self.root)
        self.repo_patch.start()
        storage._reset_process_project_locks()

    def tearDown(self) -> None:
        storage._reset_process_project_locks()
        self.repo_patch.stop()
        self.environment_patch.stop()
        self.temporary.cleanup()

    def test_same_thread_nesting_acquires_file_lock_once(self) -> None:
        real_flock = storage.fcntl.flock
        calls: list[int] = []

        def observed_flock(descriptor: int, operation: int) -> None:
            calls.append(operation)
            real_flock(descriptor, operation)

        with patch.object(storage.fcntl, "flock", side_effect=observed_flock):
            with storage.project_lock("alpha"):
                with storage.project_lock("alpha"):
                    with storage.project_lock("alpha"):
                        pass

        self.assertEqual(calls, [storage.fcntl.LOCK_EX, storage.fcntl.LOCK_UN])

    def test_same_project_threads_serialize_until_outermost_release(self) -> None:
        started = threading.Event()
        acquired = threading.Event()

        def contender() -> None:
            started.set()
            with storage.project_lock("alpha"):
                acquired.set()

        thread = threading.Thread(target=contender, daemon=True)
        with storage.project_lock("alpha"):
            thread.start()
            self.assertTrue(started.wait(2), "contending thread did not start")
            self.assertFalse(
                acquired.wait(0.2),
                "same-project thread acquired before the outer transaction released",
            )

        self.assertTrue(acquired.wait(2), "contending thread did not acquire after release")
        thread.join(2)
        self.assertFalse(thread.is_alive())

    def test_different_projects_remain_independent(self) -> None:
        acquired = threading.Event()

        def contender() -> None:
            with storage.project_lock("beta"):
                acquired.set()

        thread = threading.Thread(target=contender, daemon=True)
        with storage.project_lock("alpha"):
            thread.start()
            self.assertTrue(
                acquired.wait(2),
                "an unrelated project was blocked by another project's transaction",
            )

        thread.join(2)
        self.assertFalse(thread.is_alive())

    def test_exception_releases_all_ownership_for_later_acquisition(self) -> None:
        with self.assertRaisesRegex(RuntimeError, "injected"):
            with storage.project_lock("alpha"):
                with storage.project_lock("alpha"):
                    raise RuntimeError("injected")

        acquired = threading.Event()

        def contender() -> None:
            with storage.project_lock("alpha"):
                acquired.set()

        thread = threading.Thread(target=contender, daemon=True)
        thread.start()
        self.assertTrue(acquired.wait(2), "lock ownership leaked after an exception")
        thread.join(2)
        self.assertFalse(thread.is_alive())

    @unittest.skipUnless(hasattr(os, "fork"), "requires fork and fcntl semantics")
    def test_forked_process_reacquires_real_file_lock(self) -> None:
        context = multiprocessing.get_context("fork")
        started = context.Event()
        acquired = context.Event()
        process = context.Process(
            target=_acquire_project_lock_in_child,
            args=("alpha", started, acquired),
        )

        with storage.project_lock("alpha"):
            process.start()
            self.assertTrue(started.wait(3), "child process did not start")
            self.assertFalse(
                acquired.wait(0.2),
                "child reused inherited ownership instead of waiting on flock",
            )

        try:
            self.assertTrue(acquired.wait(3), "child did not acquire after parent release")
            process.join(3)
            self.assertEqual(process.exitcode, 0)
        finally:
            if process.is_alive():
                process.terminate()
                process.join(3)


if __name__ == "__main__":
    unittest.main()
