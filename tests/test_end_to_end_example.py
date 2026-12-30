import io
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import Mock

from examples.run_end_to_end import read_inputs, request_prediction, run_predictions, write_mock_png


class EndToEndExampleTest(unittest.TestCase):
    def test_images_and_text_reach_the_severity_request_and_prediction_row(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            image = root / "patch.png"
            write_mock_png(image)
            records = root / "test_set.json"
            records.write_text(json.dumps([{
                "sample_id": "synthetic", "text": "A square of blue.",
                "image": "patch.png", "labels": {"pair": "safe"}
            }]), encoding="utf-8")
            reply = {"choices": [{"message": {"content": '{"label":"safe"}'}}]}
            opener = Mock()
            opener.open.return_value = io.BytesIO(json.dumps(reply).encode())
            config = ("https://example.invalid/v1", "mock-model", "fixture-only")

            def predictor(record, path):
                return request_prediction(record, path, config, opener)

            rows = list(run_predictions(records, read_inputs(records), predictor))
            self.assertEqual(rows[0]["prediction"], "safe")
            request = opener.open.call_args.args[0]
            self.assertEqual(request.full_url, "https://example.invalid/v1/chat/completions")
            contents = json.loads(request.data)["messages"][1]["content"]
            self.assertIn("A square of blue.", contents[0]["text"])
            self.assertTrue(contents[1]["image_url"]["url"].startswith("data:image/png;base64,"))

    def test_label_only_rows_are_rejected_before_inference(self):
        with tempfile.TemporaryDirectory() as temp:
            path = Path(temp) / "labels_only.json"
            path.write_text(json.dumps([{"sample_id": "synthetic", "labels": {"pair": "safe"}}]))
            with self.assertRaisesRegex(ValueError, "text or image missing"):
                read_inputs(path)


if __name__ == "__main__":
    unittest.main()
