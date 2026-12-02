import contextlib
import io
import json
import sys
import unittest
from pathlib import Path
from fastapi.testclient import TestClient
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/"capstone_part3"))
from api import app
from common import dataset
from recommend import recommend,argument_parser,training_reference
from simulate import monitor
class DeploymentTests(unittest.TestCase):
 def test_api_valid_and_invalid(self):
  payload=json.loads((ROOT/"capstone_part3/outputs/api_evidence.json").read_text(encoding="utf-8"))["valid_request"]
  with TestClient(app) as c:
   self.assertEqual(c.get("/health").status_code,200);self.assertEqual(c.post("/predict",json=payload).status_code,200)
   for bad in [{**payload,"temp":0},{**payload,"date_time":"bad"},{**payload,"unexpected":1}]:self.assertEqual(c.post("/predict",json=bad).status_code,422)
 def test_monitor_controls(self):
  frame,X,tr,va,te,q=dataset();ref=X[va].head(100);shift=ref.copy();shift["temp"]+=50
  self.assertEqual(monitor(ref,ref,100,100)["status"],"PASS");self.assertEqual(monitor(ref,shift,100,100)["status"],"ALERT")
 def test_recommendation_support_and_raw_sensors(self):
  result=recommend(start=7,end=12,limit=1);self.assertEqual(len(result["windows"]),1);window=result["windows"][0];self.assertTrue(7<=window["start_hour"]<12);self.assertGreaterEqual(window["observed_hours"],20);self.assertEqual(training_reference().temp.isna().sum(),10)
  with self.assertRaises(ValueError):recommend(weather="Unsupported")
 def test_cli_limit_and_errors(self):
  self.assertEqual(argument_parser().parse_args(["--limit","1"]).limit,1)
  for args in [["--limit","0"],["--start","noon"],["--day-type","Wrong"]]:
   out,err=io.StringIO(),io.StringIO()
   with self.assertLogs("recommend",level="ERROR"),contextlib.redirect_stdout(out),contextlib.redirect_stderr(err):
    with self.assertRaises(SystemExit) as exc:argument_parser().parse_args(args)
   self.assertEqual(exc.exception.code,2);self.assertEqual(out.getvalue(),"");self.assertIn("usage:",err.getvalue())
 def test_portability_evidence(self):
  result=json.loads((ROOT/"capstone_part3/outputs/tracking_portability.json").read_text(encoding="utf-8"));self.assertEqual(result["status"],"PASS");self.assertEqual(len(result["run_artifacts"]),5);self.assertGreaterEqual(result["native_model_manifests_checked"],4)
if __name__=="__main__":unittest.main()
