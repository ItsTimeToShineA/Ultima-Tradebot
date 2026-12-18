"""Exploratory fit on closed development trades only; no broker orders.
Model learns observed net R (not theoretical win rates); later data already used in earlier research.
"""
from pathlib import Path
import argparse
import numpy as np
import pandas as pd
from sklearn.preprocessing import StandardScaler
from sklearn.linear_model import Ridge
from sklearn.pipeline import make_pipeline
from Monster_V16 import prepare,run,MK,NAMES,WIDTH,FLOOR,SLIP

def main():
 p=argparse.ArgumentParser();p.add_argument('--data',type=Path,required=True);p.add_argument('--out',type=Path,required=True);a=p.parse_args();a.out.mkdir(parents=True,exist_ok=True)
 grid,t,arr,sig,atr,qual,spec=prepare(a.data);base_args=tuple(np.ascontiguousarray(arr[:,k,:]) for k in range(6))+(t,sig,atr);specargs=(spec.point.to_numpy(),(spec.contract_size*spec.lot_step).to_numpy(),(spec.contract_size*spec.min_lot).to_numpy(),(spec.contract_size*spec.max_lot).to_numpy())
 periods={'dev':('2025-09-01','2026-01-01'),'validation':('2026-01-01','2026-07-01'),'check':('2026-07-01','2026-11-21')}
 def sim(period,quality,filt=0,cost=1.5,en=np.ones(5,np.int8),start=1500):
  lo,hi=map(grid.searchsorted,periods[period]);lastbar=np.array([np.flatnonzero(np.isfinite(arr[k,0,lo:hi]))[-1]+lo for k in range(4)]);return run(*base_args,quality,*specargs,lo,hi,lastbar,en,.01,.005,cost,1.,1.,filt,start)
 # features use only preceding closed minute quotes; forward filled only from past.
 feats={};xrows=[];keys=[]
 for k in range(2,5):
  m=MK[k];ix=np.flatnonzero(sig[k]);c=pd.Series(arr[m,3]).ffill().shift(1);prev=c.to_numpy();r5=c.pct_change(5).to_numpy();r30=c.pct_change(30).to_numpy();r60=c.pct_change(60).to_numpy();vol=c.pct_change().rolling(30,min_periods=15).std().to_numpy();side=sig[k,ix];spr=np.maximum(FLOOR[m],arr[m,4,ix]*spec.point.iloc[m])*1.5;di=WIDTH[k]*atr[k,ix];hours=t[ix]%1440/1440*2*np.pi
  x=np.column_stack([np.full(len(ix),k==2),np.full(len(ix),k==3),side,side*r5[ix],side*r30[ix],side*r60[ix],vol[ix],di/prev[ix],(spr+3*SLIP[m])/di,np.sin(hours),np.cos(hours)])
  x=np.nan_to_num(x,nan=0,posinf=0,neginf=0);xrows.append(x);keys.extend((k,int(j)) for j in ix)
 X=np.vstack(xrows);lookup={key:i for i,key in enumerate(keys)};res=sim('dev',qual);logs=res[-2];tr=[r for r in logs if int(r[0])>=2];train=np.array([lookup[(int(r[0]),int(r[1]))] for r in tr]);y=np.array([r[8]/r[7] for r in tr]);model=make_pipeline(StandardScaler(),Ridge(alpha=30));model.fit(X[train],y);pred=model.predict(X);rows=[]
 for threshold in (0.,.10,.20):
  gate=np.zeros_like(qual)
  for (k,j),p in zip(keys,pred):gate[k,j]=p>=threshold
  for period in ('validation','check'):
   for cost in (1.5,2.5):
    cash,v,dd,bdd,skips,halt,z,daily=sim(period,gate,2,cost);pnl=z[:,8];rows.append(dict(model='ridge',threshold=threshold,period=period,cost=cost,train_n=len(y),end=cash+v,ret=100*((cash+v)/1500-1),dd=dd,n=len(z),pf=pnl[pnl>0].sum()/max(1e-12,-pnl[pnl<0].sum()),halt=halt))
 for period in ('validation','check'):
  for cost in (1.5,2.5):
   cash,v,dd,bdd,skips,halt,z,daily=sim(period,qual,0,cost);pnl=z[:,8];rows.append(dict(model='baseline',threshold=np.nan,period=period,cost=cost,train_n=len(y),end=cash+v,ret=100*((cash+v)/1500-1),dd=dd,n=len(z),pf=pnl[pnl>0].sum()/max(1e-12,-pnl[pnl<0].sum()),halt=halt))
 z=pd.DataFrame(rows);z.to_csv(a.out/'V16_Intelligence.csv',index=False);print(z.to_string(index=False),flush=True)
if __name__=='__main__':main()
