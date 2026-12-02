"""Historical travel-window ranking backed by selected demand model estimates."""
import argparse
import json
import logging
import sys
import joblib
import pandas as pd
from common import HERE, ROOT, features, sensor_frame

logger=logging.getLogger(__name__)


class RecommendationArgumentParser(argparse.ArgumentParser):
    def error(self, message):
        logger.error('Invalid recommendation arguments: %s', message)
        self.print_usage(sys.stderr)
        self.exit(2)


def argument_parser():
    parser = RecommendationArgumentParser(description=__doc__)
    parser.add_argument('--day-type', default='Weekday', choices=['Weekday', 'Weekend'])
    parser.add_argument('--weather')
    parser.add_argument('--start', type=int, default=6)
    parser.add_argument('--end', type=int, default=22)
    parser.add_argument('--limit', type=int, choices=range(1, 11), default=3,
                        help='Maximum number of recommended hourly windows (1-10)')
    return parser


def training_reference():
    """Keep invalid sensors missing for the saved training-fitted imputer."""
    frame = sensor_frame()
    return frame.loc[frame.date_time.lt('2016-01-01')].copy()


def recommend(day_type='Weekday',weather=None,start=6,end=22,limit=3):
    if day_type not in ['Weekday','Weekend'] or not 0<=start<end<=24 or not 1<=limit<=10:
        raise ValueError('Use Weekday/Weekend, 0 <= start < end <=24, and limit 1-10')
    contract=json.loads((HERE/'outputs/model_contract.json').read_text(encoding="utf-8"))
    model=joblib.load(HERE/'models'/(contract['regression_model']+'.joblib'))
    data=training_reference()
    weekend=data.date_time.dt.day_of_week.ge(5)
    data=data[weekend if day_type=='Weekend' else ~weekend]
    if weather:
        if weather not in set(data.weather_main): raise ValueError('Weather is unknown or unsupported for this day type')
        data=data[data.weather_main.eq(weather)]
    data=data[data.date_time.dt.hour.between(start,end-1)]
    if data.empty: raise ValueError('No matching historical observations')
    data['estimated_traffic']=model.predict(features(data))
    data['hour']=data.date_time.dt.hour
    candidates=data.groupby('hour').agg(historical_mean=('traffic_volume','mean'),
          model_mean=('estimated_traffic','mean'),observed_hours=('traffic_volume','size'))
    candidates=candidates[candidates.observed_hours.ge(20)].sort_values('model_mean')
    if candidates.empty: raise ValueError('Insufficient support: require at least 20 matching observed hours per window')
    selected=candidates.head(limit).reset_index()
    rows=[]
    for row in selected.itertuples():
        rows.append({'start_hour':int(row.hour),'end_hour':int(row.hour+1),'historical_mean':float(row.historical_mean),
                     'model_mean':float(row.model_mean),'observed_hours':int(row.observed_hours)})
    first=rows[0]
    return {'model_version':contract['regression_model']+'-v1','day_type':day_type,'weather':weather,
            'windows':rows,'recommendation':f"For a {day_type.lower()} journey, consider {first['start_hour']:02}:00-{first['end_hour']:02}:00 within your requested hours. "
             f"Historical mean is {first['historical_mean']:,.0f} vehicles/hour across {first['observed_hours']} matching observations; model estimate {first['model_mean']:,.0f}.",
            'limits':'Historical single-corridor timing advice, not route optimisation, live travel time, or safety advice.'}


if __name__=='__main__':
    import sys
    sys.path.insert(0,str(ROOT/'capstone_part2'))
    from pipeline import configure_logging
    configure_logging(HERE/'recommendation.log')
    p=argument_parser()
    args=p.parse_args();logger.info('Recommendation arguments=%s',vars(args))
    try: print(json.dumps(recommend(args.day_type,args.weather,args.start,args.end,args.limit),indent=2))
    except (ValueError,OSError) as exc: logger.error('%s',exc);sys.exit(2)
