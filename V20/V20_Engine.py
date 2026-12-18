"""V18 offline research engine, no orders. Derived from V17; configurable exits and modules."""
import numpy as np
import math
from numba import njit
@njit(cache=True)
def run20(o,h,l,c,sp,fx,t,sig,atr,qual,point,step,minq,maxq,lo,hi,lastbar,en,rs,rp,cost,rrscale,stopscale,filt,start,buffer,risks,rrs,widths,holds,maps,groups,floors,slips,margins,swaps,absolute,trail_at,trail_gap,close_end=True,cap=5.,margin_fraction=.5,threshold=10000.,boost_scale=1.):
 reached=start>=threshold; cash=start; vault=0.; vp=max(start,10000.); peak=start; bp=start; equity=start; dd=0.; bdd=0.; halt=False; day=-1; dayeq=start; skips=0; maxlev=0.; maxmargin=0.; capbind=0; marginbind=0
 K=len(en); side=np.zeros(K,np.int64); q=np.zeros(K); ep=np.zeros(K); st=np.zeros(K); tp=np.zeros(K); risk=np.zeros(K); lev=np.zeros(K); entry=np.zeros(K,np.int64); ef=np.ones(K); mtm=np.zeros(K); orig=np.zeros(K); best=np.zeros(K); losses=np.zeros(K,np.int64); logs=np.empty((20000,12)); count=0; daily=np.empty((hi-lo,2)); dn=0
 for j in range(lo,hi):
  today=t[j]//1440
  if day!=today:
   if day!=-1:daily[dn,0]=day;daily[dn,1]=equity+vault;dn+=1
   day=today;dayeq=equity
  for k in range(K):
   m=maps[k];s=sig[k,j]
   if en[k]==0 or s==0 or side[k]!=0 or (close_end and j>=lastbar[m]) or not np.isfinite(o[m,j]):continue
   if halt or equity<=0 or equity<.98*dayeq:skips+=1;continue
   conflict=False
   for a in range(K):
    if side[a]!=0 and groups[a]==groups[k]:conflict=True
   if conflict:skips+=1;continue
   spr=max(floors[m],sp[m,j]*point[m])*cost;sl=slips[m]*cost;f=fx[m,j];price=o[m,j]+(spr if s==1 else 0)+s*sl
   di=s*(price+atr[k,j]-(spr if s==-1 else 0)) if absolute[k] else widths[k]*atr[k,j]
   if not np.isfinite(f) or f<=0 or not np.isfinite(di) or di<2*(spr+2*sl):continue
   if filt==1 and 2<=k<5 and di<4*(spr+2*sl):continue
   if filt==2 and 2<=k<5 and qual[k,j]==0:continue
   frac=risks[k]*(boost_scale if (k==7 and not reached) else 1.)*(.25 if equity<.90*bp else .5 if equity<.95*bp else 1.)
   if filt==3 and losses[k]>=2:frac*=.5
   ur=buffer*(di+sl)/f;un=price/f;openrisk=0.;openlev=0.;openmargin=0.
   for a in range(K):openrisk+=risk[a];openlev+=lev[a];openmargin+=lev[a]*margins[maps[a]]
   riskqty=min(equity*frac,.02*equity-openrisk)/ur
   levqty=(cap*equity-openlev)/un; marginqty=(margin_fraction*equity-openmargin)/(un*margins[m])
   if levqty<min(riskqty,marginqty,maxq[m]):capbind+=1
   if marginqty<min(riskqty,levqty,maxq[m]):marginbind+=1
   qty=math.floor(max(0.,min(riskqty,levqty,marginqty,maxq[m]))/step[m]+1e-9)*step[m]
   if qty+1e-9<minq[m]:skips+=1;continue
   maxlev=max(maxlev,(openlev+qty*un)/equity);maxmargin=max(maxmargin,(openmargin+qty*un*margins[m])/equity)
   side[k]=s;q[k]=qty;ep[k]=price;st[k]=price-s*di;tp[k]=price+s*di*rrs[k];risk[k]=qty*ur;lev[k]=qty*un;entry[k]=j;ef[k]=f;orig[k]=di;best[k]=0.
  for k in range(K):
   s=side[k];m=maps[k]
   if s==0 or not np.isfinite(o[m,j]):continue
   spr=max(floors[m],sp[m,j]*point[m])*cost;sl=slips[m]*cost;ask=spr if s==-1 else 0.;op=o[m,j]+ask;low=l[m,j]+ask;high=h[m,j]+ask;xp=c[m,j]+ask-s*sl;reason=0
   if (low<=st[k] if s==1 else high>=st[k]):xp=(min(op,st[k]) if s==1 else max(op,st[k]))-s*sl;reason=1
   elif (high>=tp[k] if s==1 else low<=tp[k]):xp=tp[k]-s*sl;reason=2
   elif t[j]-t[entry[k]]>=holds[k] or (2<=k<=6 and t[j]%1440>=1260) or (close_end and j==lastbar[m]):reason=3
   net=q[k]*(s*(xp-ep[k])/fx[m,j]-(t[j]//1440-t[entry[k]]//1440)*swaps[m]*cost*ep[k]/ef[k]);mtm[k]=net
   if not reason and trail_at[k]>0:
    best[k]=max(best[k],s*((high if s==1 else low)-ep[k]))
    if best[k]>=trail_at[k]*orig[k]:
     candidate=ep[k]+s*(best[k]-trail_gap[k]*orig[k]);st[k]=max(st[k],candidate) if s==1 else min(st[k],candidate)
   if reason:
    cash+=net;total=cash+vault
    if total>vp:
     cut=.2*(total-vp);cash-=cut;vault+=cut;vp=total;bp=max(cash,bp-cut)
    losses[k]=losses[k]+1 if net<0 else 0
    if count>=len(logs):raise ValueError("Trade log capacity exceeded")
    logs[count,0]=k;logs[count,1]=entry[k];logs[count,2]=j;logs[count,3]=s;logs[count,4]=q[k];logs[count,5]=ep[k];logs[count,6]=xp;logs[count,7]=risk[k];logs[count,8]=net;logs[count,9]=cash;logs[count,10]=vault;logs[count,11]=reason;count+=1
    side[k]=0;q[k]=0.;risk[k]=0.;lev[k]=0.;mtm[k]=0.
  equity=cash+mtm.sum();total=equity+vault;reached|=cash>=threshold;peak=max(peak,total);bp=max(bp,equity);dd=max(dd,100*(1-total/peak));bdd=max(bdd,100*(1-equity/bp));halt|=bdd>=12
 daily[dn,0]=day;daily[dn,1]=equity+vault;dn+=1
 return cash,vault,dd,bdd,skips,halt,logs[:count],daily[:dn],np.vstack((side.astype(np.float64),q,ep,st,tp,risk,entry.astype(np.float64),mtm)),equity,maxlev,maxmargin,capbind,marginbind
