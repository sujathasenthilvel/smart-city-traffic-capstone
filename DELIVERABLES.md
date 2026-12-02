# Submission evidence map

This map links the supplied rubric to project evidence. It is not an award of marks.

| Criterion | Marks | Evidence |
|---|---:|---|
| SQL analysis | 5 | part1_data_analytics/queries.sql, traffic.sqlite, annual and holiday outputs |
| Statistics/correlation | 5 | outputs/statistics.json and Data_Analytics_Insights_Report.pdf |
| Probability | 5 | outputs/probabilities.json, counts, strict thresholds and interpreted odds |
| Power BI | 5 | powerbi/Traffic.pbip, companion model/report, Desktop DAX checks and screenshots |
| Part 1 integration | 5 | Two-page Data_Analytics_Insights_Report.pdf; coverage, weather, scatter and decisions |
| Pipeline/cleaning | 5 | capstone_part2/pipeline.py, data/data_audit.json, pipeline.log and cleaning tests |
| Feature engineering | 5 | feature_engineering.py and capstone_part3/common.py; descriptive/ML separation |
| Visualisation | 5 | Four saved figures and figures/INTERPRETATIONS.md |
| Mini-application | 10 | mini_app.py, four commands and error-path tests |
| GitHub/logging/reproducibility | 5 | Actual staged Git commits, named loggers, lockfile, README and sample logs |
| Part 2 integration | 5 | Connected pipeline/features/charts/CLI and two-page methodology report |
| Supervised ML | 5 | Ridge/RF regression and logistic/RF classification; validation/test comparison |
| Unsupervised ML | 7 | K-means selection/profiles, association rules and same-rule holdout results |
| Deep learning/explainability | 5 | 64/32 demand network, chronological stopping and comparable-forest SHAP |
| Advanced technique | 7 | Fresh MLflow runs, native model packages, signatures, metrics and evaluation |
| Recommendations | 5 | recommend.py, supported windows and saved examples |
| MLOps | 5 | Version/hash registry, portable artifacts, FastAPI, localhost and drift checks |
| Responsible/sustainable AI | 3 | Bias_and_Fairness_Report.pdf, subgroup metrics and measured fitting durations |
| Part 3 integration | 3 | Final_Capstone_Report.pdf, runnable scripts, outputs and README |

## Verification scope

All 19 current tests pass in the isolated installed environment. pip check reports no broken requirements. Independently running the pipeline reproduces 40,575 feature rows within tolerance 1e-9. All nine PDF pages were visually checked. Fresh Power BI Desktop refresh, DAX/Python comparisons and two page captures passed. Direct slicer clicking on this current project is verified: Hour 8-10, Clear and Medium returns 576 hours, with displayed mean traffic 4.95K and temperature 9.35 Celsius, matching the semantic calculation. The completed original Word template has verified content and preserved XML formatting; automated Word layout rendering is unavailable.

## Submission and limitations

Upload Sujatha_NUSSOC_AMLDS_Capstone Project.docx through Canvas as instructed. It contains the public repository link. Confirm Canvas deadline, attempt status and successful submission directly in Canvas. This repository does not submit itself. The dataset has no real accident outcomes, travel times, route alternatives or demographic attributes. Rainfall wording, observed-holiday convention and weather-risk mapping remain documented assumptions for programme clarification.
