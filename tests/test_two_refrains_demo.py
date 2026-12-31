"""Exercise the published demo as a standalone installed-package consumer."""
import json
from pathlib import Path
import subprocess
import sys
import unittest


class TwoRefrainsDemoTest(unittest.TestCase):
    def test_stable_authority_distinct_performance_and_abstention(self):
        demo = Path(__file__).resolve().parents[1] / "examples" / "two_refrains.py"
        report = json.loads(subprocess.check_output([sys.executable, str(demo)], text=True))
        self.assertIs(report["synthetic"], True)
        complete = report["complete"]
        self.assertEqual(complete["status"], "estimated")
        words = complete["words"]
        self.assertEqual(len(words), 4)
        self.assertEqual([w["text"] for w in words[:2]], [w["text"] for w in words[2:]])
        self.assertEqual([w["authorityWordId"] for w in words[:2]],
                         [w["authorityWordId"] for w in words[2:]])
        self.assertEqual(len({w["occurrenceWordId"] for w in words}), 4)
        self.assertEqual([w["performedIndex"] for w in words], [0, 0, 1, 1])
        self.assertEqual([(w["startMs"], w["endMs"]) for w in words],
                         [(100, 300), (300, 500), (700, 800), (800, 1000)])
        self.assertTrue(all(w["status"] == "estimated" for w in words))
        for key in ("missing", "incomplete"):
            self.assertEqual(report[key]["status"], "unresolved")
            self.assertEqual(report[key]["words"], [])
            self.assertTrue(report[key]["reason"])


if __name__ == "__main__":
    unittest.main()
