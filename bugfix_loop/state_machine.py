"""The explicit bugfix state machine: INTAKE -> REPRODUCE -> FIX <-> VERIFY -> REPORT.

Every stage is a method that does its work and returns the *next* `State`. The
driver loop in `run()` does nothing but call the current state's handler, log
the transition, and move on -- so the control flow is visible in one place.
"""
import shutil
from datetime import datetime
from pathlib import Path

from . import runner
from .states import State


class StateMachine:
    REPRO_MODULE = "sample_app.tests.test_repro"
    SUITE_START = "sample_app/tests"

    def __init__(self, project_root, bug_report_path, fixer, max_fix_attempts=3):
        self.root = Path(project_root)
        self.bug_report_path = Path(bug_report_path)
        self.fixer = fixer
        self.max_fix_attempts = max_fix_attempts

        # Paths the harness reads/writes.
        self.seed_path = self.root / "sample_app" / "_seed_strings_util.py"
        self.source_path = self.root / "sample_app" / "strings_util.py"
        self.repro_path = self.root / "sample_app" / "tests" / "test_repro.py"
        self.ticket_path = self.root / "tickets" / "ticket.md"

        # Working memory carried across states.
        self.bug_text = ""
        self.attempt = 0
        self.fix_attempts = []          # list of dicts: label, repro, suite
        self.before_repro = None        # TestResult: repro test vs buggy code
        self.after_repro = None         # TestResult: repro test vs fixed code
        self.after_suite = None         # TestResult: full suite vs fixed code
        self.outcome = None             # "fixed" | "exhausted" | "not_reproduced"
        self.applied_fix_label = None

    # -- logging --------------------------------------------------------------
    def _log_transition(self, frm, to, note=""):
        stamp = datetime.now().strftime("%H:%M:%S")
        arrow = f"{frm} -> {to}"
        suffix = f"  | {note}" if note else ""
        print(f"[{stamp}] {arrow:<22}{suffix}")

    def _log(self, msg):
        print(f"           {msg}")

    # -- driver loop ----------------------------------------------------------
    def run(self):
        handlers = {
            State.INTAKE: self.on_intake,
            State.REPRODUCE: self.on_reproduce,
            State.FIX: self.on_fix,
            State.VERIFY: self.on_verify,
            State.REPORT: self.on_report,
        }
        print("=" * 64)
        print(" bugfix-loop  |  closed-loop reproduce -> fix -> verify harness")
        print("=" * 64)

        state = State.INTAKE
        self._log_transition("START", state)
        while state not in (State.DONE, State.FAILED):
            next_state = handlers[state]()
            self._log_transition(state, next_state)
            state = next_state

        print("=" * 64)
        print(f" Terminal state: {state}  (outcome: {self.outcome})")
        print(f" Ticket written to: {self.ticket_path}")
        print("=" * 64)
        return state

    # -- 1. INTAKE ------------------------------------------------------------
    def on_intake(self):
        # Reset the sample app to its known-buggy baseline so every run starts
        # from the same place (like a CI job checking out a clean commit).
        shutil.copyfile(self.seed_path, self.source_path)
        self._log(f"restored sample app to buggy baseline ({self.source_path.name})")

        self.bug_text = self.bug_report_path.read_text(encoding="utf-8")
        title = self.bug_text.lstrip("# ").splitlines()[0]
        self._log(f"read bug report: {self.bug_report_path.name}")
        self._log(f"title: {title}")
        return State.REPRODUCE

    # -- 2. REPRODUCE ---------------------------------------------------------
    def on_reproduce(self):
        self.repro_path.write_text(self.fixer.repro_test_source(), encoding="utf-8")
        self._log(f"wrote failing test: {self.repro_path.name}")

        self.before_repro = runner.run_single(self.REPRO_MODULE, self.root)
        self._log(f"ran repro test against buggy code -> {self.before_repro.summary}")

        if self.before_repro.passed:
            # The test we wrote does NOT fail -> we have not captured the bug.
            # Refuse to proceed; a green repro test proves nothing.
            self._log("repro test PASSED unexpectedly -> bug not reproduced, aborting")
            self.outcome = "not_reproduced"
            return State.REPORT

        self._log("repro test FAILS as expected -> bug reproduced")
        return State.FIX

    # -- 3. FIX ---------------------------------------------------------------
    def on_fix(self):
        self.attempt += 1
        last = self.fix_attempts[-1]["suite"] if self.fix_attempts else None
        source = self.fixer.propose_fix(self.attempt, last_result=last)

        if source is None:
            self._log(f"fixer is out of ideas after {self.attempt - 1} attempts")
            self.outcome = "exhausted"
            return State.REPORT

        label = self.fixer.describe_fix(self.attempt)
        self._log(f"attempt {self.attempt}/{self.max_fix_attempts}: {label}")
        self.source_path.write_text(source, encoding="utf-8")
        self._log(f"applied candidate change to {self.source_path.name}")
        return State.VERIFY

    # -- 4. VERIFY ------------------------------------------------------------
    def on_verify(self):
        # (a) Does the fix make the repro test pass?
        repro = runner.run_single(self.REPRO_MODULE, self.root)
        self._log(f"repro test  -> {repro.summary}")

        # (b) Did we break anything else? Run the whole suite.
        suite = runner.run_suite(self.SUITE_START, ".", self.root)
        self._log(f"full suite  -> {suite.summary}")

        self.fix_attempts.append(
            {"label": self.fixer.describe_fix(self.attempt), "repro": repro, "suite": suite}
        )

        if repro.passed and suite.passed:
            self._log("repro passes AND nothing else broke -> fix verified")
            self.after_repro = repro
            self.after_suite = suite
            self.applied_fix_label = self.fixer.describe_fix(self.attempt)
            self.outcome = "fixed"
            return State.REPORT

        reason = "repro still failing" if not repro.passed else "a regression test broke"
        if self.attempt < self.max_fix_attempts:
            self._log(f"verify failed ({reason}) -> looping back to FIX")
            return State.FIX

        self._log(f"verify failed ({reason}) and out of attempts -> giving up")
        self.outcome = "exhausted"
        return State.REPORT

    # -- 5. REPORT ------------------------------------------------------------
    def on_report(self):
        self.ticket_path.parent.mkdir(parents=True, exist_ok=True)
        self.ticket_path.write_text(self._render_ticket(), encoding="utf-8")
        self._log(f"wrote ticket: {self.ticket_path.name}")
        return State.DONE if self.outcome == "fixed" else State.FAILED

    def _render_ticket(self):
        stamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        lines = []
        a = lines.append
        a(f"# Bugfix ticket — {self.bug_report_path.name}")
        a("")
        a(f"*Generated by bugfix-loop on {stamp}.*")
        a("")

        status = {
            "fixed": "✅ FIXED & VERIFIED",
            "exhausted": f"❌ NOT FIXED — gave up after {self.attempt} attempt(s)",
            "not_reproduced": "⚠️ COULD NOT REPRODUCE — repro test passed against the reported code",
        }[self.outcome]
        a(f"**Status:** {status}")
        a("")

        a("## What was wrong")
        a("")
        a("The reported bug, captured from the bug report:")
        a("")
        # Four-backtick fence so the report's own ```python blocks stay literal.
        a("````markdown")
        a(self.bug_text.strip())
        a("````")
        a("")

        a("## Reproduction")
        a("")
        if self.before_repro is not None:
            a(f"A failing test was written to `{self.repro_path.relative_to(self.root)}` "
              "straight from the bug's contract, then run against the original code:")
            a("")
            a(f"- **Before fix (buggy code):** {self.before_repro.summary} "
              "— the test fails, confirming the bug is real.")
        else:
            a("No reproduction was performed.")
        a("")

        if self.outcome == "not_reproduced":
            a("The generated test passed against the reported code, so the harness "
              "could not confirm the bug and stopped rather than 'fixing' something "
              "that already works.")
            a("")
            return "\n".join(lines) + "\n"

        a("## The fix")
        a("")
        if self.outcome == "fixed":
            a(f"Applied to `{self.source_path.relative_to(self.root)}`: "
              f"**{self.applied_fix_label}**.")
            a("")
            a("Final `truncate` implementation:")
            a("")
            a("```python")
            a(self.source_path.read_text(encoding="utf-8").strip())
            a("```")
        else:
            a("No candidate passed verification. Attempts made:")
        a("")

        a("## Attempts (before / after test results)")
        a("")
        a("| # | Candidate | Repro test | Full suite | Verdict |")
        a("|---|-----------|------------|------------|---------|")
        for i, att in enumerate(self.fix_attempts, start=1):
            ok = att["repro"].passed and att["suite"].passed
            verdict = "accepted ✅" if ok else "rejected ↩"
            a(f"| {i} | {att['label']} | {att['repro'].summary} | "
              f"{att['suite'].summary} | {verdict} |")
        a("")

        if self.after_suite is not None:
            a("### Final verification output")
            a("")
            a("```")
            a(self.after_suite.output)
            a("```")
            a("")

        return "\n".join(lines) + "\n"
