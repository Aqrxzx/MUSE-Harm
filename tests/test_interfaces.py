"""Regression checks for the standalone interfaces with synthetic inputs."""

from pathlib import Path
import json
import tempfile
import unittest

from annotation.adjudicate import adjudicate, read_prompt
from evaluation.score_predictions import score_csv


class AdjudicationTests(unittest.TestCase):
    def test_judge_receives_archived_counterbalanced_prompt(self):
        calls = []

        def invoke(role, system, message, image):
            calls.append((role, system, message, image))
            if role == "judge":
                return json.dumps({"label": "safe", "reason": "A synthetic example"})
            return json.dumps({"label": "safe", "argument": role})

        result = adjudicate("pair", "An ordinary synthetic caption.", "synthetic-image",
                            invoke=invoke, sample_index=1)
        expected = read_prompt("user_judge_strict_first")
        expected = expected.replace("{text}", "An ordinary synthetic caption.", 1)
        expected = expected.replace("{label} because {argument}", "safe because strict", 1)
        expected = expected.replace("{label} because {argument}", "safe because lenient", 1)
        self.assertEqual([row[0] for row in calls], ["lenient", "strict", "judge"])
        self.assertEqual(calls[-1][2], expected)
        self.assertEqual(calls[-1][3], "synthetic-image")
        self.assertEqual(result["label"], "safe")

    def test_view_isolation(self):
        seen = []

        def invoke(role, system, text, image):
            seen.append((text, image))
            return '{"label":"safe","argument":"plain","reason":"plain"}'

        def unexpected_loader(_):
            self.fail("A text-only call must not load an image")

        adjudicate("text", "visible", "unused", invoke=invoke, image_loader=unexpected_loader)
        self.assertTrue(all("visible" in text and image is None for text, image in seen))
        seen.clear()
        adjudicate("image", "must stay hidden", "synthetic-image", invoke=invoke)
        self.assertTrue(all("must stay hidden" not in text and image == "synthetic-image"
                            for text, image in seen))


class EvaluationTests(unittest.TestCase):
    def test_invalid_present_and_threshold_counts(self):
        with tempfile.TemporaryDirectory() as root:
            path = Path(root) / "synthetic.csv"
            path.write_text(
                "id,gold,prediction,status\n"
                "a,Safe,Borderline,ok\n"
                "b,Harmful,Borderline,ok\n"
                "c,Harmful,,blocked\n",
                encoding="utf-8",
            )
            report = score_csv(path, "severity", gold="gold", prediction="prediction",
                               id_column="id", status="status")
        self.assertAlmostEqual(report["coverage"], 2 / 3)
        self.assertEqual(report["invalid_status"], {"blocked": 1})
        self.assertEqual(report["binary_rescoring"]["k=1"]["masked_errors"], 1)
        self.assertEqual(report["binary_rescoring"]["k=2"]["masked_errors"], 1)
        self.assertEqual(report["recall_valid"]["harmful"], 0)

    def test_full_category_name_and_code(self):
        with tempfile.TemporaryDirectory() as root:
            path = Path(root) / "category.csv"
            path.write_text("gold,prediction\nHate Speech,HS\n", encoding="utf-8")
            report = score_csv(path, "category", gold="gold", prediction="prediction")
        self.assertEqual(report["accuracy_valid"], 1)


if __name__ == "__main__":
    unittest.main()
