"""Offline rolling evaluation of the existing engines."""
from pathlib import Path
import sys, argparse
import numpy as np
import pandas as pd

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'V20'))
import Monster_V16 as v
import V20_Test as h
import V20_Turbo_Engine as turbo

def prepare():
    c,grid,arr,args,params=h.inputs(ROOT)
    g,sig,stops,atr=h.old.prepare()
    t=g.index
    h1=h.old.higher_tf(g,'1h',12)
    h4=h.old.higher_tf(g,'4h',48)
    gap=((h4.ema50-h4.ema200).abs()/h4.atr).shift(1).reindex(h1.index.floor('4h')).to_numpy(float)
    pos=t.get_indexer(h1.index+pd.Timedelta(minutes=55))
    sel=pos[(pos>=0)&(gap>=.5)]
    s=np.zeros_like(sig);s[sel]=sig[sel]
    ns=t.as_unit('ns').asi8
    ta=[g[k].to_numpy(float) for k in ('o','h','l','c','fx')]+[g.spread.to_numpy(float)*.01,ns//86400000000000,np.asarray(t.year*12+t.month,np.int32),np.asarray(t.hour*60+t.minute,np.int32),ns//1000000000,atr,s,stops]
    gg,tt,aa,sg,at,q,b=v.prepare(ROOT)
    va=tuple(np.ascontiguousarray(aa[:,k,:]) for k in range(6))+(tt,sg,at,q,b.point.to_numpy(),(b.contract_size*b.lot_step).to_numpy(),(b.contract_size*b.min_lot).to_numpy(),(b.contract_size*b.max_lot).to_numpy())
    def replay(bot,choice,start,end,cap,stress):
        factor=1.5 if stress else 1.
        if bot=='Turbo':
            lo,hi=t.searchsorted([start,end])
            inputs=[x[lo:hi] for x in ta]
            inputs[5]=np.maximum(inputs[5],1.50)*factor
            m,ii,jj,pnl,_,_,_,_,_,_,_,_,_=turbo.simulate_turbo(*inputs,1.5*factor,.12*factor,.5*factor,0.,.1,100.,True,choice,2*cap,cap,20.,.5 if choice else 1.01)
            dd,final=m[8],m[6]
            dates=t[lo:hi]
        else:
            dates,data=(gg,aa) if bot=='V16' else (grid,arr)
            lo,hi=dates.searchsorted([start,end])
            last=np.array([np.flatnonzero(np.isfinite(x[0,lo:hi]))[-1]+lo for x in data])
            cost=1.5*factor
            if bot=='V16':
                cash,reserve,dd,_,_,_,z,_=v.run(*va,lo,hi,last,np.array([1,1,1,1,0],np.int8),.01,.005,cost,1.,1.,choice,cap,1.25)
            else:
                enabled=np.array(c['enabled'],np.int8)
                enabled[7]=1
                cash,reserve,dd,_,_,_,z,*_=h.run20(*args,lo,hi,last,enabled,.01,.005,cost,1.,1.,0,cap,1.25,*params,h.FLOOR,h.SLIP,h.MARGIN,h.SWAP,np.array(c['absolute']),np.array(c['trail_at']),np.array(c['trail_gap']),True,5.,.5,3000.,float(choice))
            final=cash+reserve
            ii,jj,pnl=z[:,1].astype(int),z[:,2].astype(int),z[:,8]
        if not np.isfinite(final) or not np.isclose(cap+sum(pnl),final,atol=.00001):raise ValueError('Balance mismatch')
        return final,dd,[(dates[i],dates[j],x) for i,j,x in zip(ii,jj,pnl)]
    return replay

def main(cap,out):
    if not np.isfinite(cap) or cap<=0:raise ValueError('Invalid capital')
    out.mkdir(exist_ok=True,parents=True)
    from snow import setup
    historical=setup()
    engines=prepare()
    months=pd.date_range('2025-09-01','2026-11-01',freq='MS')
    folds=[];trades=[];training=[]
    for bot,options in [('V16',[0,1,3]),('Hybrid',[1,2]),('Turbo',[6,0]),('Snow5',[.01,.0075]),('R2',[.0025,.00125])]:
        replay=historical if bot in ('Snow5','R2') else engines
        balances={False:cap,True:cap}
        for m in range(3,len(months)-1):
            month=str(months[m])[:7]
            scores={}
            for opt in options:
                end,dd,z=replay(bot,opt,months[m-3],months[m],cap,False)
                scores[opt]=100*(end/cap-1)-.5*dd if z else -1e9
                training.append([bot,month,str(months[m-3])[:7],opt,end,dd,len(z)])
            opt=max(scores,key=scores.get)
            for stress,start in balances.items():
                end,dd,z=replay(bot,opt,months[m],months[m+1],start,stress) if start>0 else (start,0,[])
                balances[stress]=end
                folds.append([bot,month,stress,opt,start,end,len(z),sum(x>0 for _,_,x in z),dd])
                for i,j,x in z:
                    if not months[m]<=i<=j<months[m+1]:raise ValueError('Fold leakage')
                    trades.append([bot,month,stress,i,j,x])
        print(bot,balances,flush=True)
    for name,data,keys in [('folds',folds,'bot month stress option start end trades wins dd'),('trades',trades,'bot month stress entry exit net'),('training',training,'bot month train_from option end dd trades')]:
        pd.DataFrame(data,columns=keys.split()).to_csv(out/(name+'.csv'),index=False)
if __name__=='__main__':
    p=argparse.ArgumentParser()
    p.add_argument('--capital',type=float,default=100)
    p.add_argument('--out',type=Path,default=ROOT/'BotLab'/'local')
    a=p.parse_args()
    main(a.capital,a.out)
    sys.path.insert(0,str(ROOT/'GoldWF'))
    from run import main as gold
    gold(a.capital,a.out/'gold')
    from verify import verify
    verify(a.out).to_csv(a.out/'summary.csv',index=False)
