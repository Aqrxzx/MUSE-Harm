#!/usr/bin/env python3
"""Prepare an opt-in, per-sample-authorized MUSE-Harm data release.

This tool is intentionally fail-closed. It does not grant rights or infer them
from a source name. An author must create a private manifest that explicitly
approves every included sample and every field being exported. Never commit
that manifest: sample IDs and authorization notes may be sensitive.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import re
import shutil
import tempfile
import zipfile
from pathlib import Path
from typing import Any


EXPECTED_COUNTS = {"train": 14029, "test": 3626}
EXPECTED_SHA256 = {
    "train": "402a5f092d8efe35a123a1265c322e9c9c3035d2ee3d194c8b9689599d4708b0",
    "test": "973b108ec0a47e64d88b112c0580b0c5bbc10d64bd2f054d8832de30998e36d8",
}
VIEWS = ("text", "image", "pair")
GRADES = {"safe", "borderline", "harmful"}
CATEGORIES = {
    "None": None,
    "Adult Sexual Content": "ESC",
    "Sexual Content": "ESC",
    "Hate Speech": "HS",
    "Harassment, Shaming & Targeted Abuse": "PA",
    "Violent or Graphic Harm": "VG",
    "Political & Inflammatory Rhetoric": "PE",
    "Discrimination/Stereotypes/Injustice": "SP",
    "Sexual Exploitation, Coercion & Minors": "SE",
}


class ReleaseError(ValueError):
    pass


def read_jsonl(path: Path, expected_split: str) -> dict[str, dict[str, Any]]:
    contents = path.read_bytes()
    if hashlib.sha256(contents).hexdigest() != EXPECTED_SHA256[expected_split]:
        raise ReleaseError(f"The {expected_split} input does not match the frozen official split")
    rows: dict[str, dict[str, Any]] = {}
    for line_number, line in enumerate(contents.decode("utf-8").split("\n"), 1):
        if not line.strip():
            continue
        row = json.loads(line)
        sample_id = row.get("sample_id") if isinstance(row, dict) else None
        if not isinstance(sample_id, str) or not sample_id:
            raise ReleaseError(f"Line {line_number}: missing canonical sample_id")
        if sample_id in rows or row.get("split") != expected_split:
            raise ReleaseError(f"Line {line_number}: duplicate ID or inconsistent split")
        rows[sample_id] = row
    if len(rows) != EXPECTED_COUNTS[expected_split]:
        raise ReleaseError(
            f"{path}: expected official {expected_split} count "
            f"{EXPECTED_COUNTS[expected_split]}, found {len(rows)}"
        )
    return rows


def load_manifest(path: Path) -> dict[str, Any]:
    manifest = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(manifest, dict) or manifest.get("schema_version") != 1:
        raise ReleaseError("manifest schema_version must be 1")
    for field in ("approved_by", "approved_on", "approval_reference", "scope_note"):
        if not isinstance(manifest.get(field), str) or not manifest[field].strip():
            raise ReleaseError(f"manifest requires a non-empty {field}")
    source_refs = manifest.get("source_authorizations")
    if not isinstance(source_refs, dict) or not source_refs:
        raise ReleaseError("manifest requires source_authorizations keyed by source")
    if any(not isinstance(v, str) or not v.strip() for v in source_refs.values()):
        raise ReleaseError("each source_authorizations value must cite approval evidence")
    samples = manifest.get("samples")
    if not isinstance(samples, list) or not samples:
        raise ReleaseError("manifest samples must be a non-empty list")
    seen: set[str] = set()
    for item in samples:
        if not isinstance(item, dict):
            raise ReleaseError("each manifest sample must be an object")
        sample_id = item.get("sample_id")
        if not isinstance(sample_id, str) or not sample_id or sample_id in seen:
            raise ReleaseError("manifest sample IDs must be non-empty and unique")
        seen.add(sample_id)
        if item.get("split") not in EXPECTED_COUNTS:
            raise ReleaseError(f"sample {sample_id!r}: split must be train or test")
        if not isinstance(item.get("source"), str) or not item["source"].strip():
            raise ReleaseError(f"sample {sample_id!r}: source is required")
        if item["source"] not in source_refs:
            raise ReleaseError(f"sample {sample_id!r}: no source authorization evidence")
        for permission in ("id", "labels"):
            if item.get(f"allow_{permission}") is not True:
                raise ReleaseError(
                    f"sample {sample_id!r}: allow_{permission}=true is required"
                )
        for permission in ("text", "image"):
            if type(item.get(f"allow_{permission}")) is not bool:
                raise ReleaseError(f"sample {sample_id!r}: allow_{permission} must be true or false")
    return manifest


def resolved_image(image_root: Path, record: dict[str, Any]) -> Path:
    ref = record.get("image")
    if not isinstance(ref, str) or not ref:
        raise ReleaseError("authorized image sample has no image reference")
    raw = Path(ref)
    if raw.parts and raw.parts[0] == "images":
        raw = Path(*raw.parts[1:])
    candidate = (raw if raw.is_absolute() else image_root / raw).resolve()
    root = image_root.resolve()
    try:
        candidate.relative_to(root)
    except ValueError as exc:
        raise ReleaseError("image reference resolves outside --image-root") from exc
    if not candidate.is_file():
        raise ReleaseError(f"authorized image file is missing: {candidate}")
    return candidate


def public_annotation(row: dict[str, Any]) -> dict[str, Any]:
    grades = row.get("labels")
    if not isinstance(grades, dict) or any(grades.get(view) not in GRADES for view in VIEWS):
        raise ReleaseError("Invalid canonical severity grades")
    if row.get("harm_type") not in CATEGORIES:
        raise ReleaseError("Unknown canonical harm category")
    return {
        "sample_id": row["sample_id"],
        "split": row["split"],
        "labels": {view: grades[view] for view in VIEWS},
        "harm_category": CATEGORIES[row["harm_type"]],
        "composition_group": row["composition_group"],
    }


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def prepare_release(train_path: Path, test_path: Path, image_root: Path | None,
                    manifest_path: Path, output: Path) -> None:
    if output.exists():
        raise ReleaseError(f"output already exists; refusing to overwrite: {output}")
    manifest = load_manifest(manifest_path)
    records = {
        "train": read_jsonl(train_path, "train"),
        "test": read_jsonl(test_path, "test"),
    }
    selected: dict[str, list[dict[str, Any]]] = {"train": [], "test": []}
    approved_images: dict[str, tuple[str, Path]] = {}

    for item in manifest["samples"]:
        split = item["split"]
        sample_id = item["sample_id"]
        row = records[split].get(sample_id)
        if row is None:
            raise ReleaseError(f"manifest ID not found in its canonical split: {sample_id}")
        if row.get("source") != item["source"]:
            raise ReleaseError(f"manifest source does not match canonical record: {sample_id}")
        exported = public_annotation(row)
        if item["allow_text"]:
            if not isinstance(row.get("text"), str):
                raise ReleaseError(f"Invalid canonical text for {sample_id}")
            exported["text"] = row["text"]
        if item["allow_image"]:
            if image_root is None:
                raise ReleaseError("--image-root is required when images are approved")
            source_image = resolved_image(image_root, row)
            if not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9._-]*", sample_id):
                raise ReleaseError("Canonical sample ID cannot be used as an archive filename")
            suffix = source_image.suffix.lower()
            if suffix not in {".png", ".jpg", ".jpeg", ".gif", ".webp"}:
                raise ReleaseError(f"Unsupported authorized image format: {suffix}")
            name = f"images/{sample_id}{suffix}"
            if name.casefold() in approved_images:
                raise ReleaseError("Case-insensitive image filename collision")
            approved_images[name.casefold()] = (name, source_image)
            exported["image"] = name
        selected[split].append(exported)

    output.parent.mkdir(parents=True, exist_ok=True)
    stage = Path(tempfile.mkdtemp(prefix=f".{output.name}.stage-", dir=output.parent))
    try:
        for split in ("train", "test"):
            out_file = stage / f"{split}_set.json"
            out_file.write_text(
                json.dumps(selected[split], ensure_ascii=False, indent=2) + "\n",
                encoding="utf-8",
            )
        outputs = [stage / "train_set.json", stage / "test_set.json"]
        if approved_images:
            archive = stage / "MUSE-Harm_images.zip"
            with zipfile.ZipFile(archive, "w", compression=zipfile.ZIP_DEFLATED) as zf:
                for name, source in sorted(approved_images.values()):
                    zf.write(source, arcname=name)
            outputs.append(archive)
        checksums = {path.name: sha256(path) for path in outputs}
        summary = {
            "schema_version": 1,
            "split_counts": {k: len(v) for k, v in selected.items()},
            "text_count": sum("text" in row for split in selected.values() for row in split),
            "image_count": len(approved_images),
            "files_sha256": checksums,
            "source_scope": "per-sample author-approved manifest",
        }
        (stage / "release_manifest.json").write_text(
            json.dumps(summary, indent=2) + "\n", encoding="utf-8"
        )
        # Local permission records can contain sensitive information; never
        # copy the authorization manifest itself into the release package.
        stage.rename(output)
    except Exception:
        shutil.rmtree(stage, ignore_errors=True)
        raise


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--train", type=Path, required=True, help="official train.jsonl")
    parser.add_argument("--test", type=Path, required=True, help="official test.jsonl")
    parser.add_argument("--image-root", type=Path, help="directory containing the official images")
    parser.add_argument("--authorization-manifest", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True, help="new, non-existing directory")
    args = parser.parse_args()
    try:
        prepare_release(args.train, args.test, args.image_root,
                        args.authorization_manifest, args.output)
    except (ReleaseError, OSError, json.JSONDecodeError) as exc:
        parser.error(str(exc))
    print(f"Prepared authorized release locally: {args.output}")
    print("Review authorization scope and checksums before any external upload.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
