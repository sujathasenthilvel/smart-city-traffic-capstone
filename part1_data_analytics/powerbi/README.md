# Power BI dashboard

Run `python part1_data_analytics/powerbi/build_project.py`, then open Traffic.pbip in Power BI Desktop and Refresh. The editable report includes daily averages in 2015-2017, hourly means in 2017, weather comparisons, temperature scatter, KPI cards and hour/weather/category slicers. A second page shows weather extremes and source-quality counts.

The model imports the original CSV through Power Query and uses the same hourly policy as the Python analysis. If the project is moved, set SourceFolder in Power Query to the new project root before refreshing. Required boundary definitions are Low <4500, Medium 4500-5500 inclusive and High >5500. The statistical unit is one observed hour, not one weather-description row. PBIP requires its companion Traffic.Report and Traffic.SemanticModel folders.
