"""Offline research, no orders. Common minute-level equity; known historical data, not independent OOS."""
from pathlib import Path
import argparse, math
import numpy as np
import pandas as pd
from numba import njit
import Monster_V15 as v15
import Monster_V16 as v16
import Monster_V13_Broker as v13
SYMS=['GOLD','US500','USDJPY','US100']; NAMES=['Gold Sniper','SP500 Sniper','Gold Predator','USDJPY Predator','Nasdaq Predator','Gold S2','Gold S3']
MK=np.array([0,1,0,2,3,0,0]); GP=np.array([0,1,0,2,1,0,0]); FLOOR=np.array([.20,.9,.003,1.5]); SLIP=np.array([.04,.1,.001,.3]); MARGIN=np.array([.05,.05,1/30,.05]); SWAP=np.array([.00025,0,.00025,0]); WIDTH=np.array([1.,1.2,2.,2.,1.2,1.,1.]); RR=np.array([4.,3.,1.5,1.5,1.,3.2,3.2]); HOLD=np.array([7200,7200,180,180,60,720,720])
@njit(cache=True)
def run(o,h,l,c,sp,fx,t,sig,atr,qual,point,step,minq,maxq,lo,hi,lastbar,en,rs,rp,cost,rrscale,stopscale,filt,start,buffer=1.,rv=.005,rrv=3.2,holdv=720,close_end=True):
 cash=start; vault=0.; vp=max(start,10000.); peak=start; bp=start; equity=start; dd=0.; bdd=0.; halt=False; day=-1; dayeq=start; skips=0
 side=np.zeros(7,np.int64); q=np.zeros(7); ep=np.zeros(7); st=np.zeros(7); tp=np.zeros(7); risk=np.zeros(7); lev=np.zeros(7); entry=np.zeros(7,np.int64); ef=np.ones(7); mtm=np.zeros(7); losses=np.zeros(7,np.int64); logs=np.empty((20000,12)); count=0; daily=np.empty((hi-lo,2)); dn=0
 for j in range(lo,hi):
  today=t[j]//1440
  if day!=today:
   if day!=-1:daily[dn,0]=day;daily[dn,1]=equity+vault;dn+=1
   day=today;dayeq=equity
  for k in range(7):
   m=MK[k];s=sig[k,j]
   if en[k]==0 or s==0 or side[k]!=0 or (close_end and j>=lastbar[m]) or not np.isfinite(o[m,j]):continue
   if halt or equity<=0 or equity<.98*dayeq:skips+=1;continue
   conflict=False
   for a in range(7):
    if side[a]!=0 and GP[a]==GP[k]:conflict=True
   if conflict:skips+=1;continue
   spr=max(FLOOR[m],sp[m,j]*point[m])*cost;sl=SLIP[m]*cost;f=fx[m,j];price=o[m,j]+(spr if s==1 else 0)+s*sl
   di=s*(price+atr[k,j]-(spr if s==-1 else 0)) if k==0 or k>=5 else WIDTH[k]*atr[k,j]*(stopscale if k>=2 else 1.)
   if not np.isfinite(f) or f<=0 or not np.isfinite(di) or di<2*(spr+2*sl):continue
   if filt==1 and 2<=k<5 and di<4*(spr+2*sl):continue
   if filt==2 and 2<=k<5 and qual[k,j]==0:continue
   frac=(rs if k<2 else rp if k<5 else rv)*(.25 if equity<.90*bp else .5 if equity<.95*bp else 1.)
   if filt==3 and losses[k]>=2:frac*=.5
   ur=buffer*(di+sl)/f;un=price/f;openrisk=0.;openlev=0.;openmargin=0.
   for a in range(7):openrisk+=risk[a];openlev+=lev[a];openmargin+=lev[a]*MARGIN[MK[a]]
   qty=math.floor(max(0.,min(min(equity*frac,.02*equity-openrisk)/ur,(5*equity-openlev)/un,(.5*equity-openmargin)/(un*MARGIN[m]),maxq[m]))/step[m]+1e-9)*step[m]
   if qty+1e-9<minq[m]:skips+=1;continue
   side[k]=s;q[k]=qty;ep[k]=price;st[k]=price-s*di;tp[k]=price+s*di*(rrv if k>=5 else RR[k]*(rrscale if k>=2 else 1.));risk[k]=qty*ur;lev[k]=qty*un;entry[k]=j;ef[k]=f
  for k in range(7):
   s=side[k];m=MK[k]
   if s==0 or not np.isfinite(o[m,j]):continue
   spr=max(FLOOR[m],sp[m,j]*point[m])*cost;sl=SLIP[m]*cost;ask=spr if s==-1 else 0.;op=o[m,j]+ask;low=l[m,j]+ask;high=h[m,j]+ask;xp=c[m,j]+ask-s*sl;reason=0
   if (low<=st[k] if s==1 else high>=st[k]):xp=(min(op,st[k]) if s==1 else max(op,st[k]))-s*sl;reason=1
   elif (high>=tp[k] if s==1 else low<=tp[k]):xp=tp[k]-s*sl;reason=2
   elif t[j]-t[entry[k]]>=(holdv if k>=5 else HOLD[k]) or (k>=2 and t[j]%1440>=1260) or (close_end and j==lastbar[m]):reason=3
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
 return cash,vault,dd,bdd,skips,halt,logs[:count],daily[:dn],np.vstack((side.astype(np.float64),q,ep,st,tp,risk,entry.astype(np.float64),mtm)),equity

def add_v9(z,path,trend=0,micro=2,offset=2):
 grid,t,arr,sig,atr,qual,spec=z
 raw=pd.read_csv(path/'GOLD.pro_M1_20250.csv',sep='\t');raw.index=pd.to_datetime(raw['<DATE>']+' '+raw['<TIME>'],format='%Y.%m.%d %H:%M:%S');raw=raw.sort_index();raw=raw[~raw.index.duplicated(keep='last')]
 d=pd.DataFrame({k:raw[col].astype(float) for k,col in zip(['o','h','l','c','v'],['<OPEN>','<HIGH>','<LOW>','<CLOSE>','<TICKVOL>'])});d=d[np.isfinite(d).all(axis=1)&(d.l>0)&(d.h>=d[['o','l','c']].max(axis=1))&(d.l<=d[['o','h','c']].min(axis=1))&(d.v>=0)]
 x=v15.bars(d,15);vol=d.v.resample('15min').sum();vol.index+=pd.Timedelta(minutes=15);vol=vol.reindex(x.index); utc=x.index-pd.Timedelta(hours=offset);ny=utc.tz_localize('UTC').tz_convert('America/New_York').tz_localize(None);day=(ny-pd.Timedelta(hours=17)).normalize();vw=(((x.h+x.l+x.c)/3*vol).groupby(day).cumsum()/vol.groupby(day).cumsum().replace(0,np.nan));minute=utc.hour*60+utc.minute
 bear=(x.c<x.e20)&(x.e20<x.e50)&(x.c<vw)&(((minute>=420)&(minute<630))|((minute>=750)&(minute<930)))&(utc.dayofweek<5)
 if trend:
  h=v15.bars(d,60).reindex(x.index,method='ffill');bear&=h.e20<h.e50
 if trend==2:
  h=v15.bars(d,240).reindex(x.index,method='ffill');bear&=h.e50<h.e200
 mh=x.h.shift().rolling(micro).max();s2=bear&(x.h>mh)&(x.c<mh)&(x.c<x.o)&(mh-x.c>.05*x.atr);s3=bear&(x.h>x.e20)&(x.c<x.e20)&(x.o-x.c>.2*x.atr)&(x.c<x.l.shift())
 sig=np.vstack((sig,np.zeros((2,len(grid)),np.int8)));atr=np.vstack((atr,np.zeros((2,len(grid)))));qual=np.vstack((qual,np.zeros((2,len(grid)),np.int8)))
 for k,mask in [(5,s2),(6,s3)]:
  idx=grid.get_indexer(x.index[mask]);stop=(x.h+.25*x.atr)[mask].to_numpy();ok=(idx>=0)&np.isfinite(stop);sig[k,idx[ok]]=-1;atr[k,idx[ok]]=-stop[ok]
 return grid,t,arr,sig,atr,qual,spec

def args_for(z):
 grid,t,arr,sig,atr,qual,spec=z
 return tuple(np.ascontiguousarray(arr[:,k,:]) for k in range(6))+(t,sig,atr,qual,spec.point.to_numpy(),(spec.contract_size*spec.lot_step).to_numpy(),(spec.contract_size*spec.min_lot).to_numpy(),(spec.contract_size*spec.max_lot).to_numpy())

def evaluate(z,args,period,enabled,rs=.01,rp=.005,rv=.005,rr=3.2,hold=720,cost=1.5,capital=1500.,buffer=1.25,close_end=True):
 grid,t,arr,*_=z;lo,hi=map(grid.searchsorted,period);last=np.array([np.flatnonzero(np.isfinite(arr[k,0,lo:hi]))[-1]+lo for k in range(4)]);cash,v,dd,bdd,skips,halt,logs,daily,positions,eq=run(*args,lo,hi,last,np.array(enabled,np.int8),rs,rp,cost,1.,1.,0,capital,buffer,rv,rr,hold,close_end);p=logs[:,8];r=dict(end=eq+v,balance=cash,reserve=v,ret=100*((eq+v)/capital-1),dd=dd,broker_dd=bdd,n=len(p),pf=p[p>0].sum()/max(1e-12,-p[p<0].sum()),overruns=int((p< -logs[:,7]).sum()),halt=bool(halt),s2=int((logs[:,0]==5).sum()),s3=int((logs[:,0]==6).sum()));return r,logs,daily,positions
