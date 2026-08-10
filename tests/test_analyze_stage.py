import importlib.util
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
SPEC = importlib.util.spec_from_file_location(
    "build_analysis", ROOT / "pipeline/analyze/build_analysis.py"
)
MODULE = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(MODULE)


class AnalyzeStageTest(unittest.TestCase):
    def test_score_maximum_is_one_hundred(self):
        self.assertEqual(sum(MODULE.LIMITS.values()), 100)

    def test_business_scope_is_not_extended(self):
        source = (ROOT / "pipeline/analyze/build_analysis.py").read_text(
            encoding="utf-8"
        )
        self.assertIn('"AI Agent", "云手机", "C 端 AI 产品"', source)


if __name__ == "__main__":
    unittest.main()
