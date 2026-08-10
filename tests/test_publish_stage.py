import importlib.util
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
SPEC = importlib.util.spec_from_file_location(
    "publish_report", ROOT / "pipeline/publish/publish_report.py"
)
MODULE = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(MODULE)


class PublishStageTest(unittest.TestCase):
    def test_exactly_eight_sections(self):
        self.assertEqual(len(MODULE.SECTIONS), 8)

    def test_focus_event_limit(self):
        events = {"events": [{"id": f"E{i}"} for i in range(9)]}
        analysis = {
            "insights": [
                {"tier": "top", "event_ids": [f"E{i}" for i in range(9)]}
            ]
        }
        self.assertEqual(len(MODULE.select_focus_events(events, analysis)), 7)


if __name__ == "__main__":
    unittest.main()
