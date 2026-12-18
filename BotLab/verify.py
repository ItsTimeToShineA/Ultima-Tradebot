"""Validate completed, chronological walk-forward results without broker access."""
from pathlib import Path
import sys
import pandas as pd
import numpy as np

def verify(folder):
    folder=Path(folder)
    g=folder/'gold'
    if not g.is_dir():g=folder.parents[1]/'GoldWF'/'reference'
    f=pd.read_csv(folder/'folds.csv')
    tr=pd.read_csv(folder/'trades.csv')
    train=pd.read_csv(folder/'training.csv')
    assert set(f.bot)=={'V16','Hybrid','Turbo','Snow5','R2'}
    assert len(train)==121
    for (bot,month),group in train.groupby(['bot','month']):
        assert all(pd.Period(x,'M')+3==pd.Period(month,'M') for x in group.train_from)
        start=f[f.bot==bot].iloc[0].start
        score=(100*(group.end/start-1)-.5*group.dd).where(group.trades>0,-1e9)
        assert (f.loc[(f.bot==bot)&(f.month==month),'option']==group.loc[score.idxmax(),'option']).all()
    gf=pd.read_csv(g/'folds.csv').query("policy=='best'").assign(bot='GoldWF')
    gt=pd.read_csv(g/'trades.csv').query("policy=='best'").assign(bot='GoldWF')
    gt['month']=gt.entry.str[:7]
    tr=pd.concat([tr,gt.rename(columns={'net_eur':'net'})],ignore_index=True)
    f=pd.concat([f,gf],ignore_index=True)
    assert len(f)==132 and not f.duplicated(['bot','month','stress']).any()
    assert (tr.entry.str[:7]==tr.month).all() and (tr.exit.str[:7]==tr.month).all()
    assert (pd.to_datetime(tr.entry)<=pd.to_datetime(tr.exit)).all()
    report=[]
    for (bot,stress),group in f.groupby(['bot','stress']):
        assert list(group.month)==list(pd.period_range('2025-12','2026-10',freq='M').astype(str))
        a=group.iloc[0].start
        cash=peak=a;dd=0
        for r in group.itertuples():
            z=tr[(tr.bot==bot)&(tr.month==r.month)&(tr.stress==stress)]
            assert len(z)==r.trades and (z.net>0).sum()==r.wins
            np.testing.assert_allclose(cash,r.start,atol=.00001)
            for net in z.net:
                cash+=net
                peak=max(cash,peak)
                dd=max(dd,100*(1-cash/peak))
            np.testing.assert_allclose(cash,r.end,atol=.00001)
        report.append([bot,stress,a,cash,int(group.trades.sum()),int(group.wins.sum()),dd,(group.trades>0).sum()])
    return pd.DataFrame(report,columns='bot stress start end trades wins closed_dd_pct active_months'.split())

if __name__=='__main__':
    folder=Path(sys.argv[1]) if len(sys.argv)>1 else Path(__file__).parent/'reference'
    print(verify(folder).round(2).to_string(index=False))
