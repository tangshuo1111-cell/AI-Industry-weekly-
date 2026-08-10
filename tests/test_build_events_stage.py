import importlib.util
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
SPEC = importlib.util.spec_from_file_location(
    "build_events", ROOT / "pipeline/events/build_events.py"
)
MODULE = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(MODULE)


class BuildEventsStageTest(unittest.TestCase):
    def test_stage_module_exposes_build(self):
        self.assertTrue(callable(MODULE.build))

    def test_fact_forbidden_terms_are_fixed(self):
        validator_path = ROOT / "pipeline/validate/validate_build_events_stage.py"
        text = validator_path.read_text(encoding="utf-8")
        self.assertIn("标志着", text)
        self.assertIn("意味着", text)


if __name__ == "__main__":
    unittest.main()
