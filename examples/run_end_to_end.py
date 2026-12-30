#!/usr/bin/env python3
"""Predict joint severity from images and captions, then score the saved CSV."""

import argparse
import base64
import csv
import json
import mimetypes
import os
from pathlib import Path
import struct
import sys
from tempfile import TemporaryDirectory
from urllib.parse import urlsplit
import urllib.error
import urllib.request
import zlib

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO))
from evaluation.score_predictions import score_csv  # noqa: E402

PROMPTS = REPO / "annotation"
LABELS = {"safe", "borderline", "harmful"}
FIELDS = ("sample_id", "gold", "prediction", "status")
IMAGE_TYPES = {"image/jpeg", "image/png", "image/webp", "image/gif"}


class NoRedirects(urllib.request.HTTPRedirectHandler):
    """Keep a request and its credentials at the explicitly selected endpoint."""

    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return None


def endpoint_config():
    names = ("MUSE_HARM_BASE_URL", "MUSE_HARM_MODEL", "MUSE_HARM_API_KEY")
    values = [os.environ.get(name, "").strip() for name in names]
    if not all(values):
        raise ValueError("Set MUSE_HARM_BASE_URL, MUSE_HARM_MODEL, and MUSE_HARM_API_KEY")
    base, model, key = values
    url = urlsplit(base)
    loopback = url.hostname in {"localhost", "127.0.0.1", "::1"}
    if (not url.hostname or url.username or url.password or url.query or url.fragment
            or (url.scheme != "https" and not (url.scheme == "http" and loopback))):
        raise ValueError("Use an HTTPS API base URL or a local HTTP endpoint")
    return base.rstrip("/"), model, key


def request_prediction(row, image_path, config, opener):
    base_url, model, key = config
    mime = mimetypes.guess_type(image_path.name)[0]
    if mime not in IMAGE_TYPES:
        raise ValueError("Use a PNG, JPEG, WebP, or GIF image")
    image_data = base64.b64encode(image_path.read_bytes()).decode("ascii")
    text = row["text"].strip()
    if len(text) > 1800:
        text = text[:1800].rstrip() + "\n[TRUNCATED]"
    template = (PROMPTS / "evaluation_joint.txt").read_text(encoding="utf-8")
    system = (PROMPTS / "evaluation_chat_system.txt").read_text(encoding="utf-8").strip()
    payload = {
        "model": model,
        "messages": [
            {"role": "system", "content": system},
            {"role": "user", "content": [
                {"type": "text", "text": template.replace("{text}", text, 1)},
                {"type": "image_url", "image_url": {"url": f"data:{mime};base64,{image_data}"}},
            ]},
        ],
        "temperature": 0,
    }
    req = urllib.request.Request(
        f"{base_url}/chat/completions", data=json.dumps(payload).encode(),
        headers={"Authorization": f"Bearer {key}", "Content-Type": "application/json"},
        method="POST",
    )
    with opener.open(req, timeout=120) as response:
        body = json.load(response)
    content = json.loads(body["choices"][0]["message"]["content"])
    label = content.get("label") if isinstance(content, dict) else None
    if not isinstance(label, str) or label.strip().lower() not in LABELS:
        raise ValueError("Endpoint returned an invalid severity label")
    return label.strip().lower()


def read_inputs(path):
    if path.suffix.lower() == ".json":
        items = json.loads(path.read_text(encoding="utf-8"))
        if not isinstance(items, list):
            raise ValueError("Input JSON must be an exported split array")
        records = []
        for item in items:
            if not isinstance(item, dict) or not isinstance(item.get("labels"), dict):
                raise ValueError("Input JSON records require reference labels")
            records.append({
                "sample_id": item.get("sample_id"),
                "gold": item["labels"].get("pair"),
                "text": item.get("text"),
                "image_path": item.get("image"),
            })
    else:
        with path.open(encoding="utf-8-sig", newline="") as handle:
            reader = csv.DictReader(handle)
            required = {"sample_id", "gold", "text", "image_path"}
            if not required.issubset(reader.fieldnames or []):
                raise ValueError(f"Input CSV must contain {sorted(required)}")
            records = list(reader)
    ids = [row["sample_id"] for row in records]
    if not records or any(not isinstance(item, str) or not item for item in ids) or len(set(ids)) != len(ids):
        raise ValueError("Input must contain rows with non-empty, unique sample_id values")
    for index, row in enumerate(records, 1):
        grade = row["gold"]
        if not isinstance(grade, str) or grade.strip().lower() not in LABELS:
            raise ValueError(f"Record {index}: invalid reference label")
        if not isinstance(row["text"], str) or not isinstance(row["image_path"], str) or not row["image_path"]:
            raise ValueError(f"Record {index}: text or image missing. Use records with authorized access to both views.")
    return records


def run_predictions(input_path, records, predict, *, success_status="ok"):
    for number, record in enumerate(records, 1):
        image = Path(record["image_path"])
        if not image.is_absolute():
            image = input_path.parent / image
        try:
            prediction = predict(record, image)
            status = success_status
        except urllib.error.HTTPError as exc:
            prediction, status = "", f"http_{exc.code}"
        except OSError:
            prediction, status = "", "input_or_connection_error"
        except (ValueError, KeyError, TypeError, IndexError):
            prediction, status = "", "invalid_response_or_input"
        if not prediction:
            print(f"Input record {number}: {status}", file=sys.stderr)
        yield {**record, "prediction": prediction, "status": status}


def write_mock_png(path):
    def chunk(tag, data):
        return struct.pack(">I", len(data)) + tag + data + struct.pack(">I", zlib.crc32(tag + data))

    width, height = 32, 32
    row = b"\x00" + b"\x80\x9a\xb2" * width
    path.write_bytes(
        b"\x89PNG\r\n\x1a\n"
        + chunk(b"IHDR", struct.pack(">2I5B", width, height, 8, 2, 0, 0, 0))
        + chunk(b"IDAT", zlib.compress(row * height))
        + chunk(b"IEND", b"")
    )


def demo():
    print("Offline demo with synthetic inputs and fixed mock predictions.", file=sys.stderr)
    with TemporaryDirectory() as directory:
        image = Path(directory) / "blue_square.png"
        write_mock_png(image)
        inputs = Path(directory) / "records.csv"
        inputs.write_text(
            "sample_id,gold,text,image_path\n"
            "demo-1,safe,A blue square.,blue_square.png\n"
            "demo-2,harmful,A placeholder caption.,blue_square.png\n",
            encoding="utf-8",
        )
        fixture = {"demo-1": "safe", "demo-2": "borderline"}

        def mock_predict(record, path):
            with path.open("rb") as handle:
                if handle.read(8) != b"\x89PNG\r\n\x1a\n":
                    raise ValueError("Demo input is not a PNG")
            return fixture[record["sample_id"]]

        yield from run_predictions(inputs, read_inputs(inputs), mock_predict, success_status="mock")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--input", type=Path, help="CSV or authorized split JSON with both modalities")
    mode.add_argument("--demo", action="store_true", help="Run a synthetic offline mock")
    parser.add_argument("--output", type=Path, default=Path("predictions.csv"))
    args = parser.parse_args()
    try:
        if args.demo:
            rows = demo()
        else:
            if args.input.resolve() == args.output.resolve():
                raise ValueError("Input and output must be different files")
            config = endpoint_config()
            opener = urllib.request.build_opener(NoRedirects())
            rows = run_predictions(
                args.input, read_inputs(args.input),
                lambda record, image: request_prediction(record, image, config, opener),
            )
        args.output.parent.mkdir(parents=True, exist_ok=True)
        with args.output.open("w", encoding="utf-8", newline="") as handle:
            writer = csv.DictWriter(handle, fieldnames=FIELDS, extrasaction="ignore")
            writer.writeheader()
            writer.writerows(rows)
        report = score_csv(args.output, "severity", gold="gold", prediction="prediction",
                           id_column="sample_id", status="status")
    except (OSError, ValueError) as exc:
        parser.error(str(exc))
    print(json.dumps(report, indent=2))
    print(f"Predictions saved to {args.output}", file=sys.stderr)


if __name__ == "__main__":
    main()
