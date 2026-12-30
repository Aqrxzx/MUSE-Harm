import csv
import unittest
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
def rows(name):
    with (ROOT/'results'/name).open() as f: return list(csv.DictReader(f))
class FindingsTests(unittest.TestCase):
    def test_f1_threshold_ranges(self):
        r=rows('joint_scores.csv')
        self.assertEqual(len(r),13)
        self.assertAlmostEqual(min(int(x['masked1'])/int(x['errors']) for x in r),.26897568165)
        self.assertAlmostEqual(max(int(x['masked2'])/int(x['errors']) for x in r),.59268098647)
    def test_f2_cells(self):
        r=rows('systems.csv')
        self.assertEqual(len(r),39)
        self.assertEqual(sum(int(x['ok1'])/int(x['n1']) < int(x['ok0'])/int(x['n0']) for x in r),38)
    def test_f3_counts(self):
        r=rows('cohort.csv')
        self.assertEqual(sum(int(x['n0']) for x in r),1434)
        self.assertEqual(sum(int(x['ok0']) for x in r),1324)
        self.assertEqual(sum(int(x['n1']) for x in r),661)
        self.assertEqual(sum(int(x['ok1']) for x in r),273)
        p=next(x for x in rows('controls.csv') if x['scope']=='permutation')
        self.assertEqual((p['observed'],p['denom']),('344','388'))
if __name__=='__main__': unittest.main()
