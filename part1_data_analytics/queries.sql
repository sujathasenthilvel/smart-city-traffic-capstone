-- Observed hourly totals, not full-calendar-year demand estimates.
-- Raw CSV records are preserved separately in traffic_raw for audit.
-- name: annual_traffic
SELECT strftime('%Y', date_time) AS year,
       COUNT(*) AS observed_hours, MIN(date_time) AS first_observation,
       MAX(date_time) AS last_observation,
       SUM(traffic_volume) AS total_traffic,
       ROUND(AVG(traffic_volume), 2) AS average_hourly_traffic,
       SUM(traffic_volume) - LAG(SUM(traffic_volume)) OVER (ORDER BY strftime('%Y', date_time)) AS change,
       ROUND(100.0 * (SUM(traffic_volume) - LAG(SUM(traffic_volume)) OVER (ORDER BY strftime('%Y', date_time))) /
         NULLIF(LAG(SUM(traffic_volume)) OVER (ORDER BY strftime('%Y', date_time)), 0), 2) AS change_percent
FROM traffic_hourly
WHERE strftime('%Y', date_time) BETWEEN '2012' AND '2017'
GROUP BY strftime('%Y', date_time) ORDER BY year;

-- name: holiday_temperature
SELECT strftime('%Y', date_time) AS year, holiday, COUNT(*) AS observed_hours,
       ROUND(AVG(temp), 2) AS mean_kelvin, ROUND(MIN(temp), 2) AS min_kelvin,
       ROUND(MAX(temp), 2) AS max_kelvin, ROUND(AVG(traffic_volume), 2) AS mean_traffic
FROM traffic_hourly
WHERE strftime('%Y', date_time) IN ('2015', '2016', '2017')
  AND holiday IN ('New Years Day', 'Labor Day')
GROUP BY year, holiday ORDER BY holiday, year;

-- name: raw_annual_audit
SELECT strftime('%Y', date_time) AS year, COUNT(*) AS raw_rows,
       COUNT(DISTINCT date_time) AS distinct_timestamps,
       SUM(traffic_volume) AS raw_row_traffic_sum
FROM traffic_raw
WHERE strftime('%Y', date_time) BETWEEN '2012' AND '2017'
GROUP BY year ORDER BY year;

-- name: weather_traffic
SELECT weather_main, COUNT(*) AS observed_hours, AVG(traffic_volume) AS average_traffic
FROM traffic_hourly GROUP BY weather_main ORDER BY average_traffic DESC;

-- name: daily_traffic
SELECT date(date_time) AS date, COUNT(*) AS observed_hours, AVG(traffic_volume) AS average_traffic
FROM traffic_hourly WHERE strftime('%Y', date_time) IN ('2015', '2016', '2017')
GROUP BY date ORDER BY date;

-- name: hourly_2017
SELECT CAST(strftime('%H', date_time) AS INTEGER) AS hour,
       COUNT(*) AS observed_hours, AVG(traffic_volume) AS average_traffic
FROM traffic_hourly WHERE strftime('%Y', date_time) = '2017'
GROUP BY hour ORDER BY hour;
