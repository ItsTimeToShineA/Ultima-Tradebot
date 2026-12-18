"""Offline research only. No broker connection. V18 + original H1/H4 3R signals. Known historical data."""
from pathlib import Path
import argparse,json
import numpy as np
import pandas as pd
import Monster_Gold_FINAL as old
from V18_Research import prepare, PERIODS, FLOOR,SLIP,MARGIN,SWAP,SYMS
from V20_Engine import run20

def inputs(data):
 c=json.loads(Path(__file__).with_name('V18_Boost_Test.json').read_text());grid,t,arr,sg,at,qu,spec,_=prepare(data)
 old.ROOT=data;g,sig0,stops,atr=old.prepare();h1=old.higher_tf(g,'1h',12);h4=old.higher_tf(g,'4h',48)
 gap=((h4.ema50-h4.ema200).abs()/h4.atr).shift(1).reindex(h1.index.floor('4h')).to_numpy(float)
 pos=g.index.get_indexer(h1.index+pd.Timedelta(minutes=55));valid=(pos>=0)&(gap>=.5);pos=pos[valid];pos=pos[pos+1<len(g)];entry=g.index[pos+1];mask=(sig0[pos]!=0)&((entry-g.index[pos])==pd.Timedelta(minutes=5))&(entry.hour>=7)&(entry.hour<19);pos=pos[mask];entry=g.index[pos+1];ix=grid.get_indexer(entry);ok=ix>=0
 s=np.zeros(len(grid),np.int8);aa=np.zeros(len(grid));s[ix[ok]]=sig0[pos[ok]];aa[ix[ok]]=-stops[pos[ok]]
 sg=np.vstack([sg,s]);at=np.vstack([at,aa]);qu=np.vstack([qu,np.zeros_like(s)])
 for key,v in {'enabled':0,'risks':.01,'rrs':3.,'widths':1.,'holds':10080,'maps':0,'groups':0,'absolute':1,'trail_at':0.,'trail_gap':0.}.items():c[key].append(v)
 args=tuple(np.ascontiguousarray(arr[:,k,:]) for k in range(6))+(t,sg,at,qu,spec.point.to_numpy(),(spec.contract_size*spec.lot_step).to_numpy(),(spec.contract_size*spec.min_lot).to_numpy(),(spec.contract_size*spec.max_lot).to_numpy());params=[np.array(c[k]) for k in ('risks','rrs','widths','holds','maps','groups')]
 return c,grid,arr,args,params

def main():
 p=argparse.ArgumentParser();p.add_argument('--data',type=Path,required=True);p.add_argument('--out',type=Path,default=Path('.'));a=p.parse_args();a.out.mkdir(parents=True,exist_ok=True)
 c,grid,arr,args,params=inputs(a.data)
 rows=[];names=c['names']+['Legacy H1/H4 3R']
 def evaluate(name,period,cost,capital,enabled,boost=1.,threshold=10000.,cap=5.):
  lo,hi=map(grid.searchsorted,PERIODS[period]);last=np.array([np.flatnonzero(np.isfinite(arr[k,0,lo:hi]))[-1]+lo for k in range(len(SYMS))]);days=(grid[hi-1]-grid[lo]).total_seconds()/86400+1/1440
  cash,v,dd,bdd,skips,halt,logs,daily,pos,eq,ml,mm,cb,mb=run20(*args,lo,hi,last,np.array(enabled,np.int8),.01,.005,cost,1.,1.,0,capital,1.25,*params,FLOOR,SLIP,MARGIN,SWAP,np.array(c['absolute']),np.array(c['trail_at']),np.array(c['trail_gap']),True,cap,.5,threshold,boost)
  pnl=logs[:,8];r=dict(model=name,period=period,cost=cost,start=capital,end=eq+v,reserve=v,ret=100*((eq+v)/capital-1),monthly=100*(((eq+v)/capital)**(30.4375/days)-1),dd=dd,trades=len(pnl),legacy_trades=int((logs[:,0]==7).sum()),legacy_pnl=float(pnl[logs[:,0]==7].sum()),pf=pnl[pnl>0].sum()/max(1e-12,-pnl[pnl<0].sum()),halt=bool(halt),overruns=int((pnl< -logs[:,7]).sum()),max_lev=ml,peak_daily=float(daily[:,1].max()))
  rows.append(r);print(name,period,cost,capital,round(r['end'],2),round(dd,2),r['legacy_trades'],flush=True)
  if period=='full' and cost==1.5:
   tr=pd.DataFrame(logs,columns=['module','entry_i','exit_i','side','qty','entry_price','exit_price','risk_eur_buffered','pnl','balance','reserve','reason']);tr['module']=tr.module.map(dict(enumerate(names)));tr['entry']=grid[tr.entry_i.astype(int)];tr['exit']=grid[tr.exit_i.astype(int)];tr.drop(columns=['entry_i','exit_i']).to_csv(a.out/f'{name}_Trades.csv',index=False)
  return r,pd.Series(daily[:,1],index=pd.to_datetime(daily[:,0],unit='D'))
 base=c['enabled'];added=base.copy();added[7]=1;replace=added.copy();replace[0]=0;oldonly=[0]*7+[1]
 for period in ('full','dev','validation','check'):
  for cost in ((1.5,2.5) if period=='full' else (1.5,)):
   ref,_=evaluate('V18',period,cost,1500,base)
   if period=='full' and cost==1.5 and not abs(ref['end']-3598.07)<.02:
    raise ValueError(f'V18 regression failed: {ref}')
   evaluate('Hybrid_1pct',period,cost,1500,added)
   evaluate('Hybrid_2pct_bis_3k',period,cost,1500,added,2.,3000.,5.)
   evaluate('Legacy_statt_Sniper',period,cost,1500,replace)
   for fraction in (.1,.2):
    n=str(int(fraction*100));r1,d1=evaluate('Kern_'+n,period,cost,1500*(1-fraction),base);r2,d2=evaluate('Isoliert_'+n,period,cost,1500*fraction,oldonly,2.,3000.,5.)
    d1,d2=d1.align(d2,join='outer');d=d1.ffill().fillna(r1['start'])+d2.ffill().fillna(r2['start']);end=r1['end']+r2['end'];days=(grid[grid.searchsorted(PERIODS[period][1])-1]-grid[grid.searchsorted(PERIODS[period][0])]).total_seconds()/86400+1/1440
    rows.append(dict(model='Getrennt_'+n,period=period,cost=cost,start=1500,end=end,reserve=r1['reserve']+r2['reserve'],ret=100*(end/1500-1),monthly=100*((end/1500)**(30.4375/days)-1),dd_daily=100*(1-d/np.maximum(d.cummax(),1500)).max(),trades=r1['trades']+r2['trades'],legacy_trades=r2['trades'],legacy_pnl=r2['legacy_pnl'],halt=r1['halt'] or r2['halt'],overruns=r1['overruns']+r2['overruns'],peak_daily=d.max()))
 if len(rows)!=50:raise ValueError('Incomplete scenario set')
 pd.DataFrame(rows).to_csv(a.out/'V20_Vergleich.csv',index=False)
 print('FERTIG',len(rows))
if __name__=='__main__':main()
