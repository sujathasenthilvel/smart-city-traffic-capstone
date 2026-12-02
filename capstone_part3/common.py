"""Shared, target-free model feature contract and chronological evaluation data."""
import logging
from pathlib import Path
import numpy as np
import pandas as pd
from sklearn.compose import ColumnTransformer
from sklearn.impute import SimpleImputer
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import OneHotEncoder, StandardScaler

logger = logging.getLogger(__name__)
ROOT = Path(__file__).resolve().parents[1]
HERE = Path(__file__).resolve().parent
SEVERE = {'Snow', 'Thunderstorm', 'Squall'}
VISIBILITY = {'Mist', 'Fog', 'Haze', 'Smoke'}
NUMERIC = ['temp', 'rain_1h', 'snow_1h', 'clouds_all', 'hour_sin', 'hour_cos',
           'weekday_sin', 'weekday_cos', 'is_weekend', 'is_holiday']
CATEGORICAL = ['weather_main']


def features(frame):
    """Available observed conditions; no current traffic or its derivatives."""
    out = frame[NUMERIC[:4] + ['weather_main']].copy()
    dt = pd.to_datetime(frame.date_time)
    for name, values, period in [('hour', dt.dt.hour, 24), ('weekday', dt.dt.day_of_week, 7)]:
        out[name + '_sin'] = np.sin(2*np.pi*values/period)
        out[name + '_cos'] = np.cos(2*np.pi*values/period)
    out['is_weekend'] = dt.dt.day_of_week.ge(5).astype(int)
    out['is_holiday'] = frame.holiday.ne('None').astype(int)
    return out[NUMERIC + CATEGORICAL]


def preprocessor():
    return ColumnTransformer([
        ('numeric', Pipeline([('impute', SimpleImputer(strategy='median')),
                              ('scale', StandardScaler())]), NUMERIC),
        ('weather', OneHotEncoder(handle_unknown='ignore', sparse_output=False), CATEGORICAL)])


def sensor_frame():
    """Hourly observations with invalid raw sensors missing, before learned imputation."""
    frame = pd.read_csv(ROOT / 'capstone_part2/data/hourly_traffic.csv', keep_default_na=False,
                        parse_dates=['date_time']).sort_values('date_time').reset_index(drop=True)
    # Reconstruct raw weather sensors so descriptive, full-data imputations never enter ML.
    raw = pd.read_csv(ROOT / 'Metro_Interstate_Traffic_Volume.csv', keep_default_na=False,
                      parse_dates=['date_time'])
    for col, low, high in [('temp',180,330), ('rain_1h',0,9000), ('snow_1h',0,np.inf), ('clouds_all',0,100)]:
        sensor = pd.to_numeric(raw[col], errors='coerce')
        raw[col] = sensor.where(np.isfinite(sensor) & sensor.between(low, high))
        group = raw.groupby('date_time')[col]
        values = group.median() if col == 'temp' else group.max()
        frame[col] = frame.date_time.map(values)
    return frame


def dataset():
    frame = sensor_frame()
    train = frame.date_time.lt('2016-01-01')
    validation = frame.date_time.ge('2016-01-01') & frame.date_time.lt('2017-01-01')
    test = frame.date_time.ge('2017-01-01')
    assert train.any() and validation.any() and test.any()
    q = frame.loc[train, 'traffic_volume'].quantile([.25,.5,.75]).to_numpy()
    category = np.select([frame.traffic_volume.le(q[0]), frame.traffic_volume.le(q[1]),
                          frame.traffic_volume.le(q[2])], ['Low','Medium','High'], default='Severe')
    frame['congestion_category'] = category
    frame['high_risk'] = (pd.Series(category).isin(['High','Severe']) &
                         frame.weather_main.isin(SEVERE | VISIBILITY)).astype(int)
    logger.info('Chronological split train=%s validation=%s test=%s', train.sum(), validation.sum(), test.sum())
    return frame, features(frame), train, validation, test, q
