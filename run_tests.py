"""Runs the full backend test suite. Same as `python -m pytest tests`."""
import sys

import pytest

if __name__ == "__main__":
    sys.exit(pytest.main(["-v", "tests"]))
