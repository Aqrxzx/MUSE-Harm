# Dataset files

Sample-level JSON annotations and the image archive remain pending clearance. The official local split was verified (14,029 training pairs and
3,626 test pairs; 17,655 total), but the source-specific redistribution rights
and the public-release implications of source-derived post identifiers have not
been documented as cleared. The corpus combines Reddit, Twitter/X, and H-VLI
material, and the image files have mixed provenance. No individual sample IDs,
post IDs, text, URLs, images, or per-sample labels are provided here pending
that clearance.

The aggregate split counts in `split_summary.json` are included for reference.
This summary is not sufficient to reproduce per-sample evaluation. Once rights
and release scope are confirmed, the exact official train/test records can be
prepared without changing sample IDs or split assignments.

## Authorized access workflow

Contact the authors through the paper for the current access procedure and
identify which source collections your study requires. The original sources
and their access terms remain relevant for any independently obtained items.
The upstream [H-VLI repository](https://github.com/Sayur1n/H-VLI) provides
its own attribution, dataset access, and source restrictions. Reddit and X
material is subject to the respective platform terms and any applicable
rights held by the original creators.

When the authors provide an authorized distribution, retain the original
train/test assignment and sample IDs. Keep separately obtained images outside
Git and resolve their paths using the authorized mapping. A per-sample
evaluation uses the image paired with each sample ID and its reference grade;
neither split should be reconstructed from the aggregate figures. The
offline Findings script can be used directly with the aggregate files in
this repository.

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

There is no Google Drive link until an authorized archive has actually been
uploaded. Before adding a link to the README, verify that (1) the link opens
the intended `MUSE-Harm_images.zip` for a signed-out reader, (2) the downloaded
file is a valid ZIP and its SHA-256 matches `release_manifest.json`, (3) its
sample coverage matches the approved JSON and no unapproved files are present,
and (4) the license/access statement matches the documented source permissions.
Do not create a v1.0 release or claim public dataset availability before those
checks pass. If permission only supports controlled access, publish the actual
request procedure instead of a public download link.
