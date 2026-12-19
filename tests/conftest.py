# Copyright 2025-2026 XMOS LIMITED.
# This Software is subject to the terms of the XMOS Public Licence: Version 1.
import pytest


def pytest_addoption(parser):
    parser.addoption(
        "--level",
        action="store",
        default="smoke",
        choices=["smoke", "default", "extended"],
        help="Test coverage level",
    )
    parser.addoption(
        "--adapter-id",
        action="store",
        default=None,
        help="xTAG adapter ID of the board for the hardware tests (see xrun -l)",
    )


@pytest.fixture
def level(request):
    return request.config.getoption("--level")


@pytest.fixture
def adapter_id(request):
    adapter = request.config.getoption("--adapter-id")
    if not adapter:
        pytest.fail("Hardware tests need --adapter-id <xTAG adapter ID>")
    return adapter
