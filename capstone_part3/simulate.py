"""Run API requests, controlled drift alerts and model-backed recommendation examples."""
import json
import logging
import sys
import numpy as np
import pandas as pd
import joblib
from scipy.stats import ks_2samp
from fastapi.testclient import TestClient
from common import ROOT,HERE,dataset
from api import app
from recommend import recommend
sys.path.insert(0,str(ROOT/'capstone_part2'))
from pipeline import configure_logging
logger=logging.getLogger(__name__)


def monitor(reference,batch,reference_mae,batch_mae):
    """Explicit educational thresholds; distributions are not actual production traffic."""
    per_feature={col:float(ks_2samp(reference[col].dropna(),batch[col].dropna()).statistic)
                 for col in ['temp','rain_1h','clouds_all']}
    error_alert=batch_mae > reference_mae*1.25
    drift_alert=any(v>.2 for v in per_feature.values())
    return {'status':'ALERT' if error_alert or drift_alert else 'PASS','KS_statistics':per_feature,
            'KS_threshold':.2,'reference_MAE':float(reference_mae),'batch_MAE':float(batch_mae),
            'MAE_alert_threshold':float(reference_mae*1.25),'error_alert':bool(error_alert),'feature_alert':bool(drift_alert)}


def run():
    frame,X,tr,va,te,q=dataset()
    contract=json.loads((HERE/'outputs/model_contract.json').read_text(encoding="utf-8"))
    model=joblib.load(HERE/'models'/(contract['regression_model']+'.joblib'))
    ref=X[va].sample(1000,random_state=42)
    reference_mae=float(np.abs(model.predict(ref)-frame.loc[ref.index,'traffic_volume']).mean())
    normal=monitor(ref,ref.copy(),reference_mae,reference_mae)
    shifted=ref.copy();shifted['temp']=shifted.temp+25;shifted['clouds_all']=100
    shifted_mae=float(np.abs(model.predict(shifted)-frame.loc[ref.index,'traffic_volume']).mean())
    alert=monitor(ref,shifted,reference_mae,shifted_mae)
    actual=X[te].sample(1000,random_state=42)
    actual_mae=float(np.abs(model.predict(actual)-frame.loc[actual.index,'traffic_volume']).mean())
    actual_result=monitor(ref,actual,reference_mae,actual_mae)
    evidence={'normal_control':normal,'synthetically_shifted_control':alert,'historical_holdout':actual_result,
              'scope':'Simulated offline batches, not a running production monitor; shifted labels retained only for stress testing.'}
    assert normal['status']=='PASS' and alert['status']=='ALERT'
    (HERE/'outputs/monitoring.json').write_text(json.dumps(evidence,indent=2))
    for label,result in evidence.items():
        if isinstance(result,dict):
            (logger.warning if result['status']=='ALERT' else logger.info)('Monitoring %s=%s',label,result['status'])
    examples=[]
    for day in ['Weekday','Weekend']:
        examples.append(recommend(day,start=7,end=20))
    (HERE/'outputs/recommendations.json').write_text(json.dumps(examples,indent=2))
    with TestClient(app) as client:
        row=frame[te].iloc[0]
        payload={key:(str(row[key]) if key in ['date_time','weather_main','holiday'] else float(row[key])) for key in
                 ['date_time','temp','rain_1h','snow_1h','clouds_all','weather_main','holiday']}
        healthy=client.get('/health');valid=client.post('/predict',json=payload)
        malformed=client.post('/predict',json={**payload,'date_time':'bad-date'})
        invalid=client.post('/predict',json={**payload,'temp':0})
        assert [healthy.status_code,valid.status_code,malformed.status_code,invalid.status_code]==[200,200,422,422]
        (HERE/'outputs/api_evidence.json').write_text(json.dumps({'health':healthy.json(),'valid_request':payload,
              'valid_response':valid.json(),'malformed_date_status':malformed.status_code,'invalid_sensor_status':invalid.status_code,
              'test_mode':'FastAPI in-process ASGI TestClient, no externally hosted service'},indent=2))
    logger.info('API, monitoring and recommendation simulations completed')


if __name__=='__main__':
    configure_logging(HERE/'simulation.log')
    try:run()
    except Exception:logger.exception('Simulation failed');sys.exit(1)
