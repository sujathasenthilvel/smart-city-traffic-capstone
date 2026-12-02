# Smart City Traffic Intelligence

Sujatha. A connected analytics, Python and machine-learning project using the supplied Metro Interstate Traffic Volume dataset. The source CSV is preserved unchanged. Source requirements are in the supplied Capstone Project Instructions.

## Environment

Use Python 3.12. Create and activate a virtual environment, then run `python -m pip install -r requirements-lock.txt`. The lockfile records the tested package versions.

## Scope

The data describe one westbound I-94 corridor. Weather observations can repeat a timestamp, so analysis must distinguish observations from unique recorded hours. Accident outcomes, route alternatives and demographic attributes are not supplied. Any accident-risk classification uses a documented synthetic proxy.

## Submission

The final repository will contain all three parts and a completed copy of the original course template. Submit that template through Canvas after verifying its repository link. Source requirements prescribe 1-2 pages for the Part 1 and Part 2 reports. No report length is specified for Part 3.

## Python workflow

Run `python capstone_part2/pipeline.py` to validate, clean, engineer descriptive features and save four charts. Query the resulting hourly data with `python capstone_part2/mini_app.py hourly`, `compare`, `high --threshold 5500`, or `lookup --date "2017-01-01 12:00:00"`. Missing recorded hours are reported as absent. Invalid commands, numeric arguments and malformed dates log ERROR and exit with code 2. Run `python -m unittest discover -s tests -v` for checks.

## SQL, statistics and probability

Run `python part1_data_analytics/analyse.py` after the pipeline. It imports the raw and hourly tables into SQLite, executes named queries, calculates sample statistics and probabilities, and writes current findings. `outputs/annual_traffic.csv` includes partial-year coverage; `raw_annual_audit.csv` retains source-row comparisons. `INSIGHTS_REPORT_DRAFT.md` contains the detailed numerical interpretation.
