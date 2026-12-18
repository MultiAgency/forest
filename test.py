"""Run offline checks with python3 test.py. Add --kernel in the game image."""
# unittest discovers these classes by name, including individually selected cases.
# ruff: noqa: F401
from pathlib import Path
import sys
import unittest
# Keep test/ out of the package namespace so discovery can import test.py.
sys.path.insert(0, str(Path(__file__).resolve().parent / "test"))
from test_actions import ActionSelection
from test_agents import ModelResidents
from test_feedback import Wishes
from test_moderation import Withdrawal
from test_language import KernelVersion, Language
from test_startup import Startup
from test_stewardship import Stewardship
from test_world import Forest, Recovery


if __name__ == "__main__":
    if "--kernel" in sys.argv:
        sys.argv.remove("--kernel")
        from kernel import Spirit
    unittest.main()
