"""Replay archived pre-portfolio MT5 signals. No imitation of the missing original fills."""
from pathlib import Path
import math
import pandas as pd
import numpy as np
ROOT=Path(__file__).resolve().parents[1]
HOLD=[7200,60,480,180,720,1440,180,360,180,120,180,180,180]

def bars(symbol):
    b=pd.read_csv(ROOT/(symbol+'.pro_M1_20250.csv'),sep='\t')
    b.index=pd.to_datetime(b.iloc[:,0]+' '+b.iloc[:,1],format='%Y.%m.%d %H:%M:%S')
    b.columns='date time o h l c tick volume spread'.split()
    if not b.index.is_unique or not b.index.is_monotonic_increasing:raise ValueError(symbol)
    return b

def setup(delay=1):
    signals=pd.read_csv(ROOT/'BotLab/signals.csv',parse_dates=['minute']).sort_values('minute',kind='stable')
    fx=bars('EURUSD').c
    fx.index+=pd.Timedelta(minutes=1)
    markets=[]
    for symbol in ['GOLD','US100']:
        b=bars(symbol)
        b['fx']=fx.reindex(b.index,method='ffill')
        markets.append(b)
    def replay(bot,choice,start,end,cap,stress):
        s=signals[(signals.minute>=start)&(signals.minute<end)]
        if bot=='Snow5':s=s[s.module<5]
        cash=peak=cap
        dd=0.; active=[]; done=[]
        def settle(now):
            nonlocal cash,peak,dd
            while active and active[0][0]<=now:
                close,opened,net,*_=active.pop(0)
                cash+=net
                peak=max(cash,peak)
                dd=max(dd,100*(1-cash/peak))
                done.append((opened,close,net))
        mult=(1.5 if stress else 1.) * (2 if bot=='Snow5' else 1)
        for r in s.itertuples():
            k=r.module
            nas=k==12
            m=markets[int(nas)]
            t=r.minute+pd.Timedelta(minutes=delay)
            if t>=end: continue
            settle(t-pd.Timedelta(seconds=1))
            if t not in m.index or len(active)>=2 or any(x[3]!=r.signal_side or x[4]==k for x in active):continue
            i=m.index.get_loc(t)
            rate=m.fx.iat[i]
            d=r.signal_side
            pt=.1 if nas else .01
            unit=20 if nas else 100
            slip=pt*10*mult
            spread=max(.9 if nas else .20,m.spread.iat[i]*pt)*mult
            entry=m.o.iat[i]+(spread if d>0 else 0)+d*slip
            dist=abs(r.entry-r.sl)
            risk=1.10*((dist+2*slip)*unit/rate+(2 if nas else 8)*mult)
            room=min(cash*choice,cash*.02-sum(x[5] for x in active))
            nom=cash*7.5-sum(x[6] for x in active)
            lots=math.floor(min(room/risk,nom*rate/(unit*entry),15)*1000)/1000
            if lots<.001 or dist<=spread+slip:continue
            stop=entry-d*dist
            target=entry+d*abs(r.tp-r.entry)
            j=min(m.index.searchsorted(t+pd.Timedelta(minutes=HOLD[k])),m.index.searchsorted(end)-1)
            if j<=i:continue
            z=m.iloc[i:j]
            off=np.maximum(.9 if nas else .20,z.spread.to_numpy()*pt)*mult if d<0 else np.zeros(len(z))
            bad=d*((z.l if d>0 else z.h).to_numpy()+off-stop)<=0
            good=d*((z.h if d>0 else z.l).to_numpy()+off-target)>=0
            hit=np.flatnonzero(bad|good)
            if len(hit):
                u=hit[0];j=i+u
                px=d*min(d*stop,d*(m.o.iat[j]+off[u])) if bad[u] else target
            else:px=m.o.iat[j]+(max(.9 if nas else .20,m.spread.iat[j]*pt)*mult if d<0 else 0)
            swap=(m.index[j].date()-t.date()).days*.00025*entry*mult
            net=lots*(unit*(d*(px-d*slip-entry)-swap)/m.fx.iat[j]-(2 if nas else 8)*mult)
            active.append((m.index[j],t,net,d,k,lots*risk,lots*unit*entry/rate))
            active.sort()
        settle(end)
        return cash,dd,done
    return replay
