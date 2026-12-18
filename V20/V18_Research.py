"""Offline research; no orders. V17 plus configurable exits and additional M15 setups."""
from pathlib import Path
import argparse,json
import numpy as np
import pandas as pd
import Monster_V17 as v17
import Monster_V16 as v16
import Monster_V15 as v15
import Monster_V13_Broker as v13
from V18_Engine import run18
PERIODS={'dev':('2025-09-01','2026-01-01'),'validation':('2026-01-01','2026-07-01'),'check':('2026-07-01','2026-11-21'),'full':('2025-09-01','2026-11-21')}
SYMS=v17.SYMS+['EURUSD','GBPUSD']; FLOOR=np.r_[v17.FLOOR,.00003,.00006]; SLIP=np.r_[v17.SLIP,.00001,.00002]; MARGIN=np.r_[v17.MARGIN,1/30,1/30]; SWAP=np.r_[v17.SWAP,.00025,.00025]; GROUP=[0,1,2,1,2,2]
BASE=dict(enabled=[1,1,1,1,0,1,1],risks=[.01,.01,.005,.005,.005,.005,.005],rrs=v17.RR.tolist(),widths=v17.WIDTH.tolist(),holds=v17.HOLD.tolist(),maps=v17.MK.tolist(),groups=v17.GP.tolist(),absolute=[1,0,0,0,0,1,1],trail_at=[0.]*7,trail_gap=[0.]*7,names=v17.NAMES[:],extra=[])
def clone(c):return json.loads(json.dumps(c))
def prepare(path):
 grid,t,arr,sig,atr,qual,spec=v17.add_v9(v16.prepare(path),path,trend=1)
 b=pd.read_csv(path/'Snowball_Broker_Specs.csv',sep=';').set_index('symbol');eur,_=v15.load(path/'EURUSD.pro_M1_20250.csv');efx=eur.c.copy();efx.index+=pd.Timedelta(minutes=1)
 extra=[];data={}
 for s in SYMS:
  d,_=v15.load(path/f'{s}.pro_M1_20250.csv');d['fx']=efx.reindex(d.index,method='ffill');
  if s=='USDJPY':d['fx']*=d.c.shift(1)
  d.dropna(inplace=True);d['prevsp']=d.sp.shift(1)+v13.MARKUP[s]/b.loc[s+'.pro','point'];d.dropna(inplace=True);data[s]=d
  if s not in v17.SYMS:extra.append(d[['o','h','l','c','prevsp','fx']].reindex(grid).to_numpy().T)
 return grid,t,np.concatenate([arr,np.stack(extra)]),sig,atr,qual,b.loc[[s+'.pro' for s in SYMS]],data

def candidates(d):
 x=v15.bars(d,15); h1=v15.bars(d,60).reindex(x.index,method='ffill'); h4=v15.bars(d,240).reindex(x.index,method='ffill'); m5=v15.bars(d,5).reindex(x.index,method='ffill')
 up=(h1.e20>h1.e50)&(h4.e50>h4.e200);dn=(h1.e20<h1.e50)&(h4.e50<h4.e200);strength=(h1.e20-h1.e50).abs()/h1.atr
 hh=x.h.shift().rolling(12).max();ll=x.l.shift().rolling(12).min();delta=x.c.diff();gain=delta.clip(lower=0).ewm(alpha=1/7,adjust=False).mean();loss=(-delta.clip(upper=0)).ewm(alpha=1/7,adjust=False).mean();rsi=100*gain/(gain+loss);z=(x.c-x.c.rolling(20).mean())/x.c.rolling(20).std();eff=(x.c-x.c.shift(12)).abs()/delta.abs().rolling(12).sum();vol=x.atr/x.atr.rolling(50).median()
 fam={'pullback_rsi':(up&(rsi.shift()<40)&(rsi>=40)&(m5.c>m5.e20),dn&(rsi.shift()>60)&(rsi<=60)&(m5.c<m5.e20)), 'compression_break':(up&(x.c>hh)&(vol.shift()<.85)&(x.c>x.o),dn&(x.c<ll)&(vol.shift()<.85)&(x.c<x.o)), 'trend_sweep':(up&(x.l<ll)&(x.c>ll)&(x.c>x.o),dn&(x.h>hh)&(x.c<hh)&(x.c<x.o)), 'range_reentry':((strength<.7)&(eff<.35)&(z.shift()<-1.5)&(z>=-1.5),(strength<.7)&(eff<.35)&(z.shift()>1.5)&(z<=1.5)), 'momentum_pullback':(up&(x.l<x.e20)&(x.c>x.e20)&(x.c>x.h.shift())&(eff>.25),dn&(x.h>x.e20)&(x.c<x.e20)&(x.c<x.l.shift())&(eff>.25))}
 pos=d.index.get_indexer(x.index);a=x.atr.to_numpy(); ts=x.index; minute=d.index.as_unit('ns').asi8//60_000_000_000
 for name,(u,v) in fam.items():
  for mode in ('both','long','short'):
   side=np.where(u&(mode!='short'),1,np.where(v&(mode!='long'),-1,0));mask=(pos>=4)&(side!=0)&np.isfinite(a)&(a>0)&(ts.hour>=7)&(ts.hour<19);ii=pos[mask];ss=side[mask].astype(np.int8);aa=a[mask];ok=minute[ii]-minute[ii-1]==1;yield name+'_'+mode,ii[ok],ss[ok],aa[ok]

def screen(z):
 grid,t,arr,sig,atr,qual,spec,data=z;rows=[];passing=[]
 for m,s in enumerate(SYMS):
  d=data[s];p=spec.iloc[m];a=[d[k].to_numpy(float) for k in ('o','h','l','c','prevsp','fx')]+[d.index.as_unit('ns').asi8//60_000_000_000];bounds={k:tuple(d.index.searchsorted(v) for v in dates) for k,dates in PERIODS.items()};step,minq,maxq=[p.contract_size*p[k] for k in ('lot_step','min_lot','max_lot')]
  # v15.sim expects raw spread, and accesses i-1. prevsp already shifted: reverse shift for correct alignment.
  a[4]=d.prevsp.shift(-1).fillna(d.prevsp).to_numpy(float)
  for name,ii,ss,aa in candidates(d):
   for width,rr,hold in [(1.5,.75,120),(1.5,1.5,240),(2.,2.,360),(2.,3.,720)]:
    cfg=dict(symbol=s,signal=name,width=width,rr=rr,hold=hold);ms=[]
    for period in ('dev','validation'):
     end,dd,n,pf,wr,skips=v15.sim(*a,ii,ss,aa,width,rr,hold,FLOOR[m],SLIP[m],p.point,1.5,False,*bounds[period],step,minq,maxq);r=dict(end=end,ret=100*(end/1500-1),dd_closed=dd,n=n,pf=pf,wr=wr);ms.append(r);rows.append(dict(**cfg,period=period,**r))
    if all(r['n']>=15 and r['ret']>0 and r['pf']>=1.15 for r in ms):passing.append((min(r['ret']/max(1,r['dd_closed']) for r in ms),cfg))
  print('screen',s,flush=True)
 passing.sort(key=lambda x:x[0],reverse=True);return rows,passing

def add(c,extra):
 c=clone(c)
 for e in extra:
  m=SYMS.index(e['symbol']);c['enabled'].append(1);c['risks'].append(.005);c['rrs'].append(e['rr']);c['widths'].append(e['width']);c['holds'].append(e['hold']);c['maps'].append(m);c['groups'].append(GROUP[m]);c['absolute'].append(0);c['trail_at'].append(0.);c['trail_gap'].append(0.);c['names'].append(e['symbol']+' '+e['signal']);c['extra'].append(e)
 return c

def evaluate(z,c,period,cost=1.5,capital=1500):
 grid,t,arr,sig,atr,qual,spec,data=z;lo,hi=map(grid.searchsorted,PERIODS[period]);last=np.array([np.flatnonzero(np.isfinite(arr[k,0,lo:hi]))[-1]+lo for k in range(len(SYMS))]);sg=sig;at=atr;qu=qual
 if c['extra']:
  extra_s=np.zeros((len(c['extra']),len(grid)),np.int8);extra_a=np.zeros((len(c['extra']),len(grid)))
  for k,e in enumerate(c['extra']):
   d=data[e['symbol']];name,ii,ss,aa=next(y for y in candidates(d) if y[0]==e['signal']);ix=grid.get_indexer(d.index[ii]);ok=ix>=0;extra_s[k,ix[ok]]=ss[ok];extra_a[k,ix[ok]]=aa[ok]
  sg=np.vstack([sg,extra_s]);at=np.vstack([at,extra_a]);qu=np.vstack([qu,np.zeros_like(extra_s)])
 args=tuple(np.ascontiguousarray(arr[:,k,:]) for k in range(6))+(t,sg,at,qu,spec.point.to_numpy(),(spec.contract_size*spec.lot_step).to_numpy(),(spec.contract_size*spec.min_lot).to_numpy(),(spec.contract_size*spec.max_lot).to_numpy())
 cash,v,dd,bdd,skips,halt,logs,daily,pos,eq=run18(*args,lo,hi,last,np.array(c['enabled'],np.int8),.01,.005,cost,1.,1.,0,capital,1.25,*[np.array(c[k]) for k in ('risks','rrs','widths','holds','maps','groups')],FLOOR,SLIP,MARGIN,SWAP,np.array(c['absolute']),np.array(c['trail_at']),np.array(c['trail_gap']),True)
 p=logs[:,8];r=dict(end=eq+v,balance=cash,reserve=v,ret=100*((eq+v)/capital-1),dd=dd,broker_dd=bdd,n=len(p),pf=p[p>0].sum()/max(1e-12,-p[p<0].sum()),overruns=int((p< -logs[:,7]).sum()),halt=bool(halt));return r,logs,daily

def main():
 ap=argparse.ArgumentParser();ap.add_argument('--data',type=Path,required=True);ap.add_argument('--out',type=Path,required=True);ap.add_argument('--replay',type=Path);a=ap.parse_args();a.out.mkdir(exist_ok=True,parents=True);z=prepare(a.data)
 def save(c,name,period='full',cost=1.5):
  r,l,d=evaluate(z,c,period,cost);tr=pd.DataFrame(l,columns=['module','entry_i','exit_i','side','qty','entry_price','exit_price','risk_eur_buffered','pnl','balance','reserve','reason']);tr['module']=tr.module.map(dict(enumerate(c['names'])));tr['entry']=z[0][tr.entry_i.astype(int)];tr['exit']=z[0][tr.exit_i.astype(int)];tr.drop(columns=['entry_i','exit_i']).to_csv(a.out/f'{name}_Trades.csv',index=False);pd.DataFrame({'date':pd.to_datetime(d[:,0],unit='D'),'equity':d[:,1]}).to_csv(a.out/f'{name}_Equity.csv',index=False);print(name,r,flush=True);return r
 if a.replay:save(json.loads(a.replay.read_text()),'Replay');return
 r=save(BASE,'V17_Reference');assert abs(r['end']-3054.2875782355645)<.01, 'baseline mismatch';rows,passing=screen(z);pd.DataFrame(rows).to_csv(a.out/'V18_NewSignals_Screen.csv',index=False);print('passing',passing[:10],flush=True)
 configs={'V17':BASE}
 for label,ks in [('sniper',[0,1]),('predator',[2,3]),('legacy',[5,6])]:
  for mult in (.75,1.25,1.5):
   c=clone(BASE)
   for k in ks:c['rrs'][k]*=mult
   configs[f'{label}_rr_{mult}']=c
  for mult in (.5,1.5):
   c=clone(BASE)
   for k in ks:c['holds'][k]=int(c['holds'][k]*mult)
   configs[f'{label}_hold_{mult}']=c
  for trigger,gap in [(1.,1.),(1.5,1.),(2.,1.5)]:
   c=clone(BASE)
   for k in ks:c['trail_at'][k]=trigger;c['trail_gap'][k]=gap
   configs[f'{label}_trail_{trigger}_{gap}']=c
 seen=set();picks=[]
 for score,e in passing:
  if e['symbol'] in seen:continue
  seen.add(e['symbol']);picks.append(e);configs['extra_'+e['symbol']]=add(BASE,[e])
 if len(picks)>1:configs['extra_all']=add(BASE,picks)
 results=[];rank=[]
 for name,c in configs.items():
  rr=[]
  for period in ('dev','validation'):
   r,*_=evaluate(z,c,period);results.append(dict(model=name,period=period,cost=1.5,capital=1500,**r));rr.append(r)
  if all(r['ret']>0 and r['dd']<10 and not r['halt'] for r in rr):rank.append((min(r['ret']/max(1,r['dd']) for r in rr),name))
  print('portfolio',name,[round(r['ret'],2) for r in rr],flush=True)
 rank.sort(reverse=True);top=list(dict.fromkeys(['V17']+[n for _,n in rank[:5]]));print('selected',top,flush=True)
 for name in top:
  c=configs[name]
  for p in ('dev','validation','check','full'):
   for cost in (1.5,2.5):
    r,*_=evaluate(z,c,p,cost);results.append(dict(model=name,period=p,cost=cost,capital=1500,**r))
  r,*_=evaluate(z,c,'full',1.5,10000);results.append(dict(model=name,period='full',cost=1.5,capital=10000,**r));save(c,name)
  (a.out/f'{name}_Config.json').write_text(json.dumps(c,indent=2))
 pd.DataFrame(results).drop_duplicates(['model','period','cost','capital']).to_csv(a.out/'V18_Portfolios.csv',index=False)
 print(pd.DataFrame(results).query('period=="full" and capital==1500').to_string(index=False),flush=True)
if __name__=='__main__':main()
