# Dataset files

The per-sample MUSE-Harm split files and image archive are not included in this
release draft. The official local split was verified (14,029 training pairs and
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
