import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
import zipfile

from data.prepare_authorized_release import ReleaseError, prepare_release, sha256


class AuthorizedReleaseTest(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.train = self.root / "train.jsonl"
        self.test = self.root / "test.jsonl"
        self.images = self.root / "source-images"
        self.images.mkdir()
        self.manifest = self.root / "authorization.json"
        self.output = self.root / "release"
        self.rows = {
            "train": self.row("sample-train", "train"),
            "test": self.row("sample-test", "test"),
        }
        for split, path in (("train", self.train), ("test", self.test)):
            path.write_text(json.dumps(self.rows[split]) + "\n", encoding="utf-8")
            (self.images / f"{split}.png").write_bytes(b"synthetic fixture")
        for name, value in (
            ("EXPECTED_COUNTS", {"train": 1, "test": 1}),
            ("EXPECTED_SHA256", {"train": sha256(self.train), "test": sha256(self.test)}),
        ):
            guard = patch(f"data.prepare_authorized_release.{name}", value)
            guard.start()
            self.addCleanup(guard.stop)

    @staticmethod
    def row(sample_id, split):
        return {
            "sample_id": sample_id, "split": split, "source": "synthetic",
            "text": "synthetic text",
            "labels": {"text": "safe", "image": "safe", "pair": "safe", "combo": "internal"},
            "harm_type": "None", "composition_group": "Consistent",
            "species_label_refined": {"rationale": "must-not-export"},
            "image": f"images/{split}.png", "url": "must-not-export", "post_id": "must-not-export",
        }

    def write_manifest(self, *, text=True, image=True, labels=True):
        manifest = {
            "schema_version": 1, "approved_by": "synthetic tester",
            "approved_on": "2026-01-01", "approval_reference": "synthetic test only",
            "scope_note": "synthetic fixtures", "source_authorizations": {"synthetic": "synthetic"},
            "samples": [
                {"sample_id": row["sample_id"], "split": split, "source": "synthetic",
                 "allow_id": True, "allow_text": text, "allow_labels": labels,
                 "allow_image": image}
                for split, row in self.rows.items()
            ],
        }
        self.manifest.write_text(json.dumps(manifest), encoding="utf-8")

    def test_exports_only_selected_fields_and_preserves_ids_and_splits(self):
        self.write_manifest()
        prepare_release(self.train, self.test, self.images, self.manifest, self.output)
        train = json.loads((self.output / "train_set.json").read_text(encoding="utf-8"))
        test = json.loads((self.output / "test_set.json").read_text(encoding="utf-8"))
        self.assertEqual(train[0]["sample_id"], "sample-train")
        self.assertEqual(train[0]["split"], "train")
        self.assertEqual(test[0]["sample_id"], "sample-test")
        self.assertEqual(set(train[0]["labels"]), {"text", "image", "pair"})
        self.assertNotIn("post_id", train[0])
        self.assertNotIn("url", train[0])
        self.assertNotIn("species_label_refined", train[0])
        with zipfile.ZipFile(self.output / "MUSE-Harm_images.zip") as archive:
            self.assertEqual(set(archive.namelist()), {train[0]["image"], test[0]["image"]})

    def test_annotation_only_never_reads_or_exports_media_or_text(self):
        self.write_manifest(text=False, image=False)
        prepare_release(self.train, self.test, None, self.manifest, self.output)
        train = json.loads((self.output / "train_set.json").read_text(encoding="utf-8"))
        self.assertNotIn("text", train[0])
        self.assertNotIn("image", train[0])
        self.assertFalse((self.output / "MUSE-Harm_images.zip").exists())

    def test_missing_label_approval_creates_no_output(self):
        self.write_manifest(labels=False)
        with self.assertRaises(ReleaseError):
            prepare_release(self.train, self.test, self.images, self.manifest, self.output)
        self.assertFalse(self.output.exists())

    def test_wrong_source_hash_fails_even_when_count_matches(self):
        self.write_manifest()
        self.train.write_text(json.dumps(self.rows["train"], indent=None) + "\n\n", encoding="utf-8")
        with self.assertRaisesRegex(ReleaseError, "does not match the frozen official split"):
            prepare_release(self.train, self.test, self.images, self.manifest, self.output)
        self.assertFalse(self.output.exists())

    def test_existing_output_is_never_overwritten(self):
        self.write_manifest()
        self.output.mkdir()
        with self.assertRaises(ReleaseError):
            prepare_release(self.train, self.test, self.images, self.manifest, self.output)


if __name__ == "__main__":
    unittest.main()
