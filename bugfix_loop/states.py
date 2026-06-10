"""The explicit set of states the harness can be in.

Keeping these as a hard enum (rather than ad-hoc strings) is the whole point of
modelling the agent as a state machine: every place the loop can be is
enumerable, and every transition is logged.
"""
from enum import Enum


class State(str, Enum):
    INTAKE = "INTAKE"        # read and understand the bug report
    REPRODUCE = "REPRODUCE"  # write a test that fails because of the bug
    FIX = "FIX"              # propose a code change
    VERIFY = "VERIFY"        # re-run tests; decide pass / loop / give up
    REPORT = "REPORT"        # write ticket.md
    DONE = "DONE"            # terminal: bug fixed and verified
    FAILED = "FAILED"        # terminal: gave up (or could not reproduce)

    def __str__(self):
        return self.value
