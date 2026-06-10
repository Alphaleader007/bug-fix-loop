"""Runs the test suite in a subprocess and reports back a clean result.

We shell out to `python -m unittest` rather than importing the tests, because
the harness rewrites source files between runs. A fresh subprocess guarantees
each run imports the *current* code from disk, with no stale modules cached.
"""
import subprocess
import sys
from dataclasses import dataclass


@dataclass
class TestResult:
    passed: bool
    summary: str   # one-line human summary, e.g. "OK (5 tests)" or "1 failure"
    output: str    # full captured stdout+stderr, for the ticket / debugging

    def __bool__(self):
        return self.passed


def _run(args, cwd):
    proc = subprocess.run(
        [sys.executable, "-m", "unittest", *args],
        cwd=str(cwd),
        capture_output=True,
        text=True,
    )
    output = (proc.stdout or "") + (proc.stderr or "")
    passed = proc.returncode == 0
    summary = _summarize(output, passed)
    return TestResult(passed=passed, summary=summary, output=output.strip())


def _summarize(output, passed):
    # unittest prints its verdict ("OK" / "FAILED (failures=1)") on the last
    # non-empty line; surface that as the summary.
    last = ""
    for line in output.splitlines():
        if line.strip():
            last = line.strip()
    return last or ("passed" if passed else "failed")


def run_single(module, cwd):
    """Run one test module, e.g. 'sample_app.tests.test_repro'."""
    return _run([module], cwd)


def run_suite(start_dir, top_level, cwd):
    """Discover and run every test under `start_dir` (the full regression run)."""
    return _run(["discover", "-s", start_dir, "-t", top_level], cwd)
