"""Evaluate the same mined training rules on held-out observations."""
import logging
import sys
import numpy as np
import pandas as pd
from common import ROOT,HERE,dataset

logger=logging.getLogger(__name__)


def evaluate():
    frame,_,_,_,te,_=dataset();frame=frame[te]
    data=pd.DataFrame({'day_type':np.where(frame.date_time.dt.day_of_week.ge(5),'Weekend','Weekday'),
        'time_band':pd.cut(frame.date_time.dt.hour,[-1,5,9,15,19,23],labels=['Night','Morning','Midday','Evening','Late']),
        'weather':frame.weather_main,'congestion':frame.congestion_category})
    rules=pd.read_csv(HERE/'outputs/association_rules_training.csv');rows=[]
    for row in rules.itertuples():
        match=pd.Series(True,index=data.index)
        for condition in row.antecedent.split(' AND '):
            field,_,value=condition.partition('=');match &= data[field].eq(value)
        target=data.congestion.eq(row.consequent);n=int(match.sum());joint=int((match & target).sum())
        confidence=joint/n if n else float('nan');prior=float(target.mean())
        rows.append({'antecedent':row.antecedent,'consequent':row.consequent,'training_lift':row.lift,
                     'test_antecedent_count':n,'test_joint_count':joint,'test_support':joint/len(data),
                     'test_confidence':confidence,'test_lift':confidence/prior if prior else float('nan')})
    pd.DataFrame(rows).to_csv(HERE/'outputs/association_rule_holdout.csv',index=False)
    logger.info('Evaluated %s training rules on %s held-out observations',len(rows),len(data))


if __name__=='__main__':
    sys.path.insert(0,str(ROOT/'capstone_part2'));from pipeline import configure_logging
    configure_logging(HERE/'rule_evaluation.log');evaluate()
