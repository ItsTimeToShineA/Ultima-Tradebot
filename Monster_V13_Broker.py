"""Offline multi-market backtest. No broker connection or orders."""
from pathlib import Path
import argparse, math, heapq
import numpy as np
import pandas as pd
from numba import njit
ROOT=Path(__file__).resolve().parent
from Monster_V13_Intraday import signals as intraday_signals
from Monster_V13_Session import signals as session_signals
SYMS=['GOLD','EURUSD','GBPUSD','USDJPY','USDCHF','AUDUSD','DE30','US100','US500','OILBRNT','OILWTI','SILVER']
# point, spread floor, slippage/side, minimum quantity and step (assumed underlying units), margin rate scenario
SPECS={'GOLD':(.01,.20,.04,1,.05),'EURUSD':(.00001,.00003,.00001,1000,1/30),'GBPUSD':(.00001,.00006,.00002,1000,1/30),'USDJPY':(.001,.003,.001,1000,1/30),'USDCHF':(.00001,.00006,.00002,1000,1/30),'AUDUSD':(.00001,.00004,.00001,1000,.05),'DE30':(.1,1.3,.3,.25,.05),'US100':(.1,1.5,.3,.2,.05),'US500':(.1,.9,.1,.5,.05),'OILBRNT':(.01,.05,.01,10,.1),'OILWTI':(.01,.05,.01,10,.1),'SILVER':(.001,.009,.003,50,.1)}
# Low-balance spread add-on as a cautious scenario; raw data may already include some markup.
MARKUP={'GOLD':.12,'EURUSD':.00002,'GBPUSD':.00005,'USDJPY':.002,'USDCHF':.00005,'AUDUSD':.00003,'DE30':.4,'US100':.4,'US500':.2,'OILBRNT':.01,'OILWTI':.01,'SILVER':.005}
SWAP={s:(0. if s in ('DE30','US100','US500','OILBRNT','OILWTI') else .00025) for s in SPECS}

GROUP={s:('index' if s in ('DE30','US100','US500') else 'oil' if s.startswith('OIL') else 'metal' if s in ('GOLD','SILVER') else 'fx') for s in SYMS}
YEARS=[2023,2024,2025,2026]; COSTS={'base':1.,'stress':1.5,'extreme':2.5}
def load(p):
    z=pd.read_csv(p,sep='\t'); idx=pd.to_datetime(z['<DATE>']+' '+z['<TIME>'],format='%Y.%m.%d %H:%M:%S'); d=pd.DataFrame({n:z[k].to_numpy(float) for n,k in zip(['o','h','l','c','sp'],['<OPEN>','<HIGH>','<LOW>','<CLOSE>','<SPREAD>'])},index=idx).sort_index()
    bad=~(np.isfinite(d).all(axis=1)&(d.l>0)&(d.h>=d[['o','c','l']].max(axis=1))&(d.l<=d[['o','c','h']].min(axis=1))&(d.sp>=0)); dup=d.index.duplicated(keep='last'); q=dict(rows=len(d),invalid=int(bad.sum()),duplicates=int(dup.sum()),first=str(d.index[0]),last=str(d.index[-1]),median_spread_points=float(d.sp.median()),p95_spread_points=float(d.sp.quantile(.95))); return d.loc[~(bad|dup)].copy(),q
def bars(d,m):
    r=d[['o','h','l','c']].resample(f'{m}min',label='left',closed='left'); x=r.agg({'o':'first','h':'max','l':'min','c':'last'});x=x.loc[r.c.count()==m//5].copy();x.index+=pd.Timedelta(minutes=m)
    for k in (20,50,200):x['e'+str(k)]=x.c.ewm(span=k,adjust=False,min_periods=k).mean()
    tr=pd.concat([x.h-x.l,(x.h-x.c.shift()).abs(),(x.l-x.c.shift()).abs()],axis=1).max(axis=1);x['atr']=tr.ewm(alpha=1/14,adjust=False,min_periods=14).mean();return x
def signals(d):
    h4=bars(d,240); h4['slope']=h4.e50.diff(5)
    for m in (60,120,240):
        x=bars(d,m); k=h4.reindex(x.index,method='ffill'); up=(k.e50>k.e200)&(k.slope>0); dn=(k.e50<k.e200)&(k.slope<0)
        hh=x.h.shift().rolling(20).max();ll=x.l.shift().rolling(20).min();delta=x.c.diff();gain=delta.clip(lower=0).ewm(alpha=1/14,adjust=False,min_periods=14).mean();loss=(-delta.clip(upper=0)).ewm(alpha=1/14,adjust=False,min_periods=14).mean();rsi=100*gain/(gain+loss);z=(x.c-x.c.rolling(20).mean())/x.c.rolling(20).std(); strength=(k.e50-k.e200).abs()/k.atr; vr=x.atr/x.atr.rolling(50).median()
        fam={'sniper':(up&(x.e20>x.e50)&(x.c>hh)&(x.c-x.o>.3*x.atr),dn&(x.e20<x.e50)&(x.c<ll)&(x.o-x.c>.3*x.atr)), 'stalker':(up&(x.l<x.e20)&(x.c>x.e20)&(x.c>x.o),dn&(x.h>x.e20)&(x.c<x.e20)&(x.c<x.o)), 'ambush':(up&(x.c>hh)&(vr.shift()<1),dn&(x.c<ll)&(vr.shift()<1)), 'prey':((strength<1.5)&(x.l<ll)&(x.c>ll),(strength<1.5)&(x.h>hh)&(x.c<hh)), 'revert':((strength<1.5)&(z.shift()<-2)&(z>=-2),(strength<1.5)&(z.shift()>2)&(z<=2)), 'rsi':(up&(rsi.shift()<45)&(rsi>=45),dn&(rsi.shift()>55)&(rsi<=55))}
        pos=d.index.get_indexer(x.index); a=x.atr.to_numpy(); ts=x.index
        for f,(u,v) in fam.items():
            for mode in ('both','long','short'):
                side=np.where(u & (mode!='short'),1,np.where(v & (mode!='long'),-1,0)); mask=(pos>=1)&(side!=0)&np.isfinite(a)&(a>0)&(ts.hour>=4)&(ts.hour<21); ii=pos[mask]; ss=side[mask].astype(np.int8); aa=a[mask]; ok=(d.index.as_unit('ns').asi8[ii]-d.index.as_unit('ns').asi8[ii-1])==300_000_000_000; yield f'{m}_{f}_{mode}',ii[ok],ss[ok],aa[ok]
def ref_signal(d):
    # V11-like H1/H4 breakout plus MACD confirmation, original candle-based stop.
    x=bars(d,60); h4=bars(d,240); h4['slope']=h4.e50.diff(5);k=h4.reindex(x.index,method='ffill')
    up=(k.e50>k.e200)&(k.slope>0)&(x.e20>x.e50)&(x.c>x.e50);dn=(k.e50<k.e200)&(k.slope<0)&(x.e20<x.e50)&(x.c<x.e50)
    macd=x.c.ewm(span=12,adjust=False).mean()-x.c.ewm(span=26,adjust=False).mean();hist=macd-macd.ewm(span=9,adjust=False).mean();strength=(k.e50-k.e200).abs()/k.atr
    u=up&(strength>=.5)&(hist>0)&(x.c>x.h.shift().rolling(20).max())&(x.c-x.o>.3*x.atr);v=dn&(strength>=.5)&(hist<0)&(x.c<x.l.shift().rolling(20).min())&(x.o-x.c>.3*x.atr)
    side=np.where(u,1,np.where(v,-1,0)); stop=np.where(side==1,x.l-.15*x.atr,x.h+.15*x.atr);pos=d.index.get_indexer(x.index);mask=(pos>=1)&(side!=0)&(x.index.hour>=7)&(x.index.hour<19)&np.isfinite(stop);ii=pos[mask];ss=side[mask].astype(np.int8);aa=-stop[mask];ok=(d.index.as_unit('ns').asi8[ii]-d.index.as_unit('ns').asi8[ii-1])==300_000_000_000;return ii[ok],ss[ok],aa[ok],1.,4.,120

@njit(cache=True)
def trade_sim(o,h,l,c,sp,fx,t,indices,sides,atr,width,rr,hold,floor,slip,point,cost,comm,swap_rate,lo,hi):
    # entry, exit, side, entry price, exit price, risk EUR/unit, net EUR/unit, notional EUR/unit, swap EUR/unit
    out=np.empty((len(indices),9));n=0;last=lo-1
    for p in range(len(indices)):
        i=indices[p]; side=sides[p]
        if i<=last or i<lo or i>=hi-1:continue
        spread=max(floor,sp[i-1]*point)*cost; slippage=slip*cost; ep=o[i]+(spread if side==1 else 0)+side*slippage; dist=width*atr[p] if atr[p]>0 else side*(ep+atr[p]-(spread if side==-1 else 0)); totalcost=spread+2*slippage+2*comm*ep
        if dist<2*totalcost or fx[i]<=0 or not np.isfinite(fx[i]):continue
        sl=ep-side*dist; tp=ep+side*rr*dist; risk=(dist+slippage+comm*(ep+sl))/fx[i]
        if risk<=0:continue
        j=i;xp=ep
        while j<hi:
            spj=max(floor,sp[j-1]*point)*cost; ask=spj if side==-1 else 0.;op=o[j]+ask; low=l[j]+ask; high=h[j]+ask
            stop=(low<=sl if side==1 else high>=sl); target=(high>=tp if side==1 else low<=tp)
            if stop:xp=(min(op,sl) if side==1 else max(op,sl))-side*slippage;break
            if target:xp=tp-side*slippage;break
            if t[j]-t[i]>=hold*3600 or (hold<=12 and (t[j]//60)%1440>=21*60+45) or j==hi-1:xp=c[j]+ask-side*slippage;break
            j+=1
        days=t[j]//86400-t[i]//86400; sw=days*swap_rate*cost*ep/fx[i];pnl=(side*(xp-ep)-comm*(ep+xp))/fx[j]-sw
        out[n,0]=i;out[n,1]=j;out[n,2]=side;out[n,3]=ep;out[n,4]=xp;out[n,5]=risk;out[n,6]=pnl;out[n,7]=ep/fx[i];out[n,8]=sw;n+=1;last=j
    return out[:n]
def stats(a):
    if len(a)==0:return dict(n=0,ret=0.,dd=0.,pf=0.,wr=0.,avgR=0.)
    r=a[:,6]/a[:,5]; frac=np.minimum(.005,5*a[:,5]/a[:,7]); gains=r*frac;e=np.r_[1.,np.cumprod(1+gains)]; dd=np.max(1-e/np.maximum.accumulate(e))*100
    return dict(n=len(r),ret=(e[-1]-1)*100,dd=dd,pf=gains[gains>0].sum()/max(1e-12,-gains[gains<0].sum()),wr=100*np.mean(r>0),avgR=r.mean())
def portfolio(proposals,data,ys,cost,start=1500.,risk=.005,step_scale=1.):
    # Skipped trades do not regenerate suppressed signals. At most one concurrent position/group.
    dates=pd.date_range(f'{min(ys)}-01-01',min(pd.Timestamp(f'{max(ys)+1}-01-01'),pd.Timestamp('2026-11-27')),freq='5min',inclusive='left');times=dates.as_unit('ns').asi8; marks=np.zeros(len(dates)+1); realized=np.zeros(len(dates)+1); events=[]
    for s,a in proposals.items():
        ix=data[s].index.as_unit('ns').asi8; yy=data[s].index.year.to_numpy()
        for row in a:
            i,j=map(int,row[:2]);
            if yy[i] in ys and yy[j] in ys:events.append((ix[i],s,ix[j],row))
    events.sort(key=lambda x:(x[0],x[1])); cash=start;vault=0.;peak=start;vault_peak=max(start,10000.);active=[];openrisk=0.;openlev=0.;openmargin=0.;lastday=-1;daystart=start;records=[];skips={};halt=False;equity_peak=start;mark_cursor=0;realized_cum=0.;last_total=start
    def skip(reason):skips[reason]=skips.get(reason,0)+1
    def settle(until):
        nonlocal cash,vault,openrisk,openlev,openmargin,peak,vault_peak
        while active and active[0][0]<until:
            ts,s,qty,r,lev,margin,pnl,idx=heapq.heappop(active);cash+=pnl;openrisk-=r;openlev-=lev;openmargin-=margin; total=cash+vault
            if total>vault_peak:
                cut=(total-vault_peak)*.2;cash-=cut;vault+=cut;vault_peak=total
            peak=max(peak,cash+vault); records[idx]['balance_after_exit']=cash;records[idx]['reserve_after_exit']=vault
    for ts,s,end,row in events:
        settle(ts); j0=int(np.searchsorted(times,ts))
        if j0>mark_cursor:
            increments=np.cumsum(realized[mark_cursor:j0])+realized_cum
            eqseg=start+increments+marks[mark_cursor:j0]
            highs=np.maximum.accumulate(np.r_[equity_peak,eqseg])[1:]
            if np.any(eqseg<.88*highs):halt=True
            equity_peak=max(equity_peak,float(highs[-1]));last_total=float(eqseg[-1]);realized_cum=float(increments[-1]);mark_cursor=j0
        equity=last_total-vault;total=last_total;dd=1-total/max(equity_peak,peak)
        if dd>=.12:halt=True
        if halt:skip('halt');continue
        day=ts//86400000000000
        if day!=lastday:lastday=day;daystart=equity
        if equity<daystart*.98:skip('daily_brake');continue
        if any(GROUP[x[1]]==GROUP[s] for x in active):skip('group');continue
        if equity<=0:skip('equity');continue
        fraction=risk*(.25 if dd>=.10 else .5 if dd>=.05 else 1.);step=SPECS[s][3]*step_scale; mrate=SPECS[s][4]; unitrisk=row[5];unitnot=row[7]
        budget=min(equity*fraction,.02*equity-openrisk);levbudget=5*equity-openlev;mbudget=.5*equity-openmargin;qty=math.floor(max(0,min(budget/unitrisk,levbudget/unitnot,mbudget/(unitnot*mrate)))/step+1e-9)*step
        if qty<=0:skip('minimum_size_or_cap');continue
        i,j=map(int,row[:2]);side=row[2];ep=row[3];pnl=qty*row[6];rrisk=qty*unitrisk;lev=qty*unitnot;margin=lev*mrate;j1=int(np.searchsorted(times,end));d=data[s];point,floor,slip,_,_=SPECS[s]; slippage=slip*COSTS[cost];comm=0.;sub=d.iloc[i:j+1];prevsp=d.sp.iloc[i-1:j].to_numpy(); val=qty*(side*(sub.c.to_numpy()+np.where(side==-1,np.maximum(floor,prevsp*point)*COSTS[cost],0)-side*slippage-ep)-comm*(ep+sub.c.to_numpy()))/sub.fx.to_numpy();val-=qty*((sub.index.as_unit('ns').asi8//86400000000000)-(ts//86400000000000))*SWAP[s]*COSTS[cost]*ep/d.fx.iloc[i];val[-1]=pnl
        loc=np.searchsorted(times[j0:j1+1],sub.index.as_unit('ns').asi8);seq=pd.Series(val,index=loc).reindex(np.arange(j1-j0+1)).ffill().to_numpy();marks[j0:j1+1]+=seq;realized[j1+1]+=pnl
        openrisk+=rrisk;openlev+=lev;openmargin+=margin;idx=len(records);heapq.heappush(active,(end,s,qty,rrisk,lev,margin,pnl,idx));records.append(dict(symbol=s,entry=pd.Timestamp(ts),exit=pd.Timestamp(end),side=int(side),qty=qty,entry_price=ep,exit_price=row[4],risk_eur=rrisk,pnl=pnl,notional=lev))
    settle(2**63-1);eq=start+np.cumsum(realized)[:-1]+marks[:-1];dd=np.max(1-eq/np.maximum.accumulate(np.r_[start,eq])[1:])*100;pnl=np.array([r['pnl'] for r in records]);n=len(pnl)
    m=dict(start=start,end=cash+vault,cash=cash,vault=vault,ret=100*(cash+vault-start)/start,dd_m5_close=dd,n=n,pf=pnl[pnl>0].sum()/max(1e-12,-pnl[pnl<0].sum()),wr=100*np.mean(pnl>0) if n else 0,halt=halt,skipped=sum(skips.values()),**{'skip_'+k:v for k,v in skips.items()});return m,pd.DataFrame(records),pd.Series(eq,index=dates)
def main():
    ap=argparse.ArgumentParser();ap.add_argument('--data',type=Path,default=ROOT);args=ap.parse_args();data={};quality=[]
    for s in SYMS:
        d,q=load(args.data/f'{s}.pro_M5_2023.csv');d.sp+=MARKUP[s]/SPECS[s][0];data[s]=d;quality.append(dict(symbol=s,**q))
    pd.DataFrame(quality).to_csv(ROOT/'V13_Broker_Data.csv',index=False)
    for s,d in data.items():
        eur=data['EURUSD'].c.shift(1).reindex(d.index,method='ffill');fx=eur if s not in ('DE30','USDCHF','USDJPY') else (pd.Series(1.,index=d.index) if s=='DE30' else eur*d.c.shift(1));d['fx']=fx;d.dropna(inplace=True); data[s]=d.loc[:'2026-11-20 22:55:00'].copy()
    search=[];selected=[];streams={c:{} for c in COSTS};refs={c:{} for c in COSTS};diagnostics=[]
    for s,d in data.items():
        arr=[d[k].to_numpy(float) for k in ['o','h','l','c','sp','fx']]+[d.index.as_unit('ns').asi8//10**9];point,floor,slip,_,_=SPECS[s];bounds={y:(d.index.searchsorted(f'{y}-01-01'),d.index.searchsorted(f'{y+1}-01-01')) for y in YEARS};cfgs={};ranks=[]
        def test(cfg,y,cost):
            ii,ss,aa,width,rr,hold=cfg;return trade_sim(*arr,ii,ss,aa,width,rr,hold,floor,slip,point,COSTS[cost],0.,SWAP[s],*bounds[y])
        families=[('intra',intraday_signals,((1.5,.75,6),(2.,1.5,12),(2.,3.,12),(1.2,1.5,6))),('swing',signals,((1.5,2.,24),(2.,3.,72),(2.5,4.,120),(1.2,3.,120))),('session',session_signals,((1.5,1.,4),(2.,2.,6),(2.5,3.,8),(1.5,2.,8)))]
        for family,gen,params in families:
            for name,ii,ss,aa in gen(d):
                for width,rr,hold in params:
                    key=f'{family}_{name}_{width}_{rr}R_{hold}h';cfg=(ii,ss,aa,width,rr,hold);ds=[]
                    for y in (2023,2024):
                        m=stats(test(cfg,y,'stress'));search.append(dict(symbol=s,model=key,year=y,**m));ds.append(m)
                    if min(x['n'] for x in ds)>=25 and min(x['ret'] for x in ds)>0 and min(x['pf'] for x in ds)>=1.10:
                        score=min(x['ret']/max(2,x['dd']) for x in ds);ranks.append((score,key));cfgs[key]=cfg
        if s=='GOLD':
            cfg=ref_signal(d)
            for cost in COSTS:
                aa=[test(cfg,y,cost) for y in YEARS];refs[cost][s]=np.concatenate(aa)
                for y,a in zip(YEARS,aa):diagnostics.append(dict(symbol=s,model='V11_like_ref',cost=cost,year=y,accepted=True,**stats(a)))
        ranks.sort(reverse=True);print(s,'configs',720,'pass train',len(ranks),flush=True)
        if not ranks:continue
        score,key=ranks[0];cfg=cfgs[key];valid=stats(test(cfg,2025,'stress'));accepted=valid['n']>=25 and valid['ret']>0 and valid['pf']>=1.05;selected.append(dict(symbol=s,model=key,train_score=score,accepted=accepted,**{'validation_'+k:v for k,v in valid.items()}))
        for cost in COSTS:
            aa=[]
            for y in YEARS:
                a=test(cfg,y,cost);aa.append(a);diagnostics.append(dict(symbol=s,model=key,cost=cost,year=y,accepted=accepted,**stats(a)))
            if accepted:streams[cost][s]=np.concatenate(aa)
    pd.DataFrame(search).to_csv(ROOT/'V13_Broker_Search.csv',index=False);pd.DataFrame(selected).to_csv(ROOT/'V13_Broker_Selected.csv',index=False);pd.DataFrame(diagnostics).to_csv(ROOT/'V13_Broker_Individual.csv',index=False)
    rows=[]
    for cost in COSTS:
        for mode,proposals in [('new',streams[cost]),('reference',refs[cost]),('combined',dict(streams[cost],**refs[cost]))]:
            for ys in ([2023],[2024],[2025],[2026],YEARS):
                for cap,risk,scale in ((1500,.005,1),(1500,.01,1),(1500,.005,.1),(10000,.005,1),(10000,.01,1)):
                    m,t,e=portfolio(proposals,data,ys,cost,cap,risk,scale);tag='_'.join(map(str,ys));rows.append(dict(mode=mode,cost=cost,period=tag,risk=risk,step_scale=scale,**m))
                    if cap==1500 and risk==.01 and scale==1 and cost=='stress':
                        t.to_csv(ROOT/f'V13_Broker_Trades_{mode}_{tag}.csv',index=False);e.resample('ME').last().to_csv(ROOT/f'V13_Broker_Equity_{mode}_{tag}.csv',header=['equity'])
    pd.DataFrame(rows).to_csv(ROOT/'V13_Broker_Portfolio.csv',index=False);print(pd.DataFrame(selected).to_string(index=False),flush=True);print(pd.DataFrame(rows).query('cost=="stress" and risk==.005 and step_scale==1 and start==1500').to_string(index=False),flush=True)
if __name__=='__main__':main()
