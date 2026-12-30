# Offline aggregate reproduction

From the repository root, run:

```sh
python analysis/reproduce_findings.py
python -m unittest discover -s tests -v
```

The script reads only anonymized, aggregate CSVs in `results/`. It does not read images, text, per-example predictions, or internal project paths; it performs no model calls, training, or new statistical simulations. The permutation interval is the archived 1,000-draw result, not rerun by the release script. `systems.csv` compares shifted and unchanged cases at fixed joint reference grade across 13 systems (39 model-by-grade cells). `cohort.csv`, `shift_direction.csv`, `controls.csv`, and `thresholds.csv` contain aggregate Qwen3.6-Plus analyses; subgroup denominators must not be confused with the full test-set size or overall model performance. Binary threshold `k=1` treats Borderline/Harmful as positive; `k=2` treats Harmful as positive.
