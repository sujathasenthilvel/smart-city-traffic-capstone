# Traffic analytics findings



The analytical unit is one cleaned observed hour: 40,575 timestamps from 48,204 source rows. This is one corridor, not the whole city.



## Annual comparisons

2012: 2,103 hours; total 6,785,754; mean 3,226.7; change N/A.

2013: 7,294 hours; total 24,139,878; mean 3,309.6; change +255.74%.

2014: 4,501 hours; total 14,718,915; mean 3,270.1; change -39.03%.

2015: 3,593 hours; total 11,706,145; mean 3,258.0; change -20.47%.

2016: 7,838 hours; total 25,032,183; mean 3,193.7; change +113.84%.

2017: 8,713 hours; total 29,420,221; mean 3,376.6; change +17.53%.

The rise in 2013 follows a partial 2012 starting in October. The 2014-2015 declines and 2016 recovery also reflect unequal recorded coverage. Annual totals cannot establish a change in full-year demand.



## Holiday temperatures

Labor Day 2015: 295.32 K, range 291.85-299.60 K, traffic 2,430.3.

Labor Day 2016: 295.01 K, range 291.88-297.99 K, traffic 2,151.5. Change from 2015: -0.31 K and -278.8 vehicles/hour.

Labor Day 2017: 291.29 K, range 284.93-296.22 K, traffic 2,395.2. Change from 2016: -3.72 K and +243.6 vehicles/hour.

New Years Day 2015: no observations.

New Years Day 2016: 267.09 K, range 263.99-271.98 K, traffic 1,832.0.

New Years Day 2017: 271.85 K, range 270.42-273.02 K, traffic 2,091.1. Change from 2016: +4.76 K and +259.1 vehicles/hour.

Holiday-labelled dates are used, including January 2 for the 2017 New Years Day marker. Temperature and traffic do not move consistently together across the holiday comparisons. Different coverage and day/hour composition prevent a causal holiday-weather conclusion.



## Statistics

Mean 3290.65, median 3427.00, sample standard deviation 1984.77, variance 3939323.50, range 7280. Units are vehicles/hour, with squared units for variance. The spread is variation between recorded hours, not uncertainty in the mean.

Pearson r=0.1395 is a weak positive association. Time of day, season and coverage can confound the relationship.



## Probability

P_congestion: 0.150511

P_clear: 0.329365

P_congestion_and_clear: 0.043426

P_clear_given_congestion: 0.288521

P_hot_given_congestion: 0.278205

independence_product: 0.049573

independence_difference: -0.006147

Congestion is strictly above 5500; high temperature is strictly above 292 K. The empirical independence product is compared with the intersection; a difference establishes sample non-equality, not a population hypothesis test. Clear-versus-Clouds odds ratio: 0.7363, meaning 26.4% lower observed congestion odds in Clear than Clouds. Counts and denominators are in probabilities.json.



## Scatter and decisions

Temperature spans -29.8 to 36.9 Celsius. Among congested hours, the central 90% of temperatures spans -12.4 to 28.1 Celsius. High traffic occurs over a broad range; this is not an optimal-temperature estimate. The maximum 7,280 occurs at -2.4 Celsius on 2017-03-09 16:00:00. There are 2 zero counts needing source review; zero is not automatically an error. Invalid zero-Kelvin sensors were repaired before plotting.

Average traffic is highest in Clouds (3616.7) and lowest in Squall (2061.8), a difference of 1555.0. Rare weather samples need caution. Prioritise busy hours and compare timing windows under matched conditions. All figures are descriptive associations. Sources: supplied CSV, queries.sql, outputs tables and DECISIONS.md.
