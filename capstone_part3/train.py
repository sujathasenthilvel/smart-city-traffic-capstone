"""Train, validate, track and explain the capstone models on fixed chronological splits."""
import copy
import hashlib
import itertools
import json
import logging
from pathlib import Path
import sys
import time
import joblib
import numpy as np
import pandas as pd
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from sklearn.pipeline import Pipeline
from sklearn.linear_model import Ridge, LogisticRegression
from sklearn.ensemble import RandomForestClassifier, RandomForestRegressor
from sklearn.neural_network import MLPRegressor
from sklearn.cluster import MiniBatchKMeans
from sklearn.preprocessing import StandardScaler
from sklearn.metrics import (mean_absolute_error, r2_score, accuracy_score, precision_score,
                            recall_score, f1_score, roc_auc_score, silhouette_score, confusion_matrix)
from common import ROOT, HERE, dataset, preprocessor
sys.path.insert(0, str(ROOT / 'capstone_part2'))
from pipeline import configure_logging

logger = logging.getLogger(__name__)


def metrics(y, prediction, score=None):
    if score is None:
        return {'MAE': float(mean_absolute_error(y,prediction)), 'R2': float(r2_score(y,prediction))}
    return {'accuracy': float(accuracy_score(y,prediction)), 'precision': float(precision_score(y,prediction,zero_division=0)),
            'recall': float(recall_score(y,prediction,zero_division=0)), 'F1': float(f1_score(y,prediction,zero_division=0)),
            'ROC_AUC': float(roc_auc_score(y,score)) if len(np.unique(y)) > 1 else None}


def mine_rules(frame, destination):
    """Exact categorical association mining, antecedents of size 1-3, congestion consequent."""
    data = pd.DataFrame({'day_type': np.where(frame.date_time.dt.day_of_week.ge(5),'Weekend','Weekday'),
                         'time_band': pd.cut(frame.date_time.dt.hour, [-1,5,9,15,19,23],
                                             labels=['Night','Morning','Midday','Evening','Late']),
                         'weather': frame.weather_main, 'congestion': frame.congestion_category})
    prior = data.congestion.value_counts(normalize=True)
    rows=[]
    for size in [1,2,3]:
        for fields in itertools.combinations(['day_type','time_band','weather'],size):
            fields=list(fields)
            denominator=data.groupby(fields,observed=True).size()
            for key, count in data.groupby(fields+['congestion'],observed=True).size().items():
                antecedent=key[:-1]
                n=int(denominator.loc[antecedent[0] if len(antecedent)==1 else antecedent])
                support=count/len(data); confidence=count/n
                if support >= .01 and confidence >= .2:
                    rows.append({'antecedent': ' AND '.join(f'{a}={b}' for a,b in zip(fields,antecedent)),
                                 'consequent': key[-1], 'count': int(count), 'support': support,
                                 'confidence': confidence, 'lift': confidence/prior[key[-1]]})
    result=pd.DataFrame(rows).sort_values(['lift','support'],ascending=False)
    result.to_csv(destination,index=False)
    logger.info('Mined %s rules with support >=.01 and confidence >=.2',len(result))
    return result


def run():
    import mlflow
    from mlflow.models import infer_signature
    outputs=HERE/'outputs'; models=HERE/'models'; figures=HERE/'figures'
    for folder in [outputs,models,figures]: folder.mkdir(parents=True,exist_ok=True)
    frame,X,tr,va,te,q=dataset()
    from tracking import prepare,export_runtime
    tracking_database=prepare()
    mlflow.set_tracking_uri('sqlite:///'+tracking_database.resolve().as_posix())
    experiment_name='traffic-capstone-chronological'
    if mlflow.get_experiment_by_name(experiment_name) is None:
        mlflow.create_experiment(experiment_name,artifact_location=(HERE/'.tracking_runtime/artifacts/traffic').resolve().as_uri())
    mlflow.set_experiment(experiment_name)
    registry=[]; scores=[]; fitted={}
    algorithms={
        'ridge': ('regression', Ridge(alpha=10)),
        'random_forest_regressor': ('regression', RandomForestRegressor(n_estimators=100,max_depth=18,min_samples_leaf=3,n_jobs=2,random_state=42)),
        'logistic_regression': ('classification', LogisticRegression(max_iter=1200,class_weight='balanced',random_state=42)),
        'random_forest_classifier': ('classification', RandomForestClassifier(n_estimators=100,max_depth=16,min_samples_leaf=3,class_weight='balanced',n_jobs=2,random_state=42))}
    for name,(task,estimator) in algorithms.items():
        y=frame.traffic_volume if task=='regression' else frame.high_risk
        model=Pipeline([('features',preprocessor()),('model',estimator)])
        start=time.perf_counter()
        with mlflow.start_run(run_name=name) as active:
            model.fit(X[tr],y[tr]); elapsed=time.perf_counter()-start
            mlflow.log_params({'algorithm':name,'seed':42,'training_rows':int(tr.sum()),'features':'no traffic-derived predictors',
                               'train_end':'2015-12-31','validation_year':2016,'test_start':'2017-01-01',
                               **{k:v for k,v in estimator.get_params().items() if isinstance(v,(str,int,float,bool))}})
            for split, mask in [('validation',va),('test',te)]:
                pred=model.predict(X[mask]); probability=model.predict_proba(X[mask])[:,1] if task=='classification' else None
                values=metrics(y[mask],pred,probability)
                scores.append({'model':name,'task':task,'split':split,**values})
                mlflow.log_metrics({split+'_'+k:v for k,v in values.items() if v is not None})
                if split=='test':
                    pd.DataFrame({'date_time':frame.loc[mask,'date_time'],'actual':y[mask], 'prediction':pred}).to_csv(outputs/(name+'_test_predictions.csv'),index=False)
                    if task=='classification':
                        np.savetxt(outputs/(name+'_confusion_matrix.csv'),confusion_matrix(y[mask],pred,labels=[0,1]),delimiter=',',fmt='%d')
            path=models/(name+'.joblib'); joblib.dump(model,path)
            mlflow.log_metric('training_seconds',elapsed)
            mlflow.log_artifact(str(path),artifact_path='models')
            # Native model packaging records inference signature and environment as well as the joblib artifact.
            mlflow.sklearn.log_model(model,name=name,signature=infer_signature(X[tr].head(3),model.predict(X[tr].head(3))),
                                    input_example=X[tr].head(3),skops_trusted_types=['numpy.dtype','sklearn.tree._tree.Tree'],
                                    pip_requirements=['scikit-learn==1.9.1','numpy==2.5.5','pandas==3.1.2','scipy==1.18.1'])
            registry.append({'version':name+'-v1','task':task,'path':path.relative_to(HERE).as_posix(),
                             'sha256':hashlib.sha256(path.read_bytes()).hexdigest(),'mlflow_run_id':active.info.run_id,'training_seconds':elapsed})
        fitted[name]=model
        logger.info('Trained and tracked %s in %.2fs',name,elapsed)
    comparison=pd.DataFrame(scores)
    selected_reg=comparison.query("task == 'regression' and split == 'validation'").sort_values('MAE').iloc[0].model
    selected_clf=comparison.query("task == 'classification' and split == 'validation'").sort_values('F1',ascending=False).iloc[0].model
    # Two hidden layers form a feed-forward deep demand network. Chronological validation controls stopping.
    prep=preprocessor(); A=prep.fit_transform(X[tr]); B=prep.transform(X[va]); C=prep.transform(X[te])
    y=frame.traffic_volume; mean=float(y[tr].mean()); std=float(y[tr].std(ddof=0))
    network=MLPRegressor(hidden_layer_sizes=(64,32),activation='relu',solver='adam',learning_rate_init=.001,
                         batch_size=256,random_state=42,max_iter=1)
    history=[]; best=None; best_loss=float('inf'); patience=0; start=time.perf_counter()
    with mlflow.start_run(run_name='deep_demand_network') as active:
        for epoch in range(1,121):
            network.partial_fit(A,(y[tr]-mean)/std)
            validation_mae=mean_absolute_error(y[va],network.predict(B)*std+mean)
            history.append({'epoch':epoch,'validation_MAE':validation_mae,'train_loss_scaled':network.loss_})
            mlflow.log_metric('validation_MAE',validation_mae,step=epoch)
            if validation_mae < best_loss-1:
                best_loss=validation_mae;best=copy.deepcopy(network);patience=0
            else: patience+=1
            if patience >= 12: break
        network_bundle={'preprocessor':prep,'network':best,'target_mean':mean,'target_std':std}
        joblib.dump(network_bundle,models/'deep_demand_network.joblib')
        for split,Z,mask in [('validation',B,va),('test',C,te)]:
            values=metrics(y[mask],best.predict(Z)*std+mean)
            scores.append({'model':'deep_demand_network','task':'regression','split':split,**values})
            mlflow.log_metrics({split+'_'+k:v for k,v in values.items()})
        mlflow.log_params({'hidden_layers':'64,32','activation':'relu','seed':42,'epochs':len(history),
                           'stopping':'chronological 2016 validation MAE; patience12; minimum1 vehicle'})
        mlflow.log_artifact(str(models/'deep_demand_network.joblib'))
        registry.append({'version':'deep_demand_network-v1','task':'deep_learning',
                         'path':'models/deep_demand_network.joblib','mlflow_run_id':active.info.run_id,
                         'sha256':hashlib.sha256((models/'deep_demand_network.joblib').read_bytes()).hexdigest(),
                         'training_seconds':time.perf_counter()-start})
    pd.DataFrame(history).to_csv(outputs/'neural_training_history.csv',index=False)
    fig,ax=plt.subplots(figsize=(8,4)); ax.plot(pd.DataFrame(history).epoch,pd.DataFrame(history).validation_MAE)
    ax.set(xlabel='Epoch',ylabel='Validation MAE (vehicles/hour)',title='Demand network chronological validation')
    fig.tight_layout(); fig.savefig(figures/'neural_training.png',dpi=150); plt.close(fig)
    comparison=pd.DataFrame(scores);comparison.to_csv(outputs/'model_comparison.csv',index=False)
    (outputs/'model_registry.json').write_text(json.dumps(registry,indent=2),encoding='utf-8')
    contract={'regression_model':selected_reg,'classification_model':selected_clf,'training_quartiles':q.tolist(),
              'numeric_features':list(X.select_dtypes('number').columns),'categorical_features':['weather_main'],
              'train_rows':int(tr.sum()),'validation_rows':int(va.sum()),'test_rows':int(te.sum()),
              'prediction_scope':'Historical same-hour demand estimation using observed weather; not a weather forecast or validated accident risk.',
              'severe_weather':['Snow','Squall','Thunderstorm'],'low_visibility':['Fog','Haze','Mist','Smoke']}
    (outputs/'model_contract.json').write_text(json.dumps(contract,indent=2),encoding='utf-8')
    # K-means trained on training conditions, with held-out silhouette and profiles.
    cluster_frame=pd.DataFrame({'hour_sin':X.hour_sin,'hour_cos':X.hour_cos,
                                'traffic_volume':frame.traffic_volume,
                                'weather_severity':frame.weather_main.isin({'Snow','Squall','Thunderstorm'}).astype(int)})
    scaler=StandardScaler().fit(cluster_frame[tr]); Z=scaler.transform(cluster_frame)
    cluster_rows=[]; cluster_models={}
    for k in range(2,7):
        m=MiniBatchKMeans(n_clusters=k,random_state=42,n_init=10,batch_size=1024).fit(Z[tr])
        labels=m.predict(Z[va]); sil=silhouette_score(Z[va],labels,sample_size=min(2000,int(va.sum())),random_state=42)
        cluster_rows.append({'k':k,'validation_silhouette':sil,'train_inertia':m.inertia_});cluster_models[k]=m
    chosen=max(cluster_rows,key=lambda row:row['validation_silhouette'])['k']
    model=cluster_models[chosen]; labels=model.predict(Z[te]); profile=frame[te].copy();profile['cluster']=labels
    profile.assign(hour=profile.date_time.dt.hour).groupby('cluster').agg(
        count=('traffic_volume','size'),mean_traffic=('traffic_volume','mean'),mean_hour=('hour','mean'),
        main_weather=('weather_main',lambda s:s.mode().iloc[0])).to_csv(outputs/'cluster_profiles.csv')
    pd.DataFrame(cluster_rows).to_csv(outputs/'cluster_selection.csv',index=False)
    joblib.dump({'scaler':scaler,'model':model},models/'traffic_clusters.joblib')
    rules=mine_rules(frame[tr],outputs/'association_rules_training.csv')
    mine_rules(frame[te],outputs/'association_rules_test.csv')
    from evaluate_rules import evaluate
    evaluate()
    # Explain the comparable random forest trained on the same demand task, as allowed by the brief.
    from explain import explain
    explain(X,tr,te)
    # Fairness by observed condition, not unsupported demographic parity.
    chosen_model=fitted[selected_reg]; chosen_classifier=fitted[selected_clf]
    pred=chosen_model.predict(X[te]); cp=chosen_classifier.predict(X[te]); sub=frame[te].copy()
    sub['actual_proxy']=frame.loc[te,'high_risk'];sub['predicted_proxy']=cp;sub['absolute_error']=np.abs(pred-frame.loc[te,'traffic_volume'])
    sub['day_type']=np.where(sub.date_time.dt.day_of_week.ge(5),'Weekend','Weekday')
    subgroup=[]
    for field in ['day_type','weather_main']:
        for group,part in sub.groupby(field):
            subgroup.append({'dimension':field,'group':group,'n':len(part),'MAE':part.absolute_error.mean(),
                             'proxy_recall':recall_score(part.actual_proxy,part.predicted_proxy,zero_division=0) if part.actual_proxy.sum() else None,
                             'proxy_positive_count':int(part.actual_proxy.sum())})
    pd.DataFrame(subgroup).to_csv(outputs/'subgroup_metrics.csv',index=False)
    mlflow.search_runs(experiment_names=['traffic-capstone-chronological']).to_csv(outputs/'mlflow_runs.csv',index=False)
    export_runtime()
    logger.info('Training complete; selected by validation regression=%s classification=%s',selected_reg,selected_clf)


if __name__=='__main__':
    configure_logging(HERE/'training.log')
    try: run()
    except Exception:
        logger.exception('Training failed')
        sys.exit(1)
