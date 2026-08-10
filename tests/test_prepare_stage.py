import importlib.util
import json
import tempfile
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
SPEC = importlib.util.spec_from_file_location(
    "prepare_candidates", ROOT / "pipeline/prepare/prepare_candidates.py"
)
MODULE = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(MODULE)


class PrepareStageTest(unittest.TestCase):
    def test_canonical_url_removes_tracking_and_fragment(self):
        actual = MODULE.canonicalize_url(
            "HTTPS://Example.COM/a/?utm_source=x&keep=1#part"
        )
        self.assertEqual(actual, "https://example.com/a?keep=1")

    def test_missing_agent_judgment_blocks_output(self):
        with tempfile.TemporaryDirectory() as tmp:
            run = Path(tmp)
            (run / "run-config.json").write_text(
                json.dumps(
                    {
                        "window": {
                            "start": "2026-07-01T00:00:00+00:00",
                            "end": "2026-08-01T00:00:00+00:00",
                        },
                        "prompt_version": "v1.2",
                    }
                ),
                encoding="utf-8",
            )
            (run / "raw_news.json").write_text(
                json.dumps(
                    {
                        "items": [
                            {
                                "id": "RAW_1",
                                "title": "x",
                                "source_name": "s",
                                "source_url": "https://example.com/x",
                                "published_at": "2026-07-20T00:00:00+00:00",
                            }
                        ]
                    }
                ),
                encoding="utf-8",
            )
            judgments = run / "judgments.json"
            judgments.write_text('{"items":[]}', encoding="utf-8")
            with self.assertRaisesRegex(ValueError, "coverage mismatch"):
                MODULE.prepare(run, judgments)


if __name__ == "__main__":
    unittest.main()
