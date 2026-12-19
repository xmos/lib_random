# Copyright 2025-2026 XMOS LIMITED.
# This Software is subject to the terms of the XMOS Public Licence: Version 1.
"""
Pseudo-random generator smoke test on the simulator: the first 100000
numbers from a fixed seed do not repeat the first one.
"""

from pathlib import Path

import Pyxsim
from Pyxsim.testers import ComparisonTester

TESTS_DIR = Path(__file__).resolve().parent


def test_pr_no_repeat_xsim(capfd):
    xe = TESTS_DIR / "test_pr" / "bin" / "test_pr.xe"
    assert xe.exists(), f"Cannot find {xe}; build the tests first"

    tester = ComparisonTester(["PASS"], ordered=True)
    assert Pyxsim.run(xe, tester, simargs=["--max-cycles", "100000000"],
                      timeout=300, capfd=capfd)
