import contextlib
import io
import sys
import unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"capstone_part2"))
from mini_app import LoggedArgumentParser,query
from test_cleaning import records
from pipeline import clean,hourly_view
from feature_engineering import engineer
class CliTests(unittest.TestCase):
 def test_three_queries(self):
  data,_=clean(records());hourly,_=hourly_view(data);features,_=engineer(hourly)
  self.assertIn("mean",query(features,"hourly"));self.assertIn("Weekend",query(features,"compare"));self.assertIn("5501",query(features,"high",threshold=5500))
 def test_malformed_date(self):
  data,_=clean(records());hourly,_=hourly_view(data)
  with self.assertRaises(ValueError):query(hourly,"lookup",date="not a date")
 def test_invalid_numeric_argument_logs(self):
  parser=LoggedArgumentParser();parser.add_argument("--threshold",type=int)
  with self.assertLogs("mini_app",level="ERROR"),contextlib.redirect_stderr(io.StringIO()):
   with self.assertRaises(SystemExit) as exc:parser.parse_args(["--threshold","bad"])
  self.assertEqual(exc.exception.code,2)
if __name__=="__main__":unittest.main()
