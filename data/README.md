# Dataset access

The official split contains 14,029 training pairs and 3,626 test pairs. The
[split summary](split_summary.json) and [aggregate results](../results/) are
available here. Run the [offline analysis](../analysis/REPRODUCE.md) to
reproduce the three findings from the aggregate results.

## Image download

Download [MUSE-Harm_images.zip](https://drive.google.com/file/d/1WJ5BatCNAMKF43Qy0v9_6dM60k-txzeH/view)
from Google Drive. It contains the 17,655 images in the official benchmark
(9.39 GiB). Extract the archive next to the authorized split JSON files so
that each relative `images/` path resolves.

SHA-256 for `MUSE-Harm_images.zip`

```text
c56435780ca5b6b82b9d19b79e07ce4dc58be999852d271c05240e50060a7685
```

## Access and source releases

For sample-level annotations or official split files, contact the authors
through the paper. Include the source collections and fields you need and
describe your intended use.

| Collection | Original access route |
| --- | --- |
| Reddit | [Reddit for Researchers](https://support.reddithelp.com/hc/en-us/articles/49381918834964-Reddit-for-Researchers-Program) describes how to apply for research access. |
| Direct Twitter/X | Use the [X API](https://docs.x.com/x-api/introduction) under the applicable [X Developer Policy](https://docs.x.com/developer-terms/policy). |
| H-VLI image collection | The [H-VLI repository](https://github.com/Sayur1n/H-VLI#11-data-preparation) links to its splits and its image download. |
| MMHS150K material used via H-VLI | The [original MMHS150K project page](https://gombru.github.io/2019/10/09/MMHS/) documents its files and download options. |
| Facebook Hateful Memes material used via H-VLI | Access is through the [official dataset entry](https://www.drivendata.org/competitions/64/hateful-memes/) under the [dataset license](https://www.drivendata.org/competitions/64/hateful-memes/page/206/). |

The original access routes provide upstream material. Per-sample evaluation on
MUSE-Harm also requires the MUSE-Harm split, reference labels, and image mapping.
When using an authorized MUSE-Harm export, retain its sample identifiers and
split assignments, and place each independently obtained image at the relative
path specified by the authorized mapping.

## Preparing an authorized release

`prepare_authorized_release.py` is a local, opt-in export helper. It does not
decide whether any item can be redistributed. An author supplies a private JSON manifest with explicit approval for each
original ID and its labels, separate permissions for text and image, and
evidence for each source. The tool checks the original split hashes, source,
and sample IDs before export. The tool
preserves the official sample IDs and train/test assignments. It exports only
the benchmark fields needed by the release and omits source post IDs, URLs, and
internal metadata. It creates `MUSE-Harm_images.zip` only when the manifest approves images. It refuses to overwrite an existing output directory.

Do not commit the authorization manifest: it can contain sensitive evidence
and source-derived IDs. Do not run this workflow or upload its outputs until
the authors have documented redistribution permission for each selected
sample and field, including images. The current repository contains no such
approved manifest and no individual records or image archive.

After an approved manifest exists, a local invocation has this form:

```bash
python data/prepare_authorized_release.py \
  --train /path/to/official/train.jsonl \
  --test /path/to/official/test.jsonl \
  --image-root /path/to/official/images \
  --authorization-manifest /private/path/approved_samples.json \
  --output /private/path/muse_harm_release
```

The private manifest schema is:

```json
{
  "schema_version": 1,
  "approved_by": "author name or role",
  "approved_on": "YYYY-MM-DD",
  "approval_reference": "private citation to the permission record",
  "scope_note": "what this approval covers",
  "source_authorizations": {
    "source-name": "private evidence reference"
  },
  "samples": [
    {
      "sample_id": "canonical ID from the official local split",
      "split": "train",
      "source": "source-name",
      "allow_id": true,
      "allow_text": false,
      "allow_labels": true,
      "allow_image": false
    }
  ]
}
```

Fill the manifest locally from actual approvals. The example selects labels
with the original ID and leaves text and images out. The tool writes
`train_set.json`, `test_set.json`, and `release_manifest.json`. Split counts
in the manifest report the approved subset. Check the coverage and checksums
against the approvals before upload.

When an image archive is authorized, keep it on Google Drive and the JSON
annotations on GitHub. Extract the archive beside the split JSON files so that
their relative `images/` paths resolve. Confirm permission covers the exact
image bytes, including embedded metadata, before sharing.

### Google Drive publication checks

Before adding a public Google Drive link, verify that (1) the intended
`MUSE-Harm_images.zip` opens for a signed-out reader, (2) the downloaded
file is a valid ZIP and its SHA-256 matches `release_manifest.json`, (3) its
sample coverage matches the approved JSON and no unapproved files are present,
and (4) the license/access statement matches the documented source permissions.
Do not create a v1.0 release or claim public dataset availability before those
checks pass. If permission only supports controlled access, publish the actual
request procedure instead of a public download link.
