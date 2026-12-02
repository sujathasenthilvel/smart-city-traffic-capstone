"""Query the cleaned hourly traffic dataset."""
import argparse
import logging
import sys
import pandas as pd
from pipeline import ROOT, configure_logging

logger = logging.getLogger(__name__)


class LoggedArgumentParser(argparse.ArgumentParser):
    def error(self, message):
        logger.error('Invalid command arguments: %s', message)
        self.print_usage(sys.stderr)
        self.exit(2)


def query(df, command, date=None, threshold=5500):
    if command == 'lookup':
        if not date:
            raise ValueError('lookup requires --date YYYY-MM-DD HH:MM:SS')
        stamp = pd.to_datetime(date, format='%Y-%m-%d %H:%M:%S', errors='raise')
        result = df[df.date_time.eq(stamp)]
        if result.empty:
            return 'No recorded traffic for that timestamp; missing hours are not zero traffic.'
        return result[['date_time', 'traffic_volume', 'temperature_c', 'weather_main', 'holiday']].to_string(index=False)
    if command == 'hourly':
        return df.groupby('hour').traffic_volume.agg(['mean', 'count']).round(2).to_string()
    if command == 'compare':
        return df.assign(day_type=df.is_weekend.map({0: 'Weekday', 1: 'Weekend'})).groupby(
            'day_type').traffic_volume.agg(['mean', 'count']).round(2).to_string()
    if threshold < 0:
        raise ValueError('threshold must be nonnegative')
    return df.loc[df.traffic_volume.gt(threshold), ['date_time', 'traffic_volume', 'weather_main']].head(20).to_string(index=False)


def main(argv=None):
    configure_logging(ROOT / 'capstone_part2' / 'mini_app.log')
    parser = LoggedArgumentParser(description=__doc__)
    parser.add_argument('command', choices=['lookup', 'hourly', 'compare', 'high'])
    parser.add_argument('--date')
    parser.add_argument('--threshold', type=int, default=5500)
    logger.info('CLI invocation arguments=%s', sys.argv[1:] if argv is None else argv)
    args = parser.parse_args(argv)
    logger.info('Command=%s arguments=%s', args.command, vars(args))
    try:
        df = pd.read_csv(ROOT / 'capstone_part2' / 'data' / 'hourly_features.csv', parse_dates=['date_time'], keep_default_na=False)
        answer = query(df, args.command, args.date, args.threshold)
    except (ValueError, OSError, KeyError) as exc:
        logger.error('Cannot complete command: %s', exc)
        return 2
    print(answer)
    return 0


if __name__ == '__main__':
    sys.exit(main())
