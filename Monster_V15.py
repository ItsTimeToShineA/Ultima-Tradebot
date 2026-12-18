"""M1 research only; no broker orders. Run python Monster_V15.py --data PATH.
Requires pandas, numpy, numba. Broker-local bar times; modeled costs, no tick quotes.
"""
import argparse, math
from pathlib import Path
import numpy as np
import pandas as pd
from numba import njit
SYMS=['GOLD','EURUSD','GBPUSD','USDJPY','US100','US500']
COST={'GOLD':(.20,.04),'EURUSD':(.00003,.00001),'GBPUSD':(.00006,.00002),'USDJPY':(.003,.001),'US100':(1.5,.3),'US500':(.9,.1)}
PERIODS={'dev':('2025-09-01','2026-01-01'),'validation':('2026-01-01','2026-07-01'),'check':('2026-07-01','2026-11-27')}

def load(p):
 z=pd.read_csv(p,sep='\t'); idx=pd.to_datetime(z['<DATE>']+' '+z['<TIME>'],format='%Y.%m.%d %H:%M:%S');d=pd.DataFrame({n:z[k].to_numpy(float) for n,k in zip(['o','h','l','c','sp'],['<OPEN>','<HIGH>','<LOW>','<CLOSE>','<SPREAD>'])},index=idx).sort_index();bad=~(np.isfinite(d).all(axis=1)&(d.l>0)&(d.h>=d[['o','c','l']].max(axis=1))&(d.l<=d[['o','c','h']].min(axis=1))&(d.sp>=0));dup=d.index.duplicated(keep='last');q=dict(rows=len(d),invalid=int(bad.sum()),duplicates=int(dup.sum()),first=str(d.index[0]),last=str(d.index[-1]),median_spread=float(d.sp.median()));return d.loc[~(bad|dup)].copy(),q

def bars(d,m):
 r=d[['o','h','l','c']].resample(f'{m}min',label='left',closed='left');x=r.agg({'o':'first','h':'max','l':'min','c':'last'});x=x.loc[r.c.count()==m].copy();x.index+=pd.Timedelta(minutes=m)
 for k in (20,50,200):x['e'+str(k)]=x.c.ewm(span=k,adjust=False,min_periods=k).mean()
 tr=pd.concat([x.h-x.l,(x.h-x.c.shift()).abs(),(x.l-x.c.shift()).abs()],axis=1).max(axis=1);x['atr']=tr.ewm(alpha=1/14,adjust=False,min_periods=14).mean();return x

def signals(d):
 x=bars(d,5); h1,h4,m15,m30=[bars(d,m).reindex(x.index,method='ffill') for m in (60,240,15,30)]
 up=(h1.e20>h1.e50)&(h4.e50>h4.e200);dn=(h1.e20<h1.e50)&(h4.e50<h4.e200);hh=x.h.shift().rolling(12).max();ll=x.l.shift().rolling(12).min();z=(x.c-x.c.rolling(20).mean())/x.c.rolling(20).std();strength=(h1.e20-h1.e50).abs()/h1.atr
 fam={'stalker':(up&(x.l<x.e20)&(x.c>x.e20)&(x.c>x.o),dn&(x.h>x.e20)&(x.c<x.e20)&(x.c<x.o)), 'ambush':(up&(x.c>hh)&(x.c-x.o>.3*x.atr),dn&(x.c<ll)&(x.o-x.c>.3*x.atr)), 'prey':((strength<.7)&(x.l<ll)&(x.c>ll),(strength<.7)&(x.h>hh)&(x.c<hh)), 'revert':((strength<.7)&(z.shift()<-2)&(z>=-2),(strength<.7)&(z.shift()>2)&(z<=2))}
 pos=d.index.get_indexer(x.index);a=x.atr.to_numpy(); ts=x.index; minute=d.index.as_unit('ns').asi8//60_000_000_000
 for f,(u,v) in fam.items():
  for strict in (False,True):
   U=u.copy();V=v.copy()
   if strict:
    U&=(m15.e20>m15.e50)&(m30.e20>m30.e50)&(h1.c>h1.e20)&(h4.c>h4.e50); V&=(m15.e20<m15.e50)&(m30.e20<m30.e50)&(h1.c<h1.e20)&(h4.c<h4.e50)
   for mode in ('both','long','short'):
    side=np.where(U&(mode!='short'),1,np.where(V&(mode!='long'),-1,0));mask=(pos>=4)&(side!=0)&np.isfinite(a)&(a>0)&(ts.hour>=7)&(ts.hour<19);ii=pos[mask];ss=side[mask].astype(np.int8);aa=a[mask];ok=minute[ii]-minute[ii-1]==1;yield f'{f}_{int(strict)}_{mode}',ii[ok],ss[ok],aa[ok]

@njit(cache=True)
def sim(o,h,l,c,sp,fx,t,ii,ss,aa,w,rr,hold,floor,slip,point,cost,refine,lo,hi,step,minq,maxq):
 bal=1500.;peak=bal;dd=0.;gp=0.;gl=0.;n=0;wins=0;last=lo-1;skips=0
 for k in range(len(ii)):
  i=ii[k];side=ss[k]
  if i<=last or i<lo or i>=hi-1:continue
  if dd>=12:break
  if refine:
   found=False
   for j in range(i,min(i+5,hi-1)):
    if t[j]-t[i]!=j-i or t[j]-t[j-4]!=4:break
    if (side==1 and c[j-1]>max(h[j-2],h[j-3],h[j-4])) or (side==-1 and c[j-1]<min(l[j-2],l[j-3],l[j-4])):i=j;found=True;break
   if not found:continue
  if t[i]-t[i-1]!=1 or fx[i]<=0 or not np.isfinite(fx[i]):continue
  spr=max(floor,sp[i-1]*point)*cost;slippage=slip*cost;ep=o[i]+(spr if side==1 else 0)+side*slippage;dist=w*aa[k]
  if dist<2*(spr+2*slippage):continue
  stop=ep-side*dist;target=ep+side*rr*dist;risk=(dist+slippage)/fx[i];curdd=100*(1-bal/peak);frac=.005*(.25 if curdd>=10 else .5 if curdd>=5 else 1);qty=math.floor(min(bal*frac/risk,bal*5/(ep/fx[i]),maxq)/step+1e-9)*step
  if qty+1e-9<minq:skips+=1;continue
  j=i;xp=ep
  while j<hi:
   sprj=max(floor,sp[j-1]*point)*cost;ask=sprj if side==-1 else 0.;op=o[j]+ask;low=l[j]+ask;high=h[j]+ask
   if (low<=stop if side==1 else high>=stop):xp=(min(op,stop) if side==1 else max(op,stop))-side*slippage;break
   if (high>=target if side==1 else low<=target):xp=target-side*slippage;break
   if t[j]-t[i]>=hold or t[j]%1440>=1260 or j==hi-1:xp=c[j]+ask-side*slippage;break
   j+=1
  days=t[j]//1440-t[i]//1440;pnl=qty*(side*(xp-ep)/fx[j]-days*.00025*cost*ep/fx[i]);bal+=pnl;peak=max(peak,bal);dd=max(dd,100*(1-bal/peak));n+=1;last=j
  if pnl>0:gp+=pnl;wins+=1
  else:gl-=pnl
 return bal,dd,n,gp/max(1e-12,gl),100*wins/max(1,n),skips

def main():
 ap=argparse.ArgumentParser();ap.add_argument('--data',type=Path,default=Path(__file__).parent);ap.add_argument('--out',type=Path,default=Path(__file__).parent);a=ap.parse_args();a.out.mkdir(exist_ok=True,parents=True);b=pd.read_csv(a.data/'Snowball_Broker_Specs.csv',sep=';').set_index('symbol');eur,_=load(a.data/'EURUSD.pro_M1_20250.csv');fx=eur.c.copy();fx.index+=pd.Timedelta(minutes=1);rows=[];qrows=[];sel=[]
 for s in SYMS:
  d,q=load(a.data/f'{s}.pro_M1_20250.csv');qrows.append(dict(symbol=s,**q));d['fx']=fx.reindex(d.index,method='ffill');
  if s=='USDJPY':d['fx']*=d.c.shift(1)
  d.dropna(inplace=True);v=b.loc[s+'.pro'];step,minq,maxq=[v.contract_size*v[k] for k in ('lot_step','min_lot','max_lot')];floor,slip=COST[s];arr=[d[k].to_numpy(float) for k in ['o','h','l','c','sp','fx']]+[d.index.as_unit('ns').asi8//60_000_000_000];bounds={p:tuple(d.index.searchsorted(v) for v in dates) for p,dates in PERIODS.items()};ranks=[]
  def run(cfg,p,cost):
   ii,ss,aa,w,rr,hold,refine=cfg;end,dd,n,pf,wr,skips=sim(*arr,ii,ss,aa,w,rr,hold,floor,slip,v.point,cost,refine,*bounds[p],step,minq,maxq);return dict(end=end,ret=100*(end/1500-1),dd_closed=dd,n=n,pf=pf,wr=wr,skips=skips)
  for name,ii,ss,aa in signals(d):
   for w,rr,hold in ((1.5,.75,60),(2.,1.5,180),(2.,2.,180),(1.2,1.,60)):
    for refine in (False,True):
     key=f'{name}_{w}_{rr}R_{hold}m_M{1 if refine else 5}';cfg=(ii,ss,aa,w,rr,hold,refine);ms=[]
     for p in ('dev','validation'):
      m=run(cfg,p,1.5);rows.append(dict(symbol=s,model=key,period=p,cost=1.5,**m));ms.append(m)
     if min(m['n'] for m in ms)>=20 and min(m['ret'] for m in ms)>0 and min(m['pf'] for m in ms)>=1.1:ranks.append((min(m['ret']/max(1.,m['dd_closed']) for m in ms),key,cfg))
  ranks.sort(key=lambda x:x[0],reverse=True);print(s,'passing',len(ranks),flush=True)
  for rank,(score,key,cfg) in enumerate(ranks[:3],1):
   for cost in (1.,1.5,2.5):
    m=run(cfg,'check',cost);sel.append(dict(symbol=s,model=key,rank=rank,score=score,period='check',cost=cost,**m))
   # Compare exact same rule with other entry method, no selection on check.
   alt=cfg[:-1]+(not cfg[-1],);m=run(alt,'check',1.5);sel.append(dict(symbol=s,model=key[:-1]+('5' if cfg[-1] else '1'),rank=rank,score=score,period='check_alternative_entry',cost=1.5,**m))
  pd.DataFrame(rows).to_csv(a.out/'V15_Search.csv',index=False);pd.DataFrame(qrows).to_csv(a.out/'V15_Data.csv',index=False);pd.DataFrame(sel).to_csv(a.out/'V15_Candidates.csv',index=False)
 print(pd.DataFrame(sel).to_string(index=False),flush=True)
if __name__=='__main__':main()
