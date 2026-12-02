"""Save interpretable Matplotlib traffic charts without opening windows."""
import logging
from pathlib import Path
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt

logger = logging.getLogger(__name__)


def save_charts(df, folder):
    folder = Path(folder)
    folder.mkdir(parents=True, exist_ok=True)
    plt.rcParams.update({'font.size': 11, 'axes.spines.top': False, 'axes.spines.right': False})
    hourly = df.groupby('hour').traffic_volume.mean()
    week = df.groupby('is_weekend').traffic_volume.mean().reindex([0, 1])
    weather = df.groupby('weather_main').traffic_volume.agg(['mean', 'count']).sort_values('mean')
    fig, ax = plt.subplots(figsize=(9, 4.5))
    ax.bar(hourly.index, hourly.values, color='#286c96')
    ax.set(xlabel='Hour of day', ylabel='Average vehicles per observed hour', title='Traffic demand by hour')
    ax.set_xticks(range(0, 24, 2))
    _save(fig, folder / 'hourly_demand.png')
    fig, ax = plt.subplots(figsize=(7, 4.5))
    ax.bar(['Weekday', 'Weekend'], week.values, color=['#286c96', '#d68b3c'])
    ax.set(ylabel='Average vehicles per observed hour', title='Weekday and weekend traffic')
    _save(fig, folder / 'weekday_weekend.png')
    fig, ax = plt.subplots(figsize=(10, 5))
    ax.barh(weather.index, weather['mean'], color='#397f75')
    ax.set(xlabel='Average vehicles per observed hour', title='Traffic by selected hourly weather condition')
    _save(fig, folder / 'weather_traffic.png')
    fig, ax = plt.subplots(figsize=(8, 5))
    density = ax.hexbin(df.temperature_c, df.traffic_volume, gridsize=45, mincnt=1, cmap='viridis', bins='log')
    fig.colorbar(density, ax=ax, label='Observed hour count (log colour scale)')
    ax.set(xlabel='Temperature (degrees Celsius)', ylabel='Vehicles per hour', title='Temperature and traffic volume')
    _save(fig, folder / 'temperature_traffic.png')
    peak = int(hourly.idxmax())
    text = (f'# Traffic chart interpretations\n\n'
            f'All plots use {len(df):,} distinct observed timestamps after cleaning. '
            'Weather is the selected most adverse label when a timestamp has multiple descriptions.\n\n'
            f'- Hourly demand: the highest all-period mean occurs at {peak:02}:00 '
            f'({hourly.max():,.1f} vehicles/hour), versus {hourly.min():,.1f} at the lowest hour. '
            'Hourly averages do not establish a causal commuting mechanism.\n'
            f'- Day type: weekday mean is {week.loc[0]:,.1f} and weekend mean {week.loc[1]:,.1f} '
            'vehicles/hour. This aggregate comparison mixes weather, season and hour distributions.\n'
            f'- Weather: {weather.index[-1]} has the highest mean and {weather.index[0]} the lowest. '
            'Rare categories have different sample sizes; this is association, not weather causation.\n'
            '- Temperature: the density plot displays overlap and concentrations without overplotting '
            'every observation. Use the Part 1 Pearson coefficient for the linear association; '
            'seasonal and hour-of-day effects may confound it.\n')
    (folder / 'INTERPRETATIONS.md').write_text(text, encoding='utf-8')


def _save(fig, path):
    fig.tight_layout()
    fig.savefig(path, dpi=160, bbox_inches='tight')
    plt.close(fig)
    logger.info('Saved figure %s', path)
