import csv
import unittest
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]
class AggregateTests(unittest.TestCase):
    def test_borderline_counts_and_no_identifiers(self):
        with (ROOT/'results'/'borderline.csv').open() as f: rows=list(csv.DictReader(f))
        self.assertEqual(sum(sum(int(r[x]) for x in ('S','B','H')) for r in rows),637)
        self.assertEqual(set(rows[0]), {'M','S','B','H'})
        self.assertEqual(sum(int(r[r['M']]) for r in rows),502)
    def test_severity_helpers(self):
        import sys; sys.path.insert(0,str(ROOT))
        from evaluation.severity import maximum, threshold_score
        self.assertEqual(maximum('Safe','Borderline'),'Borderline')
        self.assertTrue(threshold_score('Borderline','Harmful',1))
        self.assertFalse(threshold_score('Borderline','Harmful',2))
if __name__ == '__main__': unittest.main()
