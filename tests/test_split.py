import sys
import unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"capstone_part3"))
from common import dataset,preprocessor
class SplitTests(unittest.TestCase):
 def test_chronological_target_free_training(self):
  frame,X,tr,va,te,q=dataset();self.assertFalse((tr&va).any());self.assertFalse((tr&te).any());self.assertFalse((va&te).any())
  self.assertLess(frame.loc[tr,"date_time"].max(),frame.loc[va,"date_time"].min());self.assertLess(frame.loc[va,"date_time"].max(),frame.loc[te,"date_time"].min())
  self.assertNotIn("traffic_volume",X);self.assertNotIn("high_risk",X);self.assertNotIn("congestion_category",X)
  prep=preprocessor();prep.fit(X[tr]);self.assertEqual(prep.named_transformers_["numeric"].named_steps["impute"].statistics_[0],X.loc[tr,"temp"].median());self.assertGreater(X.loc[tr,"temp"].isna().sum(),0)
if __name__=="__main__":unittest.main()
