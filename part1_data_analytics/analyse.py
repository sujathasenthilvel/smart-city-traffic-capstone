"""Execute reproducible SQLite, descriptive and probability analyses."""
import json
import logging
from pathlib import Path
import sqlite3
import sys
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'capstone_part2'))
from pipeline import configure_logging
logger = logging.getLogger(__name__)


def probability_analysis(df):
    c = df.traffic_volume.gt(5500)
    clear = df.weather_main.eq('Clear')
    cloudy = df.weather_main.eq('Clouds')
    hot = df.temp.gt(292)
    n = len(df)
    if not n or not c.any():
        raise ValueError('A nonempty dataset with congested hours is required for conditional probabilities')
    a, b = int((c & clear).sum()), int((~c & clear).sum())
    d, e = int((c & cloudy).sum()), int((~c & cloudy).sum())
    intersection = float((c & clear).mean())
    product = float(c.mean() * clear.mean())
    return {'unit': 'One cleaned observed hour; selected weather label per DECISIONS.md',
            'n': n, 'congested_hours': int(c.sum()), 'clear_hours': int(clear.sum()),
            'P_congestion': float(c.mean()), 'P_clear': float(clear.mean()),
            'P_congestion_and_clear': intersection, 'P_clear_given_congestion': a / int(c.sum()),
            'P_hot_given_congestion': int((hot & c).sum()) / int(c.sum()),
            'independence_product': product, 'independence_difference': intersection-product,
            'independence_note': 'Descriptive empirical comparison, not a hypothesis test.',
            'odds_table': {'clear_congested': a, 'clear_not_congested': b,
                           'cloudy_congested': d, 'cloudy_not_congested': e},
            'odds_ratio_clear_vs_cloudy': (a * e) / (b * d) if b*d else None}


def run():
    folder = Path(__file__).resolve().parent
    output = folder / 'outputs'
    output.mkdir(parents=True, exist_ok=True)
    hourly = pd.read_csv(ROOT / 'capstone_part2/data/hourly_traffic.csv', keep_default_na=False)
    raw = pd.read_csv(ROOT / 'Metro_Interstate_Traffic_Volume.csv', keep_default_na=False)
    with sqlite3.connect(folder / 'traffic.sqlite') as con:
        raw.to_sql('traffic_raw', con, if_exists='replace', index=False)
        hourly.to_sql('traffic_hourly', con, if_exists='replace', index=False)
        assert con.execute('SELECT COUNT(*) FROM traffic_raw').fetchone()[0] == len(raw)
        assert con.execute('SELECT COUNT(*) FROM traffic_hourly').fetchone()[0] == len(hourly)
        logger.info('Verified SQLite import: raw=%s hourly=%s', len(raw), len(hourly))
        results = {}
        script = (folder / 'queries.sql').read_text(encoding='utf-8')
        for block in script.split('-- name: ')[1:]:
            name, sql = block.split('\n', 1)
            results[name.strip()] = pd.read_sql_query(sql, con)
            results[name.strip()].to_csv(output / (name.strip() + '.csv'), index=False)
            logger.info('Saved SQL result %s', name.strip())
    v = hourly.traffic_volume
    stats = {'n': len(v), 'mean': float(v.mean()), 'median': float(v.median()),
             'std_sample_ddof1': float(v.std(ddof=1)), 'variance_sample_ddof1': float(v.var(ddof=1)),
             'minimum': int(v.min()), 'maximum': int(v.max()), 'range': int(v.max()-v.min()),
             'pearson_temp_traffic': float(hourly.temp.corr(v))}
    prob = probability_analysis(hourly)
    (output / 'statistics.json').write_text(json.dumps(stats, indent=2), encoding='utf-8')
    (output / 'probabilities.json').write_text(json.dumps(prob, indent=2), encoding='utf-8')
    annual = results['annual_traffic']
    holiday_grid = pd.MultiIndex.from_product(
        [['2015', '2016', '2017'], ['New Years Day', 'Labor Day']], names=['year', 'holiday'])
    holiday = results['holiday_temperature'].copy()
    holiday['year'] = holiday['year'].astype(str)
    holiday = holiday.set_index(['year', 'holiday']).reindex(holiday_grid).reset_index()
    holiday['data_status'] = holiday.observed_hours.notna().map({True: 'observed', False: 'no observations'})
    holiday.to_csv(output / 'holiday_temperature.csv', index=False)
    from reporting import render_report
    report = render_report(hourly, raw, results, stats, prob, holiday)
    (folder / 'INSIGHTS_REPORT_DRAFT.md').write_text(report, encoding='utf-8')
    logger.info('Saved statistics, probabilities and insights report draft')


if __name__ == '__main__':
    configure_logging(Path(__file__).resolve().parent / 'analysis.log')
    try:
        run()
    except (OSError, ValueError, sqlite3.Error, KeyError) as exc:
        logger.error('Analysis failed: %s', exc, exc_info=True)
        sys.exit(1)
