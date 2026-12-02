"""Validate and clean the supplied CSV; retain both weather rows and hourly grain."""
import argparse
import hashlib
import json
import logging
from pathlib import Path
import sys
import numpy as np
import pandas as pd

logger = logging.getLogger(__name__)
ROOT = Path(__file__).resolve().parents[1]
EXPECTED = ['holiday', 'temp', 'rain_1h', 'snow_1h', 'clouds_all',
            'weather_main', 'weather_description', 'date_time', 'traffic_volume']
WEATHER_PRIORITY = ['Squall', 'Thunderstorm', 'Snow', 'Fog', 'Smoke', 'Haze',
                    'Mist', 'Rain', 'Drizzle', 'Clouds', 'Clear', 'Unknown']


def configure_logging(path, debug=False):
    """Call only from an entry point; never configure handlers during import."""
    Path(path).parent.mkdir(parents=True, exist_ok=True)
    logging.basicConfig(level=logging.DEBUG if debug else logging.INFO,
                        format='%(asctime)s %(levelname)s %(name)s %(message)s',
                        handlers=[logging.StreamHandler(), logging.FileHandler(path, encoding='utf-8')],
                        force=True)
    logging.getLogger('matplotlib').setLevel(logging.WARNING)


def validate_schema(df):
    missing = sorted(set(EXPECTED) - set(df.columns))
    if missing:
        raise ValueError(f'Missing required columns: {missing}')
    logger.info('Schema validated: all %s expected columns present', len(EXPECTED))


def clean(df):
    """Monthly medians are descriptive repairs, not a fitted model preprocessing step."""
    validate_schema(df)
    out = df[EXPECTED].copy()
    audit = {'raw_rows': len(out), 'missing_before': {}, 'changes': {}}
    for col in EXPECTED:
        audit['missing_before'][col] = int((out[col].isna() | out[col].astype(str).str.strip().eq('')).sum())
    for col in ['holiday', 'weather_main', 'weather_description']:
        before = out[col].copy()
        out[col] = out[col].astype('string').str.strip().str.replace(r'\s+', ' ', regex=True)
        if col == 'weather_main':
            out[col] = out[col].str.title()
        if col == 'weather_description':
            out[col] = out[col].str.lower()
        replacement = 'None' if col == 'holiday' else 'Unknown'
        out[col] = out[col].fillna(replacement).replace('', replacement)
        changed = int(before.fillna('<NA>').astype(str).ne(out[col].astype(str)).sum())
        audit['changes'][col + '_standardised'] = changed
        if changed:
            logger.warning('Modified %s rows: standardised %s', changed, col)
        else:
            logger.info('Category check %s: no changes needed', col)
    dates = pd.to_datetime(out.date_time, format='%Y-%m-%d %H:%M:%S', errors='coerce')
    bad = dates.isna()
    audit['changes']['invalid_dates_dropped'] = int(bad.sum())
    if bad.any():
        logger.warning('Dropped %s rows: unparseable date_time', bad.sum())
    out = out.loc[~bad].copy()
    out['date_time'] = dates.loc[~bad]
    duplicate = out.duplicated()
    audit['changes']['exact_duplicates_removed'] = int(duplicate.sum())
    if duplicate.any():
        logger.warning('Dropped %s rows: exact duplicates', duplicate.sum())
    out = out.loc[~duplicate].copy()
    ranges = {'temp': (180, 330), 'rain_1h': (0, 9000),
              'snow_1h': (0, float('inf')), 'clouds_all': (0, 100)}
    for col, (low, high) in ranges.items():
        values = pd.to_numeric(out[col], errors='coerce').replace([np.inf, -np.inf], np.nan)
        invalid = values.isna() | (values < low) | (values > high)
        values = values.mask(invalid)
        fallback = values.median()
        if pd.isna(fallback):
            raise ValueError(f'No valid values for {col}; median imputation impossible')
        months = out.date_time.dt.month
        for month in sorted(months.unique()):
            group = months.eq(month)
            fill = values[group].median()
            if pd.isna(fill):
                fill = fallback
                logger.warning('Month %s %s: no valid readings; using global median', month, col)
            values.loc[group & invalid] = fill
        out[col] = values
        count = int(invalid.sum())
        audit['changes'][col + '_imputed'] = count
        if count:
            logger.warning('Imputed %s rows: %s missing/nonfinite/outside [%s,%s], monthly median', count, col, low, high)
        else:
            logger.info('Validated %s: no imputation needed', col)
    target = pd.to_numeric(out.traffic_volume, errors='coerce')
    bad = target.isna() | ~np.isfinite(target) | (target < 0) | (target % 1 != 0)
    audit['changes']['invalid_target_dropped'] = int(bad.sum())
    if bad.any():
        logger.warning('Dropped %s rows: invalid traffic target; target not imputed', bad.sum())
    out = out.loc[~bad].copy()
    out['traffic_volume'] = target.loc[~bad].astype(int)
    if out.empty:
        raise ValueError('No usable records remain')
    out = out.sort_values('date_time', kind='stable').reset_index(drop=True)
    audit['clean_observation_rows'] = len(out)
    return out, audit


def hourly_view(observations):
    counts = observations.groupby('date_time').traffic_volume.nunique()
    if (counts > 1).any():
        raise ValueError('Conflicting traffic counts for the same timestamp; review source before aggregation')
    priority = {name: i for i, name in enumerate(WEATHER_PRIORITY)}
    work = observations.assign(_priority=observations.weather_main.map(priority).fillna(99))
    selected = work.sort_values(['date_time', '_priority', 'weather_description']).drop_duplicates('date_time')
    hourly = selected[EXPECTED].copy().set_index('date_time')
    groups = observations.groupby('date_time')
    hourly['temp'] = groups.temp.median()
    for col in ['rain_1h', 'snow_1h', 'clouds_all']:
        hourly[col] = groups[col].max()
    # Holiday labels can occur on only one hour of their calendar date.
    holiday_rows = observations[observations.holiday.ne('None')]
    holiday_by_date = holiday_rows.groupby(holiday_rows.date_time.dt.date).holiday.agg(
        lambda values: '; '.join(sorted(set(values))))
    hourly = hourly.reset_index().sort_values('date_time').reset_index(drop=True)
    hourly['holiday'] = hourly.date_time.dt.date.map(holiday_by_date).astype('string').fillna('None')
    multiplicity = groups.size().rename('observation_rows').reset_index()
    logger.info('Hourly view: %s observations -> %s unique timestamps', len(observations), len(hourly))
    return hourly, multiplicity


def run(raw_path, output):
    from feature_engineering import engineer
    from visualizations import save_charts
    df = pd.read_csv(raw_path, keep_default_na=False)
    logger.info('Loaded %s: %s rows x %s columns', raw_path, *df.shape)
    cleaned, audit = clean(df)
    hourly, multiplicity = hourly_view(cleaned)
    features, metadata = engineer(hourly)
    output = Path(output)
    output.mkdir(parents=True, exist_ok=True)
    for name, frame in [('clean_observations.csv', cleaned), ('hourly_traffic.csv', hourly),
                        ('hourly_features.csv', features), ('timestamp_multiplicity.csv', multiplicity)]:
        frame.to_csv(output / name, index=False)
        logger.info('Saved %s', output / name)
    audit.update({'hourly_rows': len(hourly), 'source_sha256': hashlib.sha256(Path(raw_path).read_bytes()).hexdigest(),
                  'feature_metadata': metadata, 'date_min': str(hourly.date_time.min()),
                  'date_max': str(hourly.date_time.max())})
    (output / 'data_audit.json').write_text(json.dumps(audit, indent=2), encoding='utf-8')
    save_charts(features, output.parent / "figures")
    return audit


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--raw', type=Path, default=ROOT / 'Metro_Interstate_Traffic_Volume.csv')
    parser.add_argument('--output', type=Path, default=ROOT / 'capstone_part2' / 'data')
    parser.add_argument('--debug', action='store_true')
    args = parser.parse_args()
    configure_logging(ROOT / 'capstone_part2' / 'pipeline.log', args.debug)
    try:
        run(args.raw, args.output)
    except (OSError, ValueError, KeyError, pd.errors.ParserError) as exc:
        logger.error('Pipeline could not complete: %s', exc, exc_info=True)
        return 1
    logger.info('Pipeline completed successfully')
    return 0


if __name__ == '__main__':
    sys.exit(main())
