# MUSE-Harm

**MUSE-Harm: Beyond Harm Detection towards Severity-Aware Multimodal Understanding**

Zexuan Xiong, Runze Sun, Bofei Han, Yu Zheng, Zhenyu Cui, Lei Chen, Jie Zhou, and Jiwen Lu

MUSE-Harm is a benchmark for grading harm in image–text posts. It comprises
17,655 pairs from Reddit, Twitter/X, and H-VLI. Each pair receives separate Safe,
Borderline, or Harmful grades for the text, the image, and the joint post under
a common annotation policy. The joint annotation procedure weighs competing
interpretations through multi-agent adjudication.

The benchmark tracks how the joint grade changes relative to the higher of the
text-only and image-only grades. For example, the caption “Time to take out the
trash” can describe household waste, insult a speaker, or dehumanize a group,
depending on what the image makes it refer to.

![Figure 1. The same caption receives three severity grades under different visual contexts](assets/fig1-motivation.png)

*Figure 1. Visual context changes the reading of the same caption and shows
which distinctions each binary threshold preserves.*

## Key Findings

1. **Binary scoring masks severity errors.** Across 13 systems, screening for
   Borderline or Harmful masks 26.9%–52.6% of three-grade errors. Screening for
   Harmful alone masks 35.0%–59.3%. The two thresholds credit different errors.
2. **Severity shifts are harder to classify.** On the 2,715 shared valid test
   pairs, accuracy is lower on shifted pairs in 38 of 39 system-by-grade
   comparisons after holding the joint reference grade fixed.
3. **Correct unimodal judgments leave a gap in joint understanding.** On the
   2,095 pairs where Qwen3.6-Plus correctly grades both modalities separately,
   joint accuracy drops from 92.3% (1,324/1,434) on unchanged pairs to 41.3%
   (273/661) on shifted pairs. On 344 of its 388 shifted-pair errors (88.7%),
   the joint prediction retains the higher unimodal grade.

![Qwen3.6-Plus joint accuracy, Borderline rescoring, and grade retention](assets/grade-retention.png)

## Dataset and access

| Split | Image–text pairs |
| --- | ---: |
| Train | 14,029 |
| Test | 3,626 |
| Total | 17,655 |

![Harm categories and composition patterns in MUSE-Harm](assets/dataset-distributions.png)

The official split separates posts and preserves the sample IDs originally
used for evaluation. The [split summary](data/split_summary.json) gives
aggregate counts. The [public reproduction files](results/) support offline
reproduction of the three findings.

[Download MUSE-Harm_images.zip from Google Drive](https://drive.google.com/file/d/1WJ5BatCNAMKF43Qy0v9_6dM60k-txzeH/view).
The archive contains all 17,655 benchmark images (9.39 GiB). See the
[data access guide](data/README.md#image-download) for the checksum,
extraction instructions, and annotation access.

The schema below describes the official records. The text-only and image-only
views are graded separately from the complete image–text pair.

| Field | Meaning |
| --- | --- |
| Sample ID | Original identifier, kept consistent across splits and predictions |
| Text and image | Source text and the corresponding image reference |
| Text, image, joint grade | Safe, Borderline, or Harmful for each view |
| Harm category | Primary category for a categorized non-safe pair |
| Composition | Consistent, Text-driven, Image-driven, Escalation, Moderation, or Reversal |

The seven harm categories are Explicit Sexual Content (ESC), Hate Speech (HS),
Personal Abuse (PA), Violence & Gore (VG), Political Extremism (PE), Social
Prejudice (SP), and Sexual Exploitation (SE). The category counts reflect the
10,527 pairs with category labels.

## Setup and reproduction

Python 3.10 or later is sufficient for offline analysis.

```sh
python -m venv .venv
. .venv/bin/activate
python -m pip install -r requirements.txt
python analysis/reproduce_findings.py
python -m unittest discover -s tests -v
```

The analysis reads aggregate tables derived from archived predictions in
`results/`. It recovers the reported ranges of severity errors masked at two
binary thresholds, the fixed-grade comparisons across 13 systems, and the
Qwen3.6-Plus analysis restricted to pairs with two correct unimodal judgments.
The archive contains the reported permutation interval. These commands run
without models, original media, or credentials.
[Analysis details](analysis/REPRODUCE.md)

## Annotation and evaluation

- [Annotation](annotation/adjudication_roles.md) provides the archived prompts
  and a callback-based single-round adjudicator with two advocates and a judge.
- [Evaluation](evaluation/score_predictions.py) scores saved predictions for
  three-grade severity, either binary task, or seven-category classification.
  For three-grade predictions it also rescores the same outputs at both
  binary thresholds. The first flags Borderline and Harmful, and the second
  flags Harmful.
- [Results](results/) contains aggregate evidence for the three findings.
  Rerunning model inference or evaluating the official per-sample test split
  requires separately authorized access to the benchmark inputs.
- [Data](data/) documents the split and requirements for dataset access.

To score a CSV you are authorized to use, supply one row per example with
`sample_id`, `gold`, and `prediction` columns. Leave prediction cells blank
for failed calls to preserve the test-set denominator.

```sh
python -m evaluation.score_predictions predictions.csv --task severity --id-col sample_id
```

## End-to-end example

The [example](examples/run_end_to_end.py) takes a caption and its image,
writes the joint severity prediction and call status to CSV, and runs the
benchmark scorer. The offline demo uses synthetic inputs and fixed mock
predictions to check the pipeline without credentials.

```sh
python examples/run_end_to_end.py --demo --output /tmp/muse-harm-demo/predictions.csv
```

For actual inference, prepare a CSV with `sample_id,gold,text,image_path`
columns. Relative image paths resolve from the CSV directory. An authorized
split JSON can also be used when every selected row has both modalities.
Set `MUSE_HARM_BASE_URL` to the base URL of a compatible vision endpoint,
`MUSE_HARM_MODEL` to its model ID, and `MUSE_HARM_API_KEY` in your local
environment. The script sends both modalities to that endpoint, so use
inputs you are authorized to share with the provider.

```sh
python examples/run_end_to_end.py --input records.csv --output predictions.csv
```

The report includes valid-prediction coverage, three-grade accuracy, macro-F1,
classwise F1, and the errors masked at each binary threshold. Failed calls
remain in the CSV for coverage accounting. To rescore the saved predictions,
run `python -m evaluation.score_predictions predictions.csv --id-col sample_id --status-col status`.

## Citation

```bibtex
@misc{xiong2026museharm,
  title = {{MUSE-Harm}: Beyond Harm Detection towards Severity-Aware Multimodal Understanding},
  author = {Xiong, Zexuan and Sun, Runze and Han, Bofei and Zheng, Yu and
            Cui, Zhenyu and Chen, Lei and Zhou, Jie and Lu, Jiwen},
  year = {2026},
  note = {Manuscript}
}
```

## License and responsible use

The project code is available under the [MIT License](LICENSE). This license
covers the software. Dataset records, images, and third-party material remain
subject to their applicable rights and source terms. See the
[dataset access notes](data/README.md).

The underlying corpus contains potentially offensive or disturbing material,
including hate speech, violence, and sexual content. Review it in a suitable
research environment and respect source terms, privacy, and takedown requests.
The annotations represent a specified moderation policy and include
model-assisted judgments. Use care when generalizing beyond that policy or
the benchmark population.
