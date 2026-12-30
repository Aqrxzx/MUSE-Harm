# MUSE-Harm

**MUSE-Harm: Beyond Harm Detection towards Severity-Aware Multimodal Understanding**

Zexuan Xiong, Runze Sun, Bofei Han, Yu Zheng, Zhenyu Cui, Lei Chen, Jie Zhou, and Jiwen Lu

MUSE-Harm is a benchmark for grading harm in image–text posts. It comprises
17,655 pairs from Reddit, Twitter/X, and H-VLI. Each pair receives separate Safe,
Borderline, or Harmful grades for the text, the image, and the joint post under
a common annotation policy. The joint annotation procedure weighs competing
interpretations through multi-agent adjudication.

The benchmark measures how often the joint grade differs from the higher of
the two unimodal grades. Across 13 evaluated systems, accuracy is lower on
shifted pairs in 38 of 39 comparisons at a fixed joint grade. On the 2,095
pairs on which Qwen3.6-Plus correctly grades both modalities in isolation, its
joint accuracy is 92.3% without a shift and 41.3% with a shift.

![Harm categories and composition patterns in MUSE-Harm](assets/dataset-distributions.png)

## Dataset and access

| Split | Image–text pairs |
| --- | ---: |
| Train | 14,029 |
| Test | 3,626 |
| Total | 17,655 |

The official split separates posts and preserves the sample IDs originally
used for evaluation. The [split summary](data/split_summary.json) gives
aggregate counts. See the [dataset access notes](data/README.md) for the
release scope and source restrictions. For a research access inquiry, contact
the authors through the paper. Sample-level files and the image archive are
pending clearance.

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

![Qwen3.6-Plus joint accuracy, Borderline rescoring, and grade retention](assets/grade-retention.png)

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
