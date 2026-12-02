# Traffic chart interpretations

All plots use 40,575 distinct observed timestamps after cleaning. Weather is the selected most adverse label when a timestamp has multiple descriptions.

- Hourly demand: the highest all-period mean occurs at 16:00 (5,708.6 vehicles/hour), versus 373.2 at the lowest hour. Hourly averages do not establish a causal commuting mechanism.
- Day type: weekday mean is 3,557.4 and weekend mean 2,623.9 vehicles/hour. This aggregate comparison mixes weather, season and hour distributions.
- Weather: Clouds has the highest mean and Squall the lowest. Rare categories have different sample sizes; this is association, not weather causation.
- Temperature: the density plot displays overlap and concentrations without overplotting every observation. Use the Part 1 Pearson coefficient for the linear association; seasonal and hour-of-day effects may confound it.
