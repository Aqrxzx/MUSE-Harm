# MUSE-Harm

**MUSE-Harm: Beyond Harm Detection towards Severity-Aware Multimodal Understanding**

Zexuan Xiong, Runze Sun, Bofei Han, Yu Zheng, Zhenyu Cui, Lei Chen, Jie Zhou, and Jiwen Lu

MUSE-Harm is a benchmark of 17,655 image–text posts from Reddit, Twitter/X, and H-VLI.
It grades the text, image, and joint post separately as Safe, Borderline, or Harmful
to measure how combining modalities changes harm severity.

![Figure 1. The same caption receives three severity grades under different visual contexts](assets/fig1-motivation.png)

## Dataset

| Download | Image–text pairs |
| --- | ---: |
| [Training split](data/train_set.json) | 14,029 |
| [Test split](data/test_set.json) | 3,626 |
| [Image archive (9.39 GiB)](https://drive.google.com/file/d/1WJ5BatCNAMKF43Qy0v9_6dM60k-txzeH/view) | 17,655 |

Extract the archive into `data/` so that each JSON record's `image` path
resolves relative to its split file. See the [dataset guide](data/README.md)
for the layout, schema, and checksums.

## Reproduction and evaluation

Run from the repository root with Python 3.10 or later.

```sh
python analysis/reproduce_findings.py
python -m unittest discover -s tests -v
python examples/run_end_to_end.py --demo --output /tmp/muse-harm-demo/predictions.csv
python -m evaluation.score_predictions /tmp/muse-harm-demo/predictions.csv --task severity --id-col sample_id --status-col status
```

The [aggregate analysis](analysis/REPRODUCE.md) reproduces the three paper findings.
The demo uses synthetic inputs and mock predictions.

1. Binary scoring masks 26.9%–52.6% of three-grade errors at the Borderline-or-Harmful threshold and 35.0%–59.3% at the Harmful-only threshold.
2. On 2,715 shared valid test pairs, joint accuracy is lower on shifted pairs in 38 of 39 comparisons within the same reference grade across systems.
3. When Qwen3.6-Plus grades both modalities correctly in isolation (2,095 pairs), joint accuracy is 92.3% (1,324/1,434) on unchanged pairs and 41.3% (273/661) on shifted pairs. Its joint prediction retains the higher unimodal grade in 344 of 388 shifted-pair errors (88.7%).

The [annotation guide](annotation/adjudication_roles.md) describes the prompts
and how to use the single-round adjudicator. For live inference with a compatible
vision endpoint, set `MUSE_HARM_BASE_URL`, `MUSE_HARM_MODEL`, and
`MUSE_HARM_API_KEY` in your environment. The command below sends the test
images and text to that endpoint.

```sh
python examples/run_end_to_end.py --input data/test_set.json --output predictions.csv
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

The [MIT License](LICENSE) covers the code. Dataset text and images are
subject to their applicable rights and source terms. The dataset contains
potentially offensive or disturbing material, including hate speech, violence,
and sexual content.
