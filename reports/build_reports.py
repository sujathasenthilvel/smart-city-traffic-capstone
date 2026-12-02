"""Typeset the required reports from current measured project outputs."""
import json
import logging
from pathlib import Path
from xml.sax.saxutils import escape
import pandas as pd
from reportlab.lib import colors
from reportlab.lib.styles import ParagraphStyle
from reportlab.platypus import SimpleDocTemplate, Paragraph, Table, TableStyle, PageBreak, Image, Spacer
from pypdf import PdfReader

logger=logging.getLogger(__name__)
ROOT=Path(__file__).resolve().parents[1]
P1=ROOT/'part1_data_analytics'; P2=ROOT/'capstone_part2'; P3=ROOT/'capstone_part3'
BODY=ParagraphStyle('Body',fontName='Times-Roman',fontSize=12,leading=13.6,spaceAfter=7)
TITLE=ParagraphStyle('Title',fontName='Times-Bold',fontSize=18,leading=21,spaceAfter=10)
HEADING=ParagraphStyle('Heading',fontName='Times-Bold',fontSize=14,leading=16,spaceBefore=8,spaceAfter=6,keepWithNext=True)
CELL=ParagraphStyle('Cell',fontName='Times-Roman',fontSize=9.5,leading=11)

def load(path):return json.loads(path.read_text(encoding='utf-8'))
def paragraph(text,style=BODY):return Paragraph(escape(str(text)),style)
def heading(text):return paragraph(text,HEADING)
def table(headers,rows,widths=None):
    items=[[paragraph(x,CELL) for x in row] for row in [headers,*rows]]
    t=Table(items,colWidths=widths or [468/len(headers)]*len(headers),repeatRows=1,hAlign='LEFT')
    t.setStyle(TableStyle([('GRID',(0,0),(-1,-1),.4,colors.HexColor('#D9D9D9')),
        ('BACKGROUND',(0,0),(-1,0),colors.HexColor('#E8EEF3')),('VALIGN',(0,0),(-1,-1),'TOP'),
        ('LEFTPADDING',(0,0),(-1,-1),4),('RIGHTPADDING',(0,0),(-1,-1),4),
        ('TOPPADDING',(0,0),(-1,-1),4),('BOTTOMPADDING',(0,0),(-1,-1),4)]))
    return t
def save(path,story):
    def footer(canvas,doc):
        canvas.setFont('Times-Roman',9);canvas.drawRightString(540,35,str(doc.page))
    SimpleDocTemplate(str(path),leftMargin=72,rightMargin=72,topMargin=58,bottomMargin=52,
                      author='Sujatha',title=path.stem.replace('_',' ')).build(story,onFirstPage=footer,onLaterPages=footer)
    count=len(PdfReader(path).pages);logger.info('Saved %s (%s pages)',path,count);return count

def analytics():
    annual=pd.read_csv(P1/'outputs/annual_traffic.csv');holiday=pd.read_csv(P1/'outputs/holiday_temperature.csv')
    weather=pd.read_csv(P1/'outputs/weather_traffic.csv');stats=load(P1/'outputs/statistics.json');prob=load(P1/'outputs/probabilities.json')
    hourly=pd.read_csv(P2/'data/hourly_traffic.csv');celsius=hourly.temp-273.15
    lo,hi=celsius[hourly.traffic_volume.gt(5500)].quantile([.05,.95]);peak=hourly.loc[hourly.traffic_volume.idxmax()]
    story=[paragraph('Traffic analytics insights',TITLE),paragraph('Sujatha. Analysis of the supplied I-94 traffic CSV using SQLite, statistics, probability and Power BI. One cleaned observed hour is the analytical unit; raw weather rows are retained separately.'),heading('Annual observations and coverage')]
    story.append(table(['Year','Hours','Total traffic','Mean/hour','Change'],[
        [r.year,f'{r.observed_hours:,}',f'{r.total_traffic:,}',f'{r.average_hourly_traffic:.1f}','N/A' if pd.isna(r.change_percent) else f'{r.change_percent:+.2f}%'] for r in annual.itertuples()]))
    story.append(paragraph('The 2013 rise follows a partial 2012 beginning in October. The 2014-2015 declines and 2016 recovery also reflect unequal recorded coverage. Compare hourly averages and observed hours together; these totals cannot measure full-year demand changes.'))
    story.append(heading('Holiday temperature comparisons'))
    story.append(table(['Holiday','Year','Hours','Mean K','Traffic/hour'],[
        [r.holiday,r.year,'N/A' if pd.isna(r.observed_hours) else int(r.observed_hours),'N/A' if pd.isna(r.mean_kelvin) else f'{r.mean_kelvin:.2f}','N/A' if pd.isna(r.mean_traffic) else f'{r.mean_traffic:.1f}'] for r in holiday.itertuples()]))
    ny=holiday[holiday.holiday.eq('New Years Day')].dropna(subset=['mean_kelvin']);lab=holiday[holiday.holiday.eq('Labor Day')]
    story.append(paragraph(f'New Years Day has no observations in 2015. Between the available 2016 and 2017 dates, mean temperature rose {ny.iloc[-1].mean_kelvin-ny.iloc[0].mean_kelvin:.2f} K. Labor Day cooled {lab.iloc[0].mean_kelvin-lab.iloc[-1].mean_kelvin:.2f} K from 2015 to 2017, while mean traffic did not change monotonically. The 2017 New Years marker is January 2. Coverage and hour composition limit causal interpretation.'))
    story.extend([PageBreak(),heading('Statistics and probability'),paragraph(f"Mean traffic is {stats['mean']:,.2f}, median {stats['median']:,.2f}, sample standard deviation {stats['std_sample_ddof1']:,.2f} and range {stats['range']:,} vehicles/hour. Sample variance is {stats['variance_sample_ddof1']:,.2f} squared units (ddof=1). The spread describes variation between hours. Pearson r={stats['pearson_temp_traffic']:.4f} is weak and positive; time of day and season can confound it.")])
    labels=[('P(congestion)','P_congestion'),('P(Clear)','P_clear'),('P(congestion and Clear)','P_congestion_and_clear'),('P(Clear | congestion)','P_clear_given_congestion'),('P(temp >292 K | congestion)','P_hot_given_congestion'),('Independence product','independence_product'),('Clear versus Clouds odds ratio','odds_ratio_clear_vs_cloudy')]
    story.append(table(['Measure','Value'],[[label,'Undefined' if prob[key] is None else f'{prob[key]:.4f}'] for label,key in labels]))
    odds=prob['odds_ratio_clear_vs_cloudy'];odds_text='undefined because a denominator cell is zero' if odds is None else f'{abs(1-odds)*100:.1f}% '+('lower' if odds<1 else 'higher')+' observed congestion odds in Clear than Clouds'
    story.append(paragraph(f"Congestion is strictly above 5,500. The intersection differs from the independence product by {prob['independence_difference']:.6f}, so empirical equality fails. This is a descriptive comparison, not a population hypothesis test. The odds ratio indicates {odds_text}. Counts and denominators are saved in probabilities.json."))
    story.append(heading('Dashboard interpretation and decisions'))
    story.append(paragraph(f'Temperature spans {celsius.min():.1f} to {celsius.max():.1f} Celsius. Among congested hours, the central 90% spans {lo:.1f} to {hi:.1f} Celsius. High traffic occurs across a broad range; temperature is not a sufficient explanation. The maximum count, {peak.traffic_volume:,}, occurs at {peak.temp-273.15:.1f} Celsius on {peak.date_time}. The {int(hourly.traffic_volume.eq(0).sum())} zero counts need source review, rather than automatic deletion. Invalid zero-Kelvin readings were repaired before plotting.'))
    top,bottom=weather.iloc[0],weather.iloc[-1]
    story.append(paragraph(f'Weather means are highest in {top.weather_main} ({top.average_traffic:.1f}) and lowest in {bottom.weather_main} ({bottom.average_traffic:.1f}), a difference of {top.average_traffic-bottom.average_traffic:.1f} vehicles/hour. Rare samples need caution. Prioritise busy hours and compare travel windows under matched conditions; weather associations do not establish causation.'))
    story.append(paragraph('The editable Power BI dashboard contains the required charts, cards, quality page and slicers. Desktop refresh and DAX/Python comparisons pass. Sources: supplied CSV, queries.sql, outputs tables, DECISIONS.md and powerbi/desktop_model_verification.json.'))
    return save(P1/'Data_Analytics_Insights_Report.pdf',story)

def methodology():
    audit=load(P2/'data/data_audit.json');q=audit['feature_metadata']['quartiles'];c=audit['changes']
    story=[paragraph('Python methodology and findings',TITLE),paragraph('Sujatha. The Python workflow loads the preserved source CSV, validates it, produces separate observation/hourly tables, engineers descriptive features, saves plots and answers CLI queries.'),heading('Data preparation and audit')]
    story.append(table(['Measure','Result'],[['Input rows',audit['raw_rows']],['Exact duplicates removed',c['exact_duplicates_removed']],['Temperature repairs',c['temp_imputed']],['Rainfall repairs',c['rain_1h_imputed']],['Clean observations',audit['clean_observation_rows']],['Distinct hours',audit['hourly_rows']]]))
    story.append(paragraph('The schema is checked before processing. Categories are standardised and timestamps validated. Impossible or missing sensors receive same-calendar-month medians, with a logged fallback. Invalid traffic targets are removed, never imputed. The rainfall ceiling of 9,000 mm is provisional because the brief says 9K mm. Exact duplicate rows are removed; different weather descriptions at one timestamp remain observations. Conflicting traffic counts stop processing.'))
    story.append(heading('Feature definitions and leakage controls'))
    story.append(paragraph(f'Descriptive features include hour, weekday, weekend, holiday, cyclic hour/weekday encodings, Celsius, one-hot weather, severe/low-visibility flags and z-scores for temperature and cloud cover. Full-data traffic quartiles are {q[0]:.1f}, {q[1]:.1f}, {q[2]:.1f}. Fixed dashboard bands remain separate. For ML, raw sensors are reconstructed and imputers, scalers and quartiles are fitted on training data only. Target-derived predictors are excluded.'))
    story.extend([PageBreak(),heading('Application, logging and findings'),paragraph('The CLI supports hourly averages, weekday/weekend comparison, high-traffic periods and date/time lookup. Invalid choices, numeric arguments and malformed dates log ERROR and exit 2. Missing hours are reported as absent. Each module has a named logger; only entry points configure console/file handlers. Logs include timestamp, level, module and message. INFO records milestones, WARNING repairs, ERROR failures and optional DEBUG intermediate thresholds. Print is used only for user-facing CLI answers.')])
    picture=Image(str(P2/'figures/hourly_demand.png'),width=440,height=220);story.append(picture)
    x=pd.read_csv(P2/'data/hourly_features.csv');means=x.groupby('hour').traffic_volume.mean();days=x.groupby('is_weekend').traffic_volume.mean()
    story.append(paragraph(f'The hourly mean peaks at {int(means.idxmax()):02}:00 ({means.max():.1f} vehicles/hour) and reaches its minimum at {int(means.idxmin()):02}:00 ({means.min():.1f}). Weekday and weekend means are {days.loc[0]:.1f} and {days.loc[1]:.1f}. These aggregates mix weather and seasons, so they do not identify a causal commuting effect. The weather plot requires category-count checks; the temperature density plot shows broad overlap and a weak overall relationship. All four plots have saved interpretations.'))
    story.append(paragraph('Run pipeline.py before the CLI. Tests cover schema, sensor repair, duplicates, target conflicts, category boundaries and error paths. The Git history records project stages as they were executed. Sources: pipeline.py, feature_engineering.py, visualizations.py, mini_app.py, data/data_audit.json, pipeline.log, figures/ and TEST_RESULTS.txt.'))
    return save(P2/'Python_Methodology_Report.pdf',story)

def advanced():
    scores=pd.read_csv(P3/'outputs/model_comparison.csv');contract=load(P3/'outputs/model_contract.json');clusters=pd.read_csv(P3/'outputs/cluster_profiles.csv');selection=pd.read_csv(P3/'outputs/cluster_selection.csv');rules=pd.read_csv(P3/'outputs/association_rules_training.csv');holdout=pd.read_csv(P3/'outputs/association_rule_holdout.csv');shap=pd.read_csv(P3/'outputs/shap_importance.csv');monitor=load(P3/'outputs/monitoring.json');recs=load(P3/'outputs/recommendations.json');registry=load(P3/'outputs/model_registry.json');port=load(P3/'outputs/tracking_portability.json')
    story=[paragraph('Final capstone report',TITLE),paragraph('Sujatha. SQL and descriptive analysis establish recorded traffic patterns; the logged Python pipeline supplies hourly data; models, explanations and travel-window recommendations extend the analysis into a deployment simulation.'),heading('Prediction task and evaluation')]
    story.append(paragraph(f"Training uses pre-2016 observations ({contract['train_rows']:,}), validation uses 2016 ({contract['validation_rows']:,}) and testing uses 2017 onward ({contract['test_rows']:,}). Training-only traffic quartiles are {contract['training_quartiles']}. Time, holiday and weather features are shared across tasks. No traffic target or derived category is a predictor. Sensor reconstruction prevents descriptive full-data medians entering ML. Validation MAE selects regression and validation F1 selects classification; test metrics are for reporting."))
    story.append(paragraph('Weather is observed in the target hour. Regression is conditional demand estimation, not forecasting unknown future weather. Classification labels combine High/Severe quartile congestion with provisional severe or low-visibility weather. There are no verified accidents; classification scores measure reproduction of the synthetic rule.'))
    story.append(heading('Held-out supervised and neural results'))
    rows=[]
    for row in scores[scores.split.eq('test')].itertuples():
        values=f'MAE {row.MAE:.2f}; R2 {row.R2:.4f}' if row.task=='regression' else f'Accuracy {row.accuracy:.4f}; precision {row.precision:.4f}; recall {row.recall:.4f}; F1 {row.F1:.4f}; ROC AUC {row.ROC_AUC:.4f}'
        rows.append([row.model,values])
    story.append(table(['Model','Test performance'],rows,[160,308]))
    story.append(paragraph(f"Validation selected {contract['regression_model']} and {contract['classification_model']}. The forest reduces demand error relative to Ridge. Classification needs precision, recall and confusion-matrix inspection as well as accuracy. Strong proxy scores establish neither accident validity nor safe deployment."))
    story.extend([PageBreak(),heading('Neural network and explanation')])
    history=pd.read_csv(P3/'outputs/neural_training_history.csv')
    story.append(paragraph(f'The feed-forward demand network has 64 and 32 ReLU units and Adam optimisation. Target values are scaled using training statistics. Chronological validation controls early stopping: 12 epochs without at least one vehicle/hour improvement, maximum 120 epochs. The actual run completed {len(history)} epochs, retaining its best checkpoint. The brief permits a demand network; sequential LSTM capabilities are not claimed.'))
    validation=load(P3/'outputs/shap_validation.json')
    story.append(paragraph(f"SHAP explains the comparable forest, as allowed by the brief, rather than the network directly. It uses training-node-count expectations and {validation['samples']} seeded held-out examples. Maximum reconstruction error is {validation['maximum_additivity_gap']:.2e}. Leading mean absolute contributions are {', '.join(shap.head(4).feature)}. The leading hour-cycle and weekend features indicate that the forest relies on recurring time patterns. Magnitudes give neither effect direction nor causality, and the network may behave differently."))
    story.append(heading('Traffic clusters'))
    best=int(selection.sort_values('validation_silhouette',ascending=False).iloc[0].k)
    story.append(paragraph(f'MiniBatchKMeans uses standardised cyclical hour, traffic volume and severe-weather indicator. Training fits k=2 through 6; validation silhouette on at most 2,000 seeded rows selects k={best}. Profiles below are evaluated on the held-out period.'))
    story.append(table(['Cluster','Test hours','Mean traffic','Mean hour','Modal weather'],[[r.cluster,r.count,f'{r.mean_traffic:.1f}',f'{r.mean_hour:.1f}',r.main_weather] for r in clusters.itertuples()]))
    story.append(paragraph('Profiles distinguish low overnight demand and busier daytime conditions. Mean hour can mislead around midnight, so inspect hour distributions too. Scaling and the assumed weather mapping affect distances; clusters are descriptive groupings, not permanent natural traffic regimes.'))
    rule=rules.iloc[0];held=holdout.iloc[0]
    story.append(heading('Association rules'))
    story.append(paragraph(f"Exact enumeration considers one to three antecedent items from day type, time band and weather, with quartile congestion as consequent. Minimum support is .01 and confidence .2. Highest training lift: {rule.antecedent} => {rule.consequent}; support {rule.support:.4f}, confidence {rule.confidence:.4f}, lift {rule.lift:.3f}. Its test confidence is {held.test_confidence:.4f} and lift {held.test_lift:.3f}. In plain language, {rule.confidence*100:.1f}% of matching clear weekend-night observations have Low congestion in training, compared with {held.test_confidence*100:.1f}% in testing. All training rules are evaluated on holdout; independently mined test rules are also retained. Narrow support and changing prevalence limit utility; association is not causation."))
    story.extend([PageBreak(),heading('Travel-window recommendations')])
    story.append(paragraph('The engine matches requested day type, optional weather and allowed hours to training-period history. Raw missing readings reach the saved training-fitted imputer. It ranks model-estimated mean demand and requires at least 20 matching hours per window. The CLI returns 1-10 windows using --limit. Recommendations concern timing on one corridor; they are not personalised route selection.'))
    for row in recs:story.append(paragraph(row['recommendation']))
    story.append(paragraph('The estimated volume is not measured travel time or a safety guarantee. Unsupported weather and insufficient support are rejected; the engine should not extrapolate silently.'))
    story.append(heading('MLflow as the advanced technique'))
    story.append(paragraph(f"MLflow records algorithms, parameters, validation/test metrics, signatures and run IDs. It was selected because the brief lists it and the comparison needs reproducible provenance. Saved models also have version names and SHA256 hashes. The tracking archive contains the fresh runs and restores into a separate runtime directory. After relocation, {len(port['run_artifacts'])} saved-model downloads matched hashes and {port['native_model_manifests_checked']} native manifests resolved. This helps audit comparisons and reuse artifacts; it does not prevent leakage or establish model validity. The same platform supports MLOps, with distinct evidence for deployment and monitoring."))
    story.append(heading('API, monitoring and alerting'))
    story.append(paragraph(f"FastAPI serves the selected demand model with a version identifier. Schema, sensor ranges and dates are validated; invalid requests return 422. In-process tests and a real localhost HTTP smoke test passed, and the smoke-test server was stopped. Monitoring checks KS statistic above .2 or MAE above 1.25 times reference. Normal control: {monitor['normal_control']['status']}; deliberately shifted control: {monitor['synthetically_shifted_control']['status']}; historical holdout: {monitor['historical_holdout']['status']}. These are offline exercise checks, not calibrated service levels or continuous production monitoring."))
    story.append(heading('Limits and next deployment steps'))
    story.append(paragraph('The historical corridor and proxy labels limit generalisation. Real-outcome validation, current road coverage, adequate condition-level samples, human release approval and operational monitoring are needed before real-world use. The separate fairness report examines coverage, uneven errors, governance and resource trade-offs. No accident prevention or environmental savings are claimed. Reproduce using README commands and requirements-lock.txt. Sources: supplied instructions/CSV, DECISIONS.md, model_contract.json, model_comparison.csv, cluster/rule tables, SHAP checks, API/monitoring evidence and model_registry.json.'))
    return save(P3/'Final_Capstone_Report.pdf',story)

def fairness():
    sub=pd.read_csv(P3/'outputs/subgroup_metrics.csv');registry=load(P3/'outputs/model_registry.json')
    story=[paragraph('Bias, fairness and responsible deployment',TITLE),paragraph('Sujatha. This assessment uses recorded condition-level errors and known data limitations. The accident-risk target is synthetic; it contains no verified accidents, casualties or individual risk outcomes.'),heading('Coverage and proxy limitations'),paragraph('The dataset covers one historical westbound I-94 corridor. It cannot represent other directions, roads, current traffic or demographic groups. Partial years and missing periods affect sampling. Weather labels can repeat timestamps; the hourly selection policy changes category prevalence. The proxy combines training-quartile congestion with a provisional severe/low-visibility mapping. Excluding target-derived predictors prevents direct leakage, but high classification accuracy still measures imitation of that rule.'),heading('Held-out errors across recorded conditions')]
    story.append(table(['Dimension','Group','n','MAE','Proxy recall','Positives'],[[r.dimension,r.group,r.n,f'{r.MAE:.1f}','N/A' if pd.isna(r.proxy_recall) else f'{r.proxy_recall:.3f}',r.proxy_positive_count] for r in sub.itertuples()],[82,94,60,70,82,80]))
    story.append(paragraph('Recall is undefined where there are no positive proxy cases. Small samples, such as Smoke, cannot support stable conclusions. Compare counts with errors before prioritising a condition. These checks measure robustness across observed conditions; they do not measure demographic fairness. No age, race, sex, disability or income variables are supplied or inferred.'))
    story.extend([PageBreak(),heading('Governance before deployment'),paragraph('A named human owner should approve dataset definitions, proxy mappings, model releases and monitoring thresholds. Source hashes, split dates, feature contracts, run IDs and model versions support investigation and rollback. Review drift alerts before retraining or promoting a model. Independent validation using real outcomes is necessary before any safety application; this demonstration should not control signals or automate safety decisions.'),paragraph('Access controls and retention rules should match any future data collection. The supplied fields contain no personally identified mobility records, but fine-grained future trajectories could create privacy risks. Publish clear scope and uncertainty to users, including missing-hour coverage, supported conditions and the difference between historical timing advice and measured journey time.'),heading('Sustainability and resource trade-offs')])
    total=sum(x['training_seconds'] for x in registry)
    story.append(paragraph(f'The five recorded fit durations total {total:.2f} seconds, excluding data processing, explanation, orchestration and artifact packaging. These wall-clock times depend on the current environment; they are not energy measurements. The compact two-layer network and bounded tree counts limit experimental scope. The linear baseline remains useful for comparing the accuracy benefit of more computation.'))
    story.append(paragraph('No GPU energy, electricity mix or emissions were measured. No carbon savings are asserted. Reuse unchanged source data and saved models, avoid unnecessary repeated training, and evaluate inference latency and model size alongside accuracy. Operational energy monitoring would be needed for an environmental claim.'))
    story.append(heading('Evidence and remaining uncertainty'))
    story.append(paragraph('Sources: subgroup_metrics.csv, model_registry.json, model_contract.json, monitoring.json, DECISIONS.md and the supplied Capstone Project Instructions. Obtain programme clarification on the ambiguous rainfall cutoff, observed-holiday convention and severe-weather mapping. Deployment also needs current multi-corridor evidence, adequate subgroup samples and an agreed escalation process.'))
    return save(P3/'Bias_and_Fairness_Report.pdf',story)

if __name__=='__main__':
    import sys
    sys.path.insert(0,str(P2))
    from pipeline import configure_logging
    configure_logging(ROOT/'reports/reports.log')
    counts={'part1':analytics(),'part2':methodology(),'final':advanced(),'fairness':fairness()}
    if counts['part1']>2 or counts['part2']>2:raise RuntimeError('A required short report exceeds two pages')
    (ROOT/'reports/page_counts.json').write_text(json.dumps(counts,indent=2)+'\n',encoding='utf-8')
