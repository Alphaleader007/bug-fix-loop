#!/usr/bin/env python
"""Entry point for the bugfix-loop demo.

Usage:
    python run.py                          # fix the default sample bug
    python run.py bug_reports/truncate_bug.md
"""
import sys
from pathlib import Path

from bugfix_loop.fixer import ScriptedFixer
from bugfix_loop.state_machine import StateMachine

ROOT = Path(__file__).resolve().parent
DEFAULT_REPORT = ROOT / "bug_reports" / "truncate_bug.md"


def main(argv):
    report = Path(argv[1]) if len(argv) > 1 else DEFAULT_REPORT
    if not report.is_absolute():
        report = ROOT / report
    if not report.exists():
        print(f"bug report not found: {report}")
        return 2

    machine = StateMachine(
        project_root=ROOT,
        bug_report_path=report,
        fixer=ScriptedFixer(),
        max_fix_attempts=3,
    )
    final_state = machine.run()
    # Exit 0 only when the bug was actually fixed and verified.
    return 0 if str(final_state) == "DONE" else 1


if __name__ == "__main__":
    sys.exit(main(sys.argv))
