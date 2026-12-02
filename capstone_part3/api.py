"""Local FastAPI deployment simulation for versioned demand estimation."""
import json
import logging
from functools import lru_cache
from typing import Literal
import joblib
import pandas as pd
from fastapi import FastAPI, HTTPException
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from pydantic import BaseModel, Field, ConfigDict
from common import HERE, features

logger=logging.getLogger(__name__)
app=FastAPI(title='Historical corridor traffic estimator',version='1.0')


@app.exception_handler(RequestValidationError)
async def validation_error(request,exc):
    logger.warning('Rejected invalid prediction request: %s',exc.errors())
    return JSONResponse(status_code=422,content={'detail':'Invalid input schema or sensor range; consult /docs.'})


class TrafficInput(BaseModel):
    model_config=ConfigDict(extra='forbid',allow_inf_nan=False)
    date_time:str
    temp:float=Field(ge=180,le=330)
    rain_1h:float=Field(ge=0,le=9000)
    snow_1h:float=Field(ge=0)
    clouds_all:float=Field(ge=0,le=100)
    weather_main:Literal['Clear','Clouds','Mist','Rain','Snow','Drizzle','Haze','Thunderstorm','Fog','Smoke','Squall']
    holiday:str='None'


@lru_cache(maxsize=1)
def load():
    contract=json.loads((HERE/'outputs/model_contract.json').read_text(encoding="utf-8"))
    return joblib.load(HERE/'models'/(contract['regression_model']+'.joblib')),contract


@app.get('/health')
def health():
    _,contract=load()
    return {'status':'PASS','model_version':contract['regression_model']+'-v1'}


@app.post('/predict')
def predict(request:TrafficInput):
    try:
        data=pd.DataFrame([request.model_dump()])
        pd.to_datetime(data.date_time,format='%Y-%m-%d %H:%M:%S',errors='raise')
        model,contract=load()
        value=float(model.predict(features(data))[0])
        logger.info('Prediction served model=%s datetime=%s',contract['regression_model'],request.date_time)
        return {'estimated_vehicles_per_hour':max(0,value),'model_version':contract['regression_model']+'-v1',
                'scope':contract['prediction_scope']}
    except ValueError as exc:
        logger.warning('Invalid prediction input: %s',exc)
        raise HTTPException(status_code=422,detail='Invalid date_time; expected YYYY-MM-DD HH:MM:SS') from exc
