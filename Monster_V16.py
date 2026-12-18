"""Offline research, no orders. Common minute-level equity; known historical data, not independent OOS."""
from pathlib import Path
import argparse, math
import numpy as np
import pandas as pd
from numba import njit
import Monster_V15 as v15
import Monster_V13_Broker as v13
SYMS=['GOLD','US500','USDJPY','US100']; NAMES=['Gold Sniper','SP500 Sniper','Gold Predator','USDJPY Predator','Nasdaq Predator']
MK=np.array([0,1,0,2,3]); GP=np.array([0,1,0,2,1]); FLOOR=np.array([.20,.9,.003,1.5]); SLIP=np.array([.04,.1,.001,.3]); MARGIN=np.array([.05,.05,1/30,.05]); SWAP=np.array([.00025,0,.00025,0]); WIDTH=np.array([1.,1.2,2.,2.,1.2]); RR=np.array([4.,3.,1.5,1.5,1.]); HOLD=np.array([7200,7200,180,180,60])
@njit(cache=True)
def run(o,h,l,c,sp,fx,t,sig,atr,qual,point,step,minq,maxq,lo,hi,lastbar,en,rs,rp,cost,rrscale,stopscale,filt,start,buffer=1.):
 cash=start; vault=0.; vp=max(start,10000.); peak=start; bp=start; equity=start; dd=0.; bdd=0.; halt=False; day=-1; dayeq=start; skips=0
 side=np.zeros(5,np.int64); q=np.zeros(5); ep=np.zeros(5); st=np.zeros(5); tp=np.zeros(5); risk=np.zeros(5); lev=np.zeros(5); entry=np.zeros(5,np.int64); ef=np.ones(5); mtm=np.zeros(5); losses=np.zeros(5,np.int64); logs=np.empty((20000,12)); count=0; daily=np.empty((hi-lo,2)); dn=0
 for j in range(lo,hi):
  today=t[j]//1440
  if day!=today:
   if day!=-1:daily[dn,0]=day;daily[dn,1]=equity+vault;dn+=1
   day=today;dayeq=equity
  for k in range(5):
   m=MK[k];s=sig[k,j]
   if en[k]==0 or s==0 or side[k]!=0 or j>=lastbar[m] or not np.isfinite(o[m,j]):continue
   if halt or equity<=0 or equity<.98*dayeq:skips+=1;continue
   conflict=False
   for a in range(5):
    if side[a]!=0 and GP[a]==GP[k]:conflict=True
   if conflict:skips+=1;continue
   spr=max(FLOOR[m],sp[m,j]*point[m])*cost;sl=SLIP[m]*cost;f=fx[m,j];price=o[m,j]+(spr if s==1 else 0)+s*sl
   di=s*(price+atr[k,j]-(spr if s==-1 else 0)) if k==0 else WIDTH[k]*atr[k,j]*(stopscale if k>=2 else 1.)
   if not np.isfinite(f) or f<=0 or not np.isfinite(di) or di<2*(spr+2*sl):continue
   if filt==1 and k>=2 and di<4*(spr+2*sl):continue
   if filt==2 and k>=2 and qual[k,j]==0:continue
   frac=(rs if k<2 else rp)*(.25 if equity<.90*bp else .5 if equity<.95*bp else 1.)
   if filt==3 and losses[k]>=2:frac*=.5
   ur=buffer*(di+sl)/f;un=price/f;openrisk=0.;openlev=0.;openmargin=0.
   for a in range(5):openrisk+=risk[a];openlev+=lev[a];openmargin+=lev[a]*MARGIN[MK[a]]
   qty=math.floor(max(0.,min(min(equity*frac,.02*equity-openrisk)/ur,(5*equity-openlev)/un,(.5*equity-openmargin)/(un*MARGIN[m]),maxq[m]))/step[m]+1e-9)*step[m]
   if qty+1e-9<minq[m]:skips+=1;continue
   side[k]=s;q[k]=qty;ep[k]=price;st[k]=price-s*di;tp[k]=price+s*di*RR[k]*(rrscale if k>=2 else 1.);risk[k]=qty*ur;lev[k]=qty*un;entry[k]=j;ef[k]=f
  for k in range(5):
   s=side[k];m=MK[k]
   if s==0 or not np.isfinite(o[m,j]):continue
   spr=max(FLOOR[m],sp[m,j]*point[m])*cost;sl=SLIP[m]*cost;ask=spr if s==-1 else 0.;op=o[m,j]+ask;low=l[m,j]+ask;high=h[m,j]+ask;xp=c[m,j]+ask-s*sl;reason=0
   if (low<=st[k] if s==1 else high>=st[k]):xp=(min(op,st[k]) if s==1 else max(op,st[k]))-s*sl;reason=1
   elif (high>=tp[k] if s==1 else low<=tp[k]):xp=tp[k]-s*sl;reason=2
   elif t[j]-t[entry[k]]>=HOLD[k] or (k>=2 and t[j]%1440>=1260) or j==lastbar[m]:reason=3
   net=q[k]*(s*(xp-ep[k])/fx[m,j]-(t[j]//1440-t[entry[k]]//1440)*SWAP[m]*cost*ep[k]/ef[k]);mtm[k]=net
   if reason:
    cash+=net;total=cash+vault
    if total>vp:
     cut=.2*(total-vp);cash-=cut;vault+=cut;vp=total;bp=max(cash,bp-cut)
    losses[k]=losses[k]+1 if net<0 else 0
    if count>=len(logs):raise ValueError("Trade log capacity exceeded")
    logs[count,0]=k;logs[count,1]=entry[k];logs[count,2]=j;logs[count,3]=s;logs[count,4]=q[k];logs[count,5]=ep[k];logs[count,6]=xp;logs[count,7]=risk[k];logs[count,8]=net;logs[count,9]=cash;logs[count,10]=vault;logs[count,11]=reason;count+=1
    side[k]=0;q[k]=0.;risk[k]=0.;lev[k]=0.;mtm[k]=0.
  equity=cash+mtm.sum();total=equity+vault;peak=max(peak,total);bp=max(bp,equity);dd=max(dd,100*(1-total/peak));bdd=max(bdd,100*(1-equity/bp));halt|=bdd>=12
 daily[dn,0]=day;daily[dn,1]=equity+vault;dn+=1
 return cash,vault,dd,bdd,skips,halt,logs[:count],daily[:dn]
def prepare(path,start="2025-09-01",end="2026-11-21"):
 b=pd.read_csv(path/'Snowball_Broker_Specs.csv',sep=';').set_index('symbol');eur,_=v15.load(path/'EURUSD.pro_M1_20250.csv');efx=eur.c.copy();efx.index+=pd.Timedelta(minutes=1)
 grid=pd.date_range(start,end,freq='min',inclusive='left');t=grid.as_unit('ns').asi8//60_000_000_000;data={};sig=np.zeros((5,len(grid)),np.int8);atr=np.zeros((5,len(grid)));qual=np.zeros((5,len(grid)),np.int8)
 for s in SYMS:
  d,_=v15.load(path/f'{s}.pro_M1_20250.csv');d['fx']=efx.reindex(d.index,method='ffill');
  if s=='USDJPY':d['fx']*=d.c.shift(1)
  d.dropna(inplace=True);d['prevsp']=d.sp.shift(1)+v13.MARKUP[s]/b.loc[s+'.pro','point'];d.dropna(inplace=True);data[s]=d
 for k,s,name,refine in [(2,'GOLD','revert_1_both',True),(3,'USDJPY','prey_0_long',True),(4,'US100','revert_1_long',False)]:
  d=data[s];tt=d.index.as_unit('ns').asi8//60_000_000_000;c=d.c.to_numpy();h=d.h.to_numpy();l=d.l.to_numpy();ema=d.c.ewm(span=20,adjust=False).mean().to_numpy()
  for nm,ii,ss,aa in v15.signals(d):
   if nm!=name:continue
   for i,side,a in zip(ii,ss,aa):
    j=i
    if refine:
     found=False
     for j in range(i,min(i+5,len(tt))):
      if tt[j]-tt[i]!=j-i or tt[j]-tt[j-4]!=4:break
      if (side==1 and c[j-1]>max(h[j-2],h[j-3],h[j-4])) or (side==-1 and c[j-1]<min(l[j-2],l[j-3],l[j-4])):found=True;break
     if not found:continue
    ix=np.searchsorted(t,tt[j]);
    if ix<len(t) and t[ix]==tt[j]:sig[k,ix]=side;atr[k,ix]=a;qual[k,ix]=int(side*(c[j-1]-ema[j-1])>0)
   break
 for k,s in [(0,'GOLD'),(1,'US500')]:
  d,_=v13.load(path/f'{s}.pro_M5_2023.csv')
  if k==0:ii,ss,aa,*_=v13.ref_signal(d)
  else:
   for name,ii,ss,aa in v13.signals(d):
    if name=='240_sniper_long':break
  ix=grid.get_indexer(d.index[ii]);ok=ix>=0;sig[k,ix[ok]]=ss[ok];atr[k,ix[ok]]=aa[ok]
 spec=b.loc[[s+'.pro' for s in SYMS]];arr=np.stack([data[s][['o','h','l','c','prevsp','fx']].reindex(grid).to_numpy().T for s in SYMS]);return grid,t,arr,sig,atr,qual,spec

def main():
 ap=argparse.ArgumentParser();ap.add_argument('--data',type=Path,default=Path(__file__).parent);ap.add_argument('--out',type=Path,default=Path(__file__).parent);a=ap.parse_args();a.out.mkdir(exist_ok=True,parents=True)
 grid,t,arr,sig,atr,qual,spec=prepare(a.data);args=tuple(np.ascontiguousarray(arr[:,k,:]) for k in range(6))+(t,sig,atr,qual,spec.point.to_numpy(),(spec.contract_size*spec.lot_step).to_numpy(),(spec.contract_size*spec.min_lot).to_numpy(),(spec.contract_size*spec.max_lot).to_numpy())
 periods={'dev':('2025-09-01','2026-01-01'),'validation':('2026-01-01','2026-07-01'),'check':('2026-07-01','2026-11-21'),'full':('2025-09-01','2026-11-21')}
 cfgs=[('sniper',[1,1,0,0,0],.01,.005,1.,1.,0),('predator',[0,0,1,1,1],.01,.005,1.,1.,0),('combined',[1]*5,.01,.005,1.,1.,0)]
 for rs,rp in ((.005,.005),(.01,.0025),(.01,.01),(.0075,.0075)):cfgs.append((f'risk_{rs}_{rp}',[1]*5,rs,rp,1.,1.,0))
 for rr in (.5,.75,1.25,1.5):
  for stop in (.8,1.,1.25):cfgs.append((f'exit_{rr}_{stop}',[1]*5,.01,.005,rr,stop,0))
 for mode in (1,2,3):cfgs.append((f'filter_{mode}',[1]*5,.01,.005,1.,1.,mode))
 for k in range(5):
  en=[1]*5;en[k]=0;cfgs.append((f'without_{k}',en,.01,.005,1.,1.,0))
 def evaluate(cfg,period,cost,start=1500,save=False):
  name,en,rs,rp,rr,stop,filt=cfg;lo,hi=map(grid.searchsorted,periods[period]);lastbar=np.array([np.flatnonzero(np.isfinite(arr[k,0,lo:hi]))[-1]+lo for k in range(4)]);cash,vault,dd,bdd,skips,halt,logs,day=run(*args,lo,hi,lastbar,np.array(en,np.int8),rs,rp,cost,rr,stop,filt,start);p=logs[:,8];r=dict(model=name,period=period,cost=cost,start=start,end=cash+vault,vault=vault,ret=100*((cash+vault)/start-1),dd=dd,broker_dd=bdd,n=len(p),pf=p[p>0].sum()/max(1e-12,-p[p<0].sum()),wr=100*np.mean(p>0) if len(p) else 0,skips=skips,halt=halt)
  if save:
   z=pd.DataFrame(logs,columns=['module','entry_i','exit_i','side','qty','entry_price','exit_price','risk_eur','pnl','balance','reserve','reason']);z['module']=z.module.map(dict(enumerate(NAMES)));z['entry']=grid[z.entry_i.astype(int)];z['exit']=grid[z.exit_i.astype(int)];z.drop(columns=['entry_i','exit_i']).to_csv(a.out/f'Trades_{name}_{period}_{cost}_{start}.csv',index=False);pd.DataFrame({'date':pd.to_datetime(day[:,0],unit='D'),'equity':day[:,1]}).to_csv(a.out/f'Equity_{name}_{period}_{cost}_{start}.csv',index=False)
  return r
 rows=[];rank=[]
 for cfg in cfgs:
  r=evaluate(cfg,'dev',1.5);rows.append(r);rank.append((r['ret']/max(2,r['dd']) if r['n']>=40 and not r['halt'] else -100,cfg));print(cfg[0],round(r['ret'],2),round(r['dd'],2),r['n'],flush=True)
 rank.sort(key=lambda x:x[0],reverse=True);top=[x[1] for x in rank[:5]];chosen={c[0]:c for c in cfgs[:3]+top}
 for cfg in chosen.values():
  for period in ('validation','check','full'):
   for cost in (1.,1.5,2.5):rows.append(evaluate(cfg,period,cost,save=(period=='full' and cost==1.5)))
 for cfg in (cfgs[2],top[0]):
  for cost in (1.5,2.5):rows.append(evaluate(cfg,'full',cost,10000,True))
 pd.DataFrame(rows).to_csv(a.out/'V16_Results.csv',index=False);print(pd.DataFrame(rows).query('period=="full" and cost==1.5').to_string(index=False),flush=True)
if __name__=='__main__':main()
