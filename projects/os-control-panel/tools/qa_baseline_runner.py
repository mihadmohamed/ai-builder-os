"""Run the broad unittest baseline in a disposable, credential-free subprocess."""
from __future__ import annotations
import argparse
import faulthandler
import hashlib
import json
import os
from pathlib import Path
import random
import re
import shutil
import signal
import subprocess
import sys
import tempfile
import traceback
import unittest
from datetime import datetime, timezone

PROJECT = Path(__file__).resolve().parents[1]
REPO = PROJECT.parents[1]
sys.path[:0] = [str(PROJECT / "src"), str(REPO)]
from control_plane.qa import source_digest, publish, validate_report


def flatten(suite):
    for item in suite:
        if isinstance(item, unittest.TestSuite):
            yield from flatten(item)
        else:
            yield item


class Result(unittest.TextTestResult):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.outcomes = []

    def startTest(self, test):
        self._environment = dict(os.environ)
        # Legacy helpers keep import-time runtime paths. Clear their disposable
        # stores in place between cases rather than changing those paths.
        sandbox = os.getenv("QA_BASELINE_SANDBOX")
        if sandbox:
            for path in (Path(sandbox) / "runtime", REPO / "private"):
                shutil.rmtree(path, ignore_errors=True)
        super().startTest(test)

    def stopTest(self, test):
        os.environ.clear(); os.environ.update(self._environment)
        super().stopTest(test)

    def record(self, test, outcome, err=None):
        fingerprint = ""
        if err:
            # Hash the exception and stable stack locations; persist no message or path.
            frames = [(Path(f.filename).name, f.name, f.lineno) for f in traceback.extract_tb(err[2])]
            message = re.sub(r"/[^\s'\"]+", "<path>", str(err[1]))
            fingerprint = hashlib.sha256(json.dumps([err[0].__name__, message, frames]).encode()).hexdigest()
        identity = test.id()
        if not re.fullmatch(r"[A-Za-z0-9_.:-]{1,300}", identity):
            identity = identity.split(" (")[0] + ":subtest:" + hashlib.sha256(identity.encode()).hexdigest()[:16]
        self.outcomes.append({"test_id": identity, "outcome": outcome, "fingerprint": fingerprint})

    def addSuccess(self, test):
        super().addSuccess(test); self.record(test, "PASS")
    def addSkip(self, test, reason):
        super().addSkip(test, reason); self.record(test, "SKIP")
    def addFailure(self, test, err):
        super().addFailure(test, err); self.record(test, "FAIL", err)
    def addError(self, test, err):
        super().addError(test, err); self.record(test, "ERROR", err)
    def addUnexpectedSuccess(self, test):
        super().addUnexpectedSuccess(test)
        self.record(test, "FAIL", (AssertionError, AssertionError("Unexpected success"), None))
    def addExpectedFailure(self, test, err):
        super().addExpectedFailure(test, err); self.record(test, "FAIL", err)
    def addSubTest(self, test, subtest, err):
        super().addSubTest(test, subtest, err)
        if err:
            self.record(subtest, "FAIL" if issubclass(err[0], test.failureException) else "ERROR", err)


def child(args):
    faulthandler.enable()
    faulthandler.dump_traceback_later(max(1, args.timeout - 5))
    suite = unittest.defaultTestLoader.discover(str(PROJECT / "tests" / "unit"), pattern=args.pattern)
    cases = sorted(flatten(suite), key=lambda t: t.id())
    if args.seed is not None:
        random.Random(args.seed).shuffle(cases)
    result = unittest.TextTestRunner(verbosity=1, resultclass=Result).run(unittest.TestSuite(cases))
    report = {"version": 1, "scope": "full" if args.pattern == "test_*.py" else "focused", "source_sha256": args.source, "observed_at": datetime.now(timezone.utc).isoformat(),
              "order": "shuffled" if args.seed is not None else "stable", "seed": args.seed or 0,
              "completed": result.testsRun == len(cases), "outcomes": result.outcomes, "diagnostic": ""}
    Path(args.output).write_text(json.dumps(report))
    return 0 if result.wasSuccessful() else 1


def run(*, timeout=180, seed=None, pattern="test_*.py"):
    source = source_digest(PROJECT)
    with tempfile.TemporaryDirectory(prefix="qa-baseline-") as tmp:
        root = Path(tmp)
        env = {key: value for key, value in os.environ.items() if key in ("PATH", "LANG", "LC_ALL", "SYSTEMROOT", "TMPDIR")}
        env.update({"HOME": str(root), "CODEX_HOME": str(root / "codex"), "PYTHONDONTWRITEBYTECODE": "1",
                    "AI_BUILDER_OS_HOME": str(root / "private"), "AI_BUILDER_OS_RUNTIME_ROOT": str(root / "runtime"),
                    "AI_BUILDER_OS_PROJECT_REGISTRY": str(root / "registry.json"), "QA_BASELINE_SANDBOX": str(root)})
        # Execute a complete disposable checkout: embedded identity and relative paths
        # remain real, while even legacy repository-local writes stay disposable.
        checkout = root / "checkout"
        shutil.copytree(REPO, checkout, ignore=shutil.ignore_patterns(
            ".git", ".venv", "node_modules", "__pycache__", "private", "data", ".env", ".env.*", "secrets.toml", "*.log"))
        for project in (checkout / "projects").iterdir():
            if project.is_dir():
                (project / "data").mkdir(exist_ok=True)
        (checkout / ".venv").symlink_to(Path(sys.prefix), target_is_directory=True)
        output = root / "result.json"
        command = [sys.executable, str(checkout / "projects/os-control-panel/tools/qa_baseline_runner.py"), "--child", "--output", str(output),
                   "--source", source, "--timeout", str(timeout), "--pattern", pattern]
        if seed is not None:
            command.extend(["--seed", str(seed)])
        process = subprocess.Popen(command, env=env, cwd=checkout, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True, start_new_session=True)
        diagnostic = ""
        try:
            stdout, stderr = process.communicate(timeout=timeout)
        except subprocess.TimeoutExpired:
            os.killpg(process.pid, signal.SIGKILL)
            stdout, stderr = process.communicate()
            diagnostic = "TIMEOUT"
        report = None
        if output.exists() and not diagnostic:
            try:
                candidate = json.loads(output.read_text())
                validate_report(candidate)
                if candidate["source_sha256"] != source:
                    raise ValueError("Child source mismatch")
                report = candidate
                failures = any(i["outcome"] in ("FAIL", "ERROR") for i in report["outcomes"])
                if process.returncode not in (0, 1) or (process.returncode == 1 and not failures):
                    report["completed"] = False
                    report["diagnostic"] = "CHILD_EXIT"
            except (ValueError, TypeError, KeyError, OSError):
                diagnostic = "INVALID_RESULT"
        if report is None:
            report = {"version": 1, "scope": "full" if pattern == "test_*.py" else "focused", "source_sha256": source, "observed_at": datetime.now(timezone.utc).isoformat(),
                      "order": "shuffled" if seed is not None else "stable", "seed": seed or 0,
                      "completed": False, "outcomes": [], "diagnostic": diagnostic or "CHILD_EXIT"}
        return report, stdout + stderr


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--child", action="store_true")
    parser.add_argument("--output")
    parser.add_argument("--source")
    parser.add_argument("--timeout", type=int, default=180)
    parser.add_argument("--seed", type=int)
    parser.add_argument("--pattern", default="test_*.py")
    parser.add_argument("--publish", action="store_true")
    args = parser.parse_args()
    if args.child:
        return child(args)
    report, log = run(timeout=args.timeout, seed=args.seed, pattern=args.pattern)
    if args.output:
        Path(args.output).write_text(json.dumps(report, indent=2))
    if args.publish:
        print("QA report:", publish("os-control-panel", report))
    print(log)
    print(json.dumps({k: v for k, v in report.items() if k != "outcomes"}))
    return 0 if report["completed"] and all(i["outcome"] in ("PASS", "SKIP") for i in report["outcomes"]) else 1

if __name__ == "__main__":
    raise SystemExit(main())
