from pathlib import Path
import itertools,unittest
from evaluate import decisions,regulator,state,read
HERE=Path(__file__).resolve().parent
class ComparisonTest(unittest.TestCase):
    def test_regulator_equivalence_with_threshold_and_disagreements(self):
        for window in itertools.product((1,9,79,80,90),repeat=3):
            for sensed in (True,False):
                reference=regulator(100,window,sensed)
                self.assertEqual(reference,state('robot_encoder' if sensed else 'camera',100,window))
    def test_early_samples_and_missing_witness(self):
        for peak,w in [(None,[]),(4,[4]*3),(60,[58]),(float('nan'),[60]*3)]:
            self.assertEqual('REVIEW',state('robot_encoder',peak,w))
    def test_common_source_cannot_confirm(self):
        entry={'first_alarm':'21','source':'camera-duplicate','past_peak':100,'g_2':100,'g_1':100,'g_0':100}
        got=decisions(entry)
        self.assertEqual('REVIEW',got['vision_encoder']); self.assertEqual('REVIEW',got['equal_regulator'])
        self.assertEqual('ALARM',got['copied_input_trusted']);self.assertEqual('REVIEW',got['copied_input_checked'])
    def test_episode_universe_and_agreement(self):
        rows=read(HERE/'inputs.csv');self.assertEqual(49,len({r['episode'] for r in rows}))
        for r in rows:
            d=decisions(r)
            self.assertEqual(d['vision_encoder'],d['equal_regulator'])
            if d['vision_encoder']=='ALARM':self.assertEqual('ALARM',d['vision'])
if __name__=='__main__':unittest.main()
