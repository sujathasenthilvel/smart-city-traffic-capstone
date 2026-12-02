import hashlib
import json
import sys
import unittest
from pathlib import Path
import joblib
import numpy as np
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/"capstone_part3"))
from common import dataset,features
class ModelTests(unittest.TestCase):
 def test_saved_models_match_hashes(self):
  for row in json.loads((ROOT/"capstone_part3/outputs/model_registry.json").read_text(encoding="utf-8")):
   self.assertEqual(hashlib.sha256((ROOT/"capstone_part3"/row["path"]).read_bytes()).hexdigest(),row["sha256"])
 def test_shap_reconstruction(self):
  x=json.loads((ROOT/"capstone_part3/outputs/shap_validation.json").read_text(encoding="utf-8"));self.assertLess(x["maximum_additivity_gap"],x["tolerance"])
 def test_saved_model_predicts_finite_values(self):
  frame,X,tr,va,te,q=dataset();model=joblib.load(ROOT/"capstone_part3/models/random_forest_regressor.joblib");self.assertTrue(np.isfinite(model.predict(X[te].head(10))).all())
if __name__=="__main__":unittest.main()
