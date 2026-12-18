"""Offline-only gold walk-forward. No terminal or trading API."""
import argparse
from itertools import product
from pathlib import Path
import numpy as np
import pandas as pd
from numba import njit

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
# Broker-day exclusion, no dependence on release values.
EVENTS = """
20250801 20250812 20250905 20250911 20250917 20251024 20251029 20251120
20251210 20251216 20251218 20260109 20260113 20260128 20260211 20260213
20260306 20260311 20260318 20260403 20260410 20260429 20260508 20260512
20260605 20260610 20260617 20260702 20260714 20260729 20260807 20260812
20260904 20260911 20260916 20261002 20261014 20261028
""".split()
CONFIGS = list(product((30,1,3,5,10,15),range(2),range(2),range(2),range(2)))
KEYS = ['minutes','dynamic','add','regime','news']
MONTHS = pd.period_range('2025-08','2026-10',freq='M')

def load(sym):
    b = pd.read_csv(ROOT/f'{sym}.pro_M1_20250.csv',sep='\t')
    b.index = pd.to_datetime(b.iloc[:,0]+' '+b.iloc[:,1],format='%Y.%m.%d %H:%M:%S')
    b.columns = 'date time o h l c volume real spread'.split()
    if not b.index.is_unique or not b.index.is_monotonic_increasing:
        raise ValueError('Check timestamps '+sym)
    if not np.isfinite(b.iloc[:,2:]).all().all() or (b.l<=0).any() or (b.spread<0).any() or (b.h<b[['o','c','l']].max(axis=1)).any() or (b.l>b[['o','c']].min(axis=1)).any():
        raise ValueError('Bad OHLC or spread '+sym)
    return b

def prepare():
    b=load('GOLD')
    fx=load('EURUSD').c
    fx.index += pd.Timedelta(minutes=1)
    rate=fx.reindex(b.index,method='ffill',tolerance=pd.Timedelta(minutes=5))
    # Every entry feature is lagged. One additional minute for execution.
    atr=pd.concat([b.h-b.l,(b.h-b.c.shift()).abs(),(b.l-b.c.shift()).abs()],axis=1).max(axis=1).rolling(14).mean()
    top=b.h.shift().rolling(10).max()
    low=b.l.shift().rolling(10).min()
    bo=(b.c>top).astype(int)-(b.c<low).astype(int)
    fade=((b.l<low)&(b.c>low)&(b.c>b.o)).astype(int)-((b.h>top)&(b.c<top)&(b.c<b.o)).astype(int)
    delta=b.c.ewm(span=20,adjust=False).mean()-b.c.ewm(span=50,adjust=False).mean()
    filtered=np.where(delta.abs()>.8*atr,bo.where(bo*delta>0,0),fade)
    minute=b.index.hour*60+b.index.minute
    ok=(minute>=480)&(minute<1170)&(b.index-b.index.to_series().shift(60)==pd.Timedelta(minutes=60))&rate.notna()
    shock=atr>2*atr.shift().rolling(60).median()
    b['basic']=bo.shift(2).where(ok,0)
    b['filtered']=pd.Series(filtered,index=b.index).where(~shock,0).shift(2).where(ok,0)
    b['atr']=atr.shift(2)
    b['fx']=rate
    b['news']=b.index.normalize().isin(pd.to_datetime(EVENTS))
    b['day']=b.index.day_of_year
    b['ts']=b.index.as_unit('ns').asi8//60000000000
    spec=pd.read_csv(ROOT/'Snowball_Broker_Specs.csv',sep=';').set_index('symbol').loc['GOLD.pro']
    if spec.account_currency!='EUR' or spec.currency_profit!='USD' or spec.tick_size!=.01:
        raise ValueError('Unexpected contract')
    b['spr']=np.maximum(.20,b.spread*spec.point)
    cols='o h l c spr fx atr basic filtered news day ts'.split()
    return b, np.ascontiguousarray(b[cols].to_numpy(float).T), np.array([spec.contract_size,spec.min_lot,spec.lot_step,spec.max_lot])

@njit(cache=True)
def simulate(a, spec, lo, hi, capital, config, stress, record):
    hold,dyn,add,reg,exclude=config
    contract,minlot,step,maxlot=spec
    cash=peak=day0=capital
    dd=0.
    lock=False
    n=0
    # at most two same-direction legs sharing a deadline
    entry=np.zeros(2); qty=np.zeros(2); sl=np.zeros(2); tp=np.zeros(2)
    opened=np.zeros(2,np.int64)
    log=np.empty((2*(hi-lo) if record else 0,10))
    wins=loss=costs=0.
    fx_exits=wide=count=good=reject=margin=adds=locked=gaps=0
    direction=start=0
    added=False
    scale=1.5 if stress else 1.
    slip=.10*scale
    fee=8.*scale/contract
    for i in range(lo,hi):
        if i==lo or a[10,i]!=a[10,i-1]:
            day0=cash
            lock=False
        op,h,l,c,spread,fx,atr,base,filt,event,day,t=a[:,i]
        spread*=scale
        # A stale rate cannot fund a new trade. Liquidate existing legs at
        # the first affected gold open, using the last known conversion only.
        stale=not np.isfinite(fx) or fx<=0
        if stale:
            if not n: continue
            fx=a[5,i-1]
            if not np.isfinite(fx) or fx<=0:
                raise ValueError('No valid prior conversion for open position')
            fx_exits+=n
        signal=int(filt if reg else base)
        if exclude and event: signal=0
        # Flat at first open at or beyond deadline. Gaps get the available open.
        expired=n>0 and (stale or t-a[11,start]>=hold or t-a[11,i-1]>1 or i==hi-1)
        if n and t-a[11,i-1]>1: gaps+=1
        mark=cash
        risk=used=0.
        for j in range(n):
            mark+=qty[j]*(direction*(op-(spread if direction<0 else 0)-entry[j])/fx-fee)
            risk+=qty[j]*((direction*(entry[j]-sl[j])+slip)/fx+fee)
            used+=qty[j]*op*.05/fx
        if mark<=.99*day0: lock=True
        if signal and not expired and i<hi-1 and (not n or
            (add and not added and n==1 and signal==direction and opened[0]==start and t-a[11,start]>=2 and
             direction*(a[3,i-2]-entry[0])>=.5*atr)):
            if lock: locked+=1
            else:
                dist=max(.01,np.ceil(1.25*atr*100)/100) if dyn else 2.
                reward=np.ceil(dist*1.6*100)/100 if dyn else 3.
                price=op+(spread if signal>0 else 0)+signal*slip
                unit=(dist+slip)/fx+fee
                budget=min(.0025*mark,.005*mark-risk)
                size=np.floor((min(budget/unit/contract,maxlot)+1e-12)/step)*step
                if size<minlot: reject+=1
                elif dist<=spread+slip: wide+=1
                elif used+size*contract*price*.05/fx>.5*mark: margin+=1
                else:
                    if not n:
                        start=i
                        direction=signal
                        added=False
                    else:
                        adds+=1
                        added=True
                    opened[n]=i
                    entry[n]=price
                    qty[n]=size*contract
                    sl[n]=price-signal*dist
                    tp[n]=price+signal*reward
                    n+=1
        for j in range(n-1,-1,-1):
            d=direction
            offset=spread if d<0 else 0.
            x=op+offset
            reason=0
            if expired: reason=4 if stale else 3
            elif d*((l if d>0 else h)+offset-sl[j])<=0:
                x=min(x,sl[j]) if d>0 else max(x,sl[j])
                reason=1
            elif d*((h if d>0 else l)+offset-tp[j])>=0:
                x=tp[j]
                reason=2
            if reason:
                x-=d*slip
                pnl=qty[j]*(d*(x-entry[j])/fx-fee)
                cost=qty[j]*(((a[4,opened[j]]*scale+spread)/2+2*slip)/fx+fee)
                cash+=pnl
                costs+=cost
                wins+=max(pnl,0.)
                loss+=max(-pnl,0.)
                good+=int(pnl>0)
                if record:
                    log[count,:]=np.array([float(opened[j]),float(i),float(d),qty[j]/contract,entry[j],x,pnl,cost,cash,float(reason)])
                count+=1
                n-=1
                if j<n:
                    for arr in (entry,qty,sl,tp): arr[j]=arr[n]
                    opened[j]=opened[n]
        equity=cash
        for j in range(n):
            equity+=qty[j]*(direction*(c-(spread if direction<0 else 0)-entry[j])/fx-fee)
        peak=max(peak,equity)
        dd=max(dd,100*(1-equity/peak))
        if equity<=day0*.99: lock=True
    if n: raise ValueError('Open position at boundary')
    return np.array([cash,dd,count,good,wins,loss,costs,reject,margin,adds,locked,gaps,wide,fx_exits]),log[:count]


METRICS='end dd_pct trades wins gains losses costs_est below_minlot rejected_margin adds blocked_daily gaps wide fx_exits'.split()

def main(capital,out):
    if not np.isfinite(capital) or capital<=0: raise ValueError('Invalid capital')
    b,a,spec=prepare()
    out.mkdir(exist_ok=True,parents=True)
    bounds=b.index.searchsorted([m.start_time for m in MONTHS]+[(MONTHS[-1]+1).start_time])
    if np.any(np.diff(bounds)<10000): raise ValueError('Insufficient monthly data')
    results=[]; folds=[]; logs=[]; choices=[]; monthly=[]; training=[]; reset=[]
    def run(i,j,cap,k,stress,record=False):
        return simulate(a,spec,bounds[i],bounds[j],float(cap),CONFIGS[k],stress,record)
    # Fixed variants are separate accounts, never pooled.
    for stress in [False,True]:
        for k,conf in enumerate(CONFIGS):
            values,_=run(4,len(MONTHS),capital,k,stress)
            cap=capital
            for m in range(4,len(MONTHS)):
                v,_=run(m,m+1,cap,k,stress)
                monthly.append(dict(id=k,month=str(MONTHS[m]),stress=stress,start=cap,**dict(zip(METRICS,v))))
                cap=v[0]
                fresh,_=run(m,m+1,capital,k,stress)
                reset.append(dict(id=k,month=str(MONTHS[m]),stress=stress,**dict(zip(METRICS,fresh))))
            if not np.isclose(cap,values[0]): raise ValueError('Month boundary mismatch')
            results.append(dict(id=k,stress=stress,**dict(zip(KEYS,conf)),**dict(zip(METRICS,values))))
    for m in range(4,len(MONTHS)):
        ranked=[]
        for k in range(len(CONFIGS)):
            train,_=run(m-4,m,capital,k,False)
            training.append(dict(id=k,month=str(MONTHS[m]),**dict(zip(METRICS,train))))
            if train[2]>=30:
                score=(train[0]/capital-1)*100-.5*train[1]
                ranked.append((score,-k))
        score,neg=max(ranked,default=(-np.inf,0))
        choices.append((-neg,score))
    for stress in [False,True]:
        for policy in ['best','guarded']:
            cap=capital
            for m,(k,score) in enumerate(choices,4):
                flat=not np.isfinite(score) or (policy=='guarded' and score<=0)
                v=np.zeros(len(METRICS)); v[0]=cap
                if not flat:
                    v,z=run(m,m+1,cap,k,stress,True)
                    assert np.isclose(cap+z[:,6].sum(),v[0])
                    if len(z):
                        frame=pd.DataFrame(z,columns='entry exit side lots price_in price_out net_eur cost_est balance reason'.split())
                        for col in ['entry','exit']: frame[col]=b.index.take(frame[col].astype(int))
                        logs.append(frame.assign(policy=policy,stress=stress,id=k))
                folds.append(dict(month=str(MONTHS[m]),train_from=str(MONTHS[m-4]),train_to=str(MONTHS[m-1]),policy=policy,stress=stress,id=-1 if flat else k,train_score=score,start=cap,**dict(zip(METRICS,v))))
                cap=v[0]
    for name,rows in [('variants',results),('folds',folds),('monthly',monthly),('training',training),('reset',reset)]:
        pd.DataFrame(rows).to_csv(out/(name+'.csv'),index=False,float_format='%.8f')
    (pd.concat(logs) if logs else pd.DataFrame(columns=['net_eur'])).to_csv(out/'trades.csv',index=False)
    table=pd.DataFrame(results)
    base=table.query('stress==False').set_index('id')
    stress_table=table.query('stress==True').set_index('id')
    report=base[KEYS+['end','dd_pct','trades','adds','below_minlot','rejected_margin']].copy()
    report['stress_end']=stress_table.end
    report['delta_vs_30']=report.end-base.loc[0,'end']
    report.to_csv(out/'comparison.csv',float_format='%.6f')
    summary=[]
    for (policy,stress),g in pd.DataFrame(folds).groupby(['policy','stress']):
        summary.append(dict(policy=policy,stress=stress,start=capital,end=g.end.iloc[-1],
            trades=g.trades.sum(),active_months=int((g.trades>0).sum()),below_minlot=g.below_minlot.sum(),
            costs_est=g.costs_est.sum(),same_trades_extra_50pct=g.end.iloc[-1]-.5*g.costs_est.sum()))
    pd.DataFrame(summary).to_csv(out/'summary.csv',index=False,float_format='%.8f')
    print(report.loc[[0,1,2,4,8,16,32,48,64,80,95]].to_string())
    print(pd.DataFrame(folds).groupby(['policy','stress']).agg(end=('end','last'),trades=('trades','sum'),costs=('costs_est','sum')))
    print(pd.DataFrame(results).groupby('stress').end.describe())

if __name__=='__main__':
    p=argparse.ArgumentParser()
    p.add_argument('--capital',type=float,default=100.)
    p.add_argument('--out',type=Path,default=HERE/'local')
    args=p.parse_args()
    main(args.capital,args.out)
