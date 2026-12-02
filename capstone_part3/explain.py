"""Check SHAP additivity for the saved comparable forest demand model."""
import json
import logging
import sys
import joblib
import numpy as np
import pandas as pd
import shap
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from common import ROOT,HERE,dataset

logger=logging.getLogger(__name__)


def explain(X=None,tr=None,te=None):
    if X is None:_,X,tr,_,te,_=dataset()
    tree=joblib.load(HERE/'models/random_forest_regressor.joblib')
    explain_X=tree.named_steps['features'].transform(X[te].sample(100,random_state=42))
    # Tree-path-dependent expectations use training node counts, avoiding a mismatched background.
    explainer=shap.TreeExplainer(tree.named_steps['model'],feature_perturbation='tree_path_dependent')
    values=explainer.shap_values(explain_X,check_additivity=True)
    names=tree.named_steps['features'].get_feature_names_out()
    importance=pd.DataFrame({'feature':names,'mean_absolute_SHAP':np.abs(values).mean(axis=0)}).sort_values('mean_absolute_SHAP',ascending=False)
    importance.to_csv(HERE/'outputs/shap_importance.csv',index=False)
    reconstructed=np.asarray(values).sum(axis=1)+float(np.asarray(explainer.expected_value).ravel()[0])
    gap=float(np.max(np.abs(reconstructed-tree.named_steps['model'].predict(explain_X))))
    if gap>1e-5:raise ValueError(f'SHAP reconstruction gap exceeds tolerance: {gap}')
    (HERE/'outputs/shap_validation.json').write_text(json.dumps({'explained_model':'random_forest_regressor','samples':100,
          'method':'tree_path_dependent; training tree node counts supply expectation','maximum_additivity_gap':gap,
          'tolerance':1e-5,'status':'PASS','scope':'Comparable demand model, not a direct explanation of the neural network.'},indent=2))
    fig,ax=plt.subplots(figsize=(9,5));top=importance.head(12).iloc[::-1]
    ax.barh(top.feature,top.mean_absolute_SHAP);ax.set(xlabel='Mean absolute SHAP value (vehicles/hour)',title='Comparable forest demand explanations')
    fig.tight_layout();fig.savefig(HERE/'figures/shap_importance.png',dpi=150);plt.close(fig)
    logger.info('SHAP explanation passed additivity check; max gap %.10f',gap)


if __name__=='__main__':
    sys.path.insert(0,str(ROOT/'capstone_part2'));from pipeline import configure_logging
    configure_logging(HERE/'explanation.log');explain()
