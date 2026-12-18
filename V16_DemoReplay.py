"""Frozen paper-replay candidate. Reads CSV only, never submits orders.
For new data, preserve full history and extend existing CSVs. End exclusive.
Each run replays from chosen start with fresh initial balance, not a live state store.
"""
from pathlib import Path
import argparse
import numpy as np
import pandas as pd
from Monster_V16 import prepare,run,NAMES

def main():
 p=argparse.ArgumentParser();p.add_argument('--data',type=Path,required=True);p.add_argument('--out',type=Path,required=True);p.add_argument('--start',default='2025-09-01');p.add_argument('--end',default='2026-11-21');p.add_argument('--capital',type=float,default=1500.);p.add_argument('--cost',type=float,default=1.5,choices=[1.,1.5,2.5]);a=p.parse_args();a.out.mkdir(parents=True,exist_ok=True)
 if not np.isfinite(a.capital) or a.capital<=0 or pd.Timestamp(a.start)>=pd.Timestamp(a.end):raise ValueError('Positive capital and end > start required')
 grid,t,arr,sig,atr,qual,spec=prepare(a.data,a.start,a.end)
 if len(grid)==0 or not np.isfinite(arr[:,0,:]).any(axis=1).all():raise ValueError('No bars for one or more markets in requested interval')
 lastbar=np.array([np.flatnonzero(np.isfinite(arr[k,0]))[-1] for k in range(4)]);args=tuple(np.ascontiguousarray(arr[:,k,:]) for k in range(6))+(t,sig,atr,qual,spec.point.to_numpy(),(spec.contract_size*spec.lot_step).to_numpy(),(spec.contract_size*spec.min_lot).to_numpy(),(spec.contract_size*spec.max_lot).to_numpy());cash,v,dd,bdd,skips,halt,z,daily=run(*args,0,len(grid),lastbar,np.array([1,1,1,1,0],np.int8),.01,.005,a.cost,1.,1.,0,a.capital,1.25)
 trades=pd.DataFrame(z,columns=['module','entry_i','exit_i','side','qty','entry_price','exit_price','risk_eur_buffered','pnl','balance','reserve','reason']);trades['module']=trades.module.map(dict(enumerate(NAMES)));trades['entry']=grid[trades.entry_i.astype(int)];trades['exit']=grid[trades.exit_i.astype(int)];trades.drop(columns=['entry_i','exit_i']).to_csv(a.out/'Demo_Trades.csv',index=False);equity=pd.DataFrame({'date':pd.to_datetime(daily[:,0],unit='D'),'equity':daily[:,1]});equity.to_csv(a.out/'Demo_Equity.csv',index=False);pnl=z[:,8];r=dict(start=a.start,end_exclusive=a.end,capital=a.capital,cost=a.cost,wealth=cash+v,balance=cash,reserve=v,ret=100*((cash+v)/a.capital-1),dd=dd,broker_dd=bdd,n=len(z),pf=pnl[pnl>0].sum()/max(1e-12,-pnl[pnl<0].sum()),risk_overruns=int((pnl< -z[:,7]).sum()),halt=halt);pd.DataFrame([r]).to_csv(a.out/'Demo_Summary.csv',index=False);print(r,flush=True)
if __name__=='__main__':main()
