import sys
import unittest
from pathlib import Path
import pandas as pd
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"part1_data_analytics"))
from analyse import probability_analysis
class ProbabilityTests(unittest.TestCase):
 def test_strict_boundary_and_odds(self):
  data=pd.DataFrame({"traffic_volume":[5500,5501,6000,1000],"weather_main":["Clear","Clear","Clouds","Clouds"],"temp":[292,293,291,290]})
  p=probability_analysis(data);self.assertEqual(p["P_congestion"],.5);self.assertEqual(p["P_hot_given_congestion"],.5);self.assertEqual(p["odds_ratio_clear_vs_cloudy"],1)
 def test_zero_denominator(self):
  data=pd.DataFrame({"traffic_volume":[6000,1000],"weather_main":["Clear","Clouds"],"temp":[293,290]})
  self.assertIsNone(probability_analysis(data)["odds_ratio_clear_vs_cloudy"])
if __name__=="__main__":unittest.main()
