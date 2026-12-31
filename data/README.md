# MUSE-Harm dataset

The official splits contain [14,029 training pairs](train_set.json) and
[3,626 test pairs](test_set.json). See the [split summary](split_summary.json)
for counts by source.

## Download and layout

Save [MUSE-Harm_images.zip](https://drive.google.com/file/d/1WJ5BatCNAMKF43Qy0v9_6dM60k-txzeH/view)
(9.39 GiB) in this directory. From the repository root, verify the
[checksums](SHA256SUMS) and extract the archive.

```sh
cd data
sha256sum -c SHA256SUMS
unzip MUSE-Harm_images.zip
```

```text
data/
  train_set.json
  test_set.json
  images/
```

The archive supplies all 17,655 images. Each record's `image` field is
relative to the directory containing its split JSON file.

## Record schema

Each file is a UTF-8 JSON array.

| Field | Description |
| --- | --- |
| `sample_id` | Official sample identifier, unique across both splits |
| `split` | `train` or `test` |
| `source` | `reddit`, `twitter`, or `H-VLI` |
| `text` | Source text |
| `image` | Relative path under `images/` |
| `labels` | Object with `text`, `image`, and `pair` grades. Each grade is `safe`, `borderline`, or `harmful`. |
| `harm_category` | `ESC` (Explicit Sexual Content), `HS` (Hate Speech), `PA` (Personal Abuse), `VG` (Violence & Gore), `PE` (Political Extremism), `SP` (Social Prejudice), `SE` (Sexual Exploitation), or `null` |
| `composition_group` | Consistent, Text-driven, Image-driven, Escalation, Moderation, or Reversal |

Dataset material remains subject to its applicable rights and source terms.
The [H-VLI project](https://github.com/Sayur1n/H-VLI) documents its source collections.
