"""Descriptive features; model training must refit learned statistics on training only."""
import logging
import numpy as np
import pandas as pd

logger = logging.getLogger(__name__)
SEVERE_WEATHER = {'Snow', 'Thunderstorm', 'Squall'}
LOW_VISIBILITY = {'Mist', 'Fog', 'Haze', 'Smoke'}


def engineer(df):
    """Return a new frame and metadata for descriptive, full-data transformations."""
    logger.info('Feature engineering input shape=%s', df.shape)
    out = df.copy()
    dt = pd.to_datetime(out['date_time'])
    out['hour'] = dt.dt.hour
    out['day_of_week'] = dt.dt.day_of_week
    out['is_weekend'] = (out['day_of_week'] >= 5).astype(int)
    for column, period in [('hour', 24), ('day_of_week', 7)]:
        out[column + '_sin'] = np.sin(2 * np.pi * out[column] / period)
        out[column + '_cos'] = np.cos(2 * np.pi * out[column] / period)
    out['temperature_c'] = out['temp'] - 273.15
    out['is_holiday'] = out['holiday'].ne('None').astype(int)
    out['is_low_visibility'] = out['weather_main'].isin(LOW_VISIBILITY).astype(int)
    out['is_severe_weather'] = out['weather_main'].isin(SEVERE_WEATHER).astype(int)
    out['fixed_traffic_category'] = np.select(
        [out.traffic_volume < 4500, out.traffic_volume <= 5500], ['Low', 'Medium'], default='High')
    q = out.traffic_volume.quantile([.25, .5, .75]).to_numpy()
    logger.debug('Descriptive traffic quartiles=%s', q.tolist())
    out['descriptive_congestion_category'] = np.select(
        [out.traffic_volume <= q[0], out.traffic_volume <= q[1], out.traffic_volume <= q[2]],
        ['Low', 'Medium', 'High'], default='Severe')
    out['descriptive_high_risk_proxy'] = (
        out.descriptive_congestion_category.isin(['High', 'Severe']) &
        (out.is_severe_weather.eq(1) | out.is_low_visibility.eq(1))).astype(int)
    metadata = {'scope': 'Full hourly data, descriptive use only; refit on training for ML',
                'quartiles': q.tolist(), 'scaling': {}, 'severe_weather': sorted(SEVERE_WEATHER),
                'low_visibility': sorted(LOW_VISIBILITY)}
    for col in ['temp', 'clouds_all']:
        mean, std = float(out[col].mean()), float(out[col].std(ddof=0))
        out[col + '_descriptive_z'] = (out[col] - mean) / (std if std else 1)
        metadata['scaling'][col] = {'mean': mean, 'std': std}
        logger.debug('%s mean=%s std=%s', col, mean, std)
    weather = pd.get_dummies(out.weather_main, prefix='weather', dtype=int)
    out = pd.concat([out, weather], axis=1)
    logger.info('Feature engineering output shape=%s', out.shape)
    return out, metadata
