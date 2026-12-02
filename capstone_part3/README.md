# Machine learning and deployment simulation

No real accident dataset is used. The classification target combines training-quartile congestion and a provisional weather-risk mapping; performance measures reproduction of that synthetic rule. Regression estimates same-hour demand from observed weather and time.

## Run

After the pipeline, run `python capstone_part3/train.py`, then `python capstone_part3/simulate.py`. This trains models afresh and creates comparison, cluster, rule, SHAP, subgroup and monitoring evidence. Training uses pre-2016 observations, validation uses 2016, and evaluation uses 2017 onward. The final test does not select algorithms. Raw sensor errors remain missing until the training-fitted imputer handles them.

`python capstone_part3/serve.py` starts the FastAPI demonstration on 127.0.0.1:8000. The `/docs` page describes the POST `/predict` schema. Inputs include date_time, Kelvin temperature, rain, snow, clouds, selected weather and holiday. Valid requests return a versioned demand estimate; invalid dates, ranges or extra fields return 422. Run `python capstone_part3/smoke_server.py` to check real localhost HTTP and stop the smoke-test server.

`python capstone_part3/recommend.py --day-type Weekday --start 7 --end 20 --limit 1` returns supported timing windows. Weather may be selected with `--weather Clear`; at least 20 matching training observations are required for each window. No route alternatives, journey-time measurements or safety guarantees are supplied.

## Tracking

MLflow tracks fresh parameters, metrics, signatures, models and run identifiers. `outputs/model_registry.json` records saved-model versions and hashes. `tracking_artifacts.zip` contains run artifacts with a checksum manifest. `python capstone_part3/tracking.py` restores a runtime copy, rebases the database to its new folder, and starts the tracking UI on 127.0.0.1:5000. The snapshot database is preserved. Use `--prepare-only` to restore without a server or `--verify-relocated PATH` for artifact-download checks. Training exports an updated portable archive automatically.

Monitoring is an offline simulation. KS statistic above 0.2 or MAE above 1.25 times reference triggers an alert; these are exercise thresholds, not operational service levels. Normal and deliberately shifted controls test the mechanism. Human review and real-outcome validation are required before deployment.
