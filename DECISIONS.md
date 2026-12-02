# Analysis decisions

These choices implement ambiguous parts of the brief and are not instructor confirmations.

- Preserve raw observations and exact source hash. Remove exact duplicates, then build a separate hourly table. Conflicting traffic targets at one timestamp must stop processing. Use median temperature, maximum rain/snow/cloud cover and a documented adverse-weather priority per timestamp.
- Preserve the holiday string `None`. Propagate named holiday flags across observed hours on the marked date. Use those marked dates for holiday comparisons; the 2017 New Years Day marker occurs on January 2.
- Use provisional sensor ranges: temperature 180-330 Kelvin, rain 0-9000 mm, nonnegative snow and cloud cover 0-100. The rainfall ceiling is a literal interpretation of the brief's ambiguous 9K mm wording. Use calendar-month medians for descriptive sensor repair, with explicit fallback. Do not impute invalid traffic targets.
- Part 1 congestion means traffic strictly above 5500. Dashboard bands are Low below 4500, Medium 4500-5500 inclusive, High above 5500. ML congestion categories use quartiles fitted only on training traffic.
- The synthetic proxy combines High/Severe quartile congestion with Snow/Thunderstorm/Squall or Mist/Fog/Haze/Smoke. These weather mappings require programme confirmation. They are not accident ground truth.
- Use sample variance and standard deviation (ddof=1), Pearson correlation, Clear and Clouds as exact selected weather categories, and an uncorrected odds ratio that is undefined when its denominator is zero.
- Fit ML preprocessing on pre-2016 data, select using 2016 validation and evaluate on 2017 onward. Reconstruct raw sensors before training-only imputation. Traffic and derived target columns cannot be supervised predictors. Models estimate same-hour demand given observed conditions, not unknown future weather.
