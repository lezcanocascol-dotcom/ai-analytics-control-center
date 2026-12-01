"""Smoke-test the isolated Phase 01 environment."""

import importlib
import sys

from src.environment_check import PACKAGES, check_workspace


def test_virtual_environment_can_import_dependencies_and_run_python():
    assert sys.prefix != sys.base_prefix, 'Run the test inside the project virtual environment.'
    for name in PACKAGES:
        assert importlib.import_module(name).__name__ == name
    checks = check_workspace()
    assert all(value is True for value in checks.values()), checks
