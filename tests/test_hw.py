# Copyright 2025-2026 XMOS LIMITED.
# This Software is subject to the terms of the XMOS Public Licence: Version 1.
"""
Ring oscillator entropy test on hardware.

test_ro collects 1,000,000 bits from random_ro_get_bit() on the board and
writes them to a file; this test expands them to one bit per byte. The
NIST SP 800-90B entropy assessment tool (submodules/SP800-90B_EntropyAssessment,
built in cpp/) then checks that the bits behave as independent and
identically distributed, and estimates their min-entropy.

    pytest test_hw.py --adapter-id <xTAG adapter ID>
"""

import os
import re
import subprocess
from pathlib import Path

import pytest
from filelock import FileLock

import Pyxrun

TESTS_DIR = Path(__file__).resolve().parent
ANALYSER_DIR = TESTS_DIR.parent / "submodules" / "SP800-90B_EntropyAssessment" / "cpp"
ANALYSER = ANALYSER_DIR / "ea_iid"

# Minimum min-entropy per bit (H_original, the SP 800-90B most common value
# estimate). Three runs on one XK-EVK-XU316 measured 0.9960, the most this
# estimate gives with 1,000,000 samples. 0.98 fails a source whose more
# common bit value occurs more than 50.6% of the time: 11 standard deviations
# from an unbiased source, leaving margin for other boards and temperatures.
MIN_ENTROPY_PER_BIT = 0.98


NUM_BITS = 1000000


def collect_bits(adapter_id, outfile):
    """Run test_ro on the board and write its bits to outfile, one per byte."""
    xe = TESTS_DIR / "test_ro" / "bin" / "test_ro.xe"
    assert xe.exists(), f"Cannot find {xe}; build the tests first"
    packed = outfile.with_suffix(".packed")
    with FileLock(TESTS_DIR / "xrun.lock"):
        # JTAG file I/O: xSCOPE file writes lost data in testing. The board
        # collects samples for over 3 minutes before writing the 125 KB file.
        assert Pyxrun.run(xe, adapter_id=adapter_id, attach="io", appargs=[str(packed)],
                          timeout=900), \
            "test_ro failed on the board"
    data = packed.read_bytes()
    assert len(data) == NUM_BITS // 8, f"{packed}: {len(data)} bytes, expected {NUM_BITS // 8}"
    # Little-endian words, bit 0 first: byte k holds bits 8k to 8k + 7, LSB first
    outfile.write_bytes(bytes((byte >> b) & 1 for byte in data for b in range(8)))


def analyse(outfile):
    """Run the SP 800-90B IID assessment on the bits; return its output."""
    if not ANALYSER.exists():
        pytest.fail(f"Cannot find {ANALYSER}; build it with make in {ANALYSER_DIR}")
    image = os.environ.get("LIB_RANDOM_ANALYSER_IMAGE")
    if image:
        # Jenkins builds the analyser in Docker; its runtime may differ from the host's.
        command = [
            "docker", "run", "--rm", "--user", f"{os.getuid()}:{os.getgid()}",
            "--volume", f"{ANALYSER_DIR}:/analyser:ro",
            "--volume", f"{outfile.resolve()}:/input.bin:ro",
            "--workdir", "/analyser", image, "./ea_iid", "/input.bin",
        ]
        env = None
    else:
        command = [str(ANALYSER), str(outfile)]
        env = dict(os.environ)
        env["LD_LIBRARY_PATH"] = os.pathsep.join(filter(None, [str(ANALYSER_DIR),
                                                                env.get("LD_LIBRARY_PATH")]))
    result = subprocess.run(command, cwd=ANALYSER_DIR, env=env,
                            capture_output=True, text=True, timeout=1800, check=True)
    print(result.stdout)
    return result.stdout


def test_ro_entropy_hw(adapter_id, tmp_path):
    outfile = tmp_path / "ro_bits.bin"
    collect_bits(adapter_id, outfile)
    output = analyse(outfile)

    assert "Warning" not in output
    assert "Passed chi square tests" in output
    assert "Passed length of longest repeated substring test" in output
    assert "Passed IID permutation tests" in output

    # The IID tests compare against the observed symbol probabilities, so a
    # biased source can pass them: check the entropy estimate too
    match = re.search(r"^H_original: ([0-9.]+)$", output, re.M)
    assert match, "No H_original in the assessment"
    print(f"Min-entropy: {match.group(1)} bits per bit (minimum {MIN_ENTROPY_PER_BIT})")
    assert float(match.group(1)) >= MIN_ENTROPY_PER_BIT, \
        f"Min-entropy {match.group(1)} bits per bit is below {MIN_ENTROPY_PER_BIT}"
