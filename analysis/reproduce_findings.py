#!/usr/bin/env python3
"""Reproduce the three paper Findings from anonymized, aggregate official outputs.
No record-level samples, model inference, training, or new randomization is used.
"""
from pathlib import Path
import csv
ROOT = Path(__file__).resolve().parents[1]
def read(name):
    with (ROOT/'results'/name).open(newline='') as f: return list(csv.DictReader(f))
def main():
    # Finding 1: hidden severity errors at both ordinal binary thresholds.
    scores=read('joint_scores.csv')
    for k in (1,2):
        vals=[int(r[f'masked{k}'])/int(r['errors']) for r in scores]
        print(f'Finding 1, threshold k={k}: masked severity errors across {len(vals)} systems = {min(vals):.1%}–{max(vals):.1%}')
    # Finding 2: within-reference-grade accuracy on unchanged vs shifted cases.
    systems=read('systems.csv')
    cells=[(r['model'],r['grade'],int(r['ok0'])/int(r['n0']),int(r['ok1'])/int(r['n1'])) for r in systems]
    lower=[x for x in cells if x[3]<x[2]]
    same=[x for x in cells if x[3]>=x[2]]
    print(f'Finding 2: shifted accuracy lower in {len(lower)}/{len(cells)} model-by-grade cells; exception(s): ' + ', '.join(f'{m} ({g})' for m,g,_,_ in same))
    # Finding 3: Qwen3.6-Plus C cohort aggregate and observed retention permutation summary.
    cohort=read('cohort.csv')
    n0=sum(int(r['n0']) for r in cohort); ok0=sum(int(r['ok0']) for r in cohort)
    n1=sum(int(r['n1']) for r in cohort); ok1=sum(int(r['ok1']) for r in cohort)
    print(f'Finding 3: both unimodal correct, unchanged {ok0}/{n0}={ok0/n0:.1%}; shifted {ok1}/{n1}={ok1/n1:.1%}')
    shifts=[r for r in read('shift_direction.csv') if r['reference']=='maximum' and r['sign']!='0']
    n_shift=sum(int(r['n']) for r in shifts); correct_shift=sum(int(r['correct']) for r in shifts)
    retained_error=sum(int(r['retained']) for r in shifts)
    errors=n_shift-correct_shift
    print(f'  shifted pairs: correct {correct_shift}/{n_shift}={correct_shift/n_shift:.1%}; errors retaining maximum grade {retained_error}/{errors}={retained_error/errors:.1%}')
    p=next(r for r in read('controls.csv') if r['scope']=='permutation')
    print(f'  archived permutation control: observed retention {float(p["rate"]):.1%}, central 95% interval {float(p["q025"]):.1%}–{float(p["q975"]):.1%} (n={p["denom"]} errors; no rerun)')
    b=read('thresholds.csv')
    total=sum(int(r['n']) for r in b)
    print(f'  Borderline-reference selected cohort: n={total}; rows are max-unimodal grade, columns predicted S/B/H:')
    for r in b:
        print(f"    M={r['M']}: {r['pred_S']}/{r['n']}, {r['pred_B']}/{r['n']}, {r['pred_H']}/{r['n']}")
    print('  Threshold rescoring uses the same three-grade outputs:')
    for r in b:
        denom=int(r['n']); safe=int(r['M']=='S'); harmful=int(r['M']=='H')
        if r['M']=='S': print(f"    max grade Safe, k=2: {int(r['correct_k2'])}/{denom}={int(r['correct_k2'])/denom:.1%}")
        if r['M']=='H': print(f"    max grade Harmful, k=1: {int(r['correct_k1'])}/{denom}={int(r['correct_k1'])/denom:.1%}")
if __name__=='__main__': main()
