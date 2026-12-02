import sys
import unittest
from pathlib import Path
import pandas as pd
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"capstone_part2"))
from pipeline import clean,hourly_view,validate_schema
from feature_engineering import engineer

def records():
 return pd.DataFrame(dict(holiday=["None"]*4,temp=[280,290,300,0],rain_1h=[0,1,2,9831.3],snow_1h=[0]*4,clouds_all=[0,20,40,60],weather_main=["Clear","Clouds","Snow","Fog"],weather_description=["clear","clouds","snow","fog"],date_time=pd.date_range("2017-01-01",periods=4,freq="h").astype(str),traffic_volume=[4499,4500,5500,5501]))
class CleaningTests(unittest.TestCase):
 def test_schema_first(self):
  with self.assertRaisesRegex(ValueError,"Missing required"):validate_schema(pd.DataFrame({"temp":[0]}))
 def test_monthly_sensor_repair(self):
  result,audit=clean(records());self.assertEqual(result.temp.iloc[3],290);self.assertEqual(result.rain_1h.iloc[3],1);self.assertEqual(audit["changes"]["temp_imputed"],1)
 def test_hourly_counts_and_boundaries(self):
  source=records();source=pd.concat([source,source.iloc[[0]].assign(weather_main="Mist")],ignore_index=True)
  result,audit=clean(source);hourly,_=hourly_view(result);self.assertEqual(len(hourly),4)
  out,_=engineer(hourly);self.assertEqual(out.fixed_traffic_category.tolist(),["Low","Medium","Medium","High"])
 def test_conflicting_targets_fail(self):
  source=records();source=pd.concat([source,source.iloc[[0]].assign(traffic_volume=999)],ignore_index=True)
  result,_=clean(source)
  with self.assertRaisesRegex(ValueError,"Conflicting"):hourly_view(result)
 def test_exact_duplicate_removal(self):
  source=records();result,audit=clean(pd.concat([source,source.iloc[[0]]],ignore_index=True));self.assertEqual(len(result),4);self.assertEqual(audit["changes"]["exact_duplicates_removed"],1)
if __name__=="__main__":unittest.main()
