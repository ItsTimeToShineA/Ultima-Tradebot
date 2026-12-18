"""Sensitivity of the five-module replay to entry delay at unchanged monthly selections."""
from pathlib import Path
import pandas as pd
from snow import setup
root=Path(__file__).parent
folds=pd.read_csv(root/'reference/folds.csv')
rows=[]
for delay in [1,2,5]:
    replay=setup(delay)
    for stress in [False,True]:
        g=folds[(folds.bot=='Snow5')&(folds.stress==stress)]
        cap=100.
        count=0
        for r in g.itertuples():
            m=pd.Timestamp(r.month+'-01')
            cap,dd,z=replay('Snow5',r.option,m,m+pd.DateOffset(months=1),cap,stress)
            if delay==1:assert abs(cap-r.end)<1e-6
            count+=len(z)
        rows.append(dict(delay_minutes=delay,cost_multiple=3 if stress else 2,end=cap,trades=count))
print(pd.DataFrame(rows))
pd.DataFrame(rows).to_csv(root/'reference/delay.csv',index=False)
