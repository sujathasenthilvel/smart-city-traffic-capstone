"""Create analysis commentary from the current result tables."""
import logging
import pandas as pd
logger=logging.getLogger(__name__)
def render_report(hourly,raw,results,stats,prob,holiday):
 annual=results['annual_traffic'];weather=results['weather_traffic'];r=stats['pearson_temp_traffic']
 lines=['# Traffic analytics findings','',f"The analytical unit is one cleaned observed hour: {len(hourly):,} timestamps from {len(raw):,} source rows. This is one corridor, not the whole city.",'','## Annual comparisons']
 for row in annual.itertuples():
  change='N/A' if pd.isna(row.change_percent) else f'{row.change_percent:+.2f}%'
  lines.append(f'{row.year}: {row.observed_hours:,} hours; total {row.total_traffic:,}; mean {row.average_hourly_traffic:,.1f}; change {change}.')
 lines += ['The rise in 2013 follows a partial 2012 starting in October. The 2014-2015 declines and 2016 recovery also reflect unequal recorded coverage. Annual totals cannot establish a change in full-year demand.','', '## Holiday temperatures']
 for name,group in holiday.groupby('holiday'):
  previous=None
  for row in group.sort_values('year').itertuples():
   if pd.isna(row.mean_kelvin):lines.append(f'{name} {row.year}: no observations.');continue
   delta='' if previous is None else f' Change from {previous.year}: {row.mean_kelvin-previous.mean_kelvin:+.2f} K and {row.mean_traffic-previous.mean_traffic:+.1f} vehicles/hour.'
   lines.append(f'{name} {row.year}: {row.mean_kelvin:.2f} K, range {row.min_kelvin:.2f}-{row.max_kelvin:.2f} K, traffic {row.mean_traffic:,.1f}.{delta}')
   previous=row
 lines += ['Holiday-labelled dates are used, including January 2 for the 2017 New Years Day marker. Temperature and traffic do not move consistently together across the holiday comparisons. Different coverage and day/hour composition prevent a causal holiday-weather conclusion.','','## Statistics']
 lines.append(f"Mean {stats['mean']:.2f}, median {stats['median']:.2f}, sample standard deviation {stats['std_sample_ddof1']:.2f}, variance {stats['variance_sample_ddof1']:.2f}, range {stats['range']}. Units are vehicles/hour, with squared units for variance. The spread is variation between recorded hours, not uncertainty in the mean.")
 strength='weak' if abs(r)<.3 else 'moderate' if abs(r)<.7 else 'strong';direction='positive' if r>0 else 'negative' if r<0 else 'zero'
 lines.append(f'Pearson r={r:.4f} is a {strength} {direction} association. Time of day, season and coverage can confound the relationship.')
 lines += ['','## Probability']
 for key in ['P_congestion','P_clear','P_congestion_and_clear','P_clear_given_congestion','P_hot_given_congestion','independence_product','independence_difference']:
  lines.append(f'{key}: {prob[key]:.6f}')
 odds=prob['odds_ratio_clear_vs_cloudy'];detail='undefined because a denominator cell is zero' if odds is None else f'{odds:.4f}, meaning {abs(1-odds)*100:.1f}% '+('lower' if odds<1 else 'higher')+' observed congestion odds in Clear than Clouds'
 lines.append(f'Congestion is strictly above 5500; high temperature is strictly above 292 K. The empirical independence product is compared with the intersection; a difference establishes sample non-equality, not a population hypothesis test. Clear-versus-Clouds odds ratio: {detail}. Counts and denominators are in probabilities.json.')
 c=hourly.temp-273.15;busy=c[hourly.traffic_volume.gt(5500)];lo,hi=busy.quantile([.05,.95]);peak=hourly.loc[hourly.traffic_volume.idxmax()]
 lines += ['','## Scatter and decisions',f'Temperature spans {c.min():.1f} to {c.max():.1f} Celsius. Among congested hours, the central 90% of temperatures spans {lo:.1f} to {hi:.1f} Celsius. High traffic occurs over a broad range; this is not an optimal-temperature estimate. The maximum {peak.traffic_volume:,} occurs at {peak.temp-273.15:.1f} Celsius on {peak.date_time}. There are {int(hourly.traffic_volume.eq(0).sum())} zero counts needing source review; zero is not automatically an error. Invalid zero-Kelvin sensors were repaired before plotting.']
 top,bottom=weather.iloc[0],weather.iloc[-1]
 lines.append(f'Average traffic is highest in {top.weather_main} ({top.average_traffic:.1f}) and lowest in {bottom.weather_main} ({bottom.average_traffic:.1f}), a difference of {top.average_traffic-bottom.average_traffic:.1f}. Rare weather samples need caution. Prioritise busy hours and compare timing windows under matched conditions. All figures are descriptive associations. Sources: supplied CSV, queries.sql, outputs tables and DECISIONS.md.')
 return '\n\n'.join(lines)+'\n'
