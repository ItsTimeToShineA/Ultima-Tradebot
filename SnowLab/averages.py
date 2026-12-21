"""Closed-bar moving averages and descriptive gold breakout study."""
from . import desk,lab,phase
from array import array
from functools import lru_cache
import bisect,csv
from collections import defaultdict

PERIODS=(9,20,50,100,200)
FRAMES=(5,15,60)

@lru_cache(maxsize=6)
def series(sym,minutes):
    width=60*minutes
    bars={}
    for t,o,h,l,c in desk.candles(sym)[1]:
        end=(t//width+1)*width
        if end in bars:
            row=bars[end]
            row[1]=max(h,row[1])
            row[2]=min(l,row[2])
            row[3]=c
        else:bars[end]=[o,h,l,c]
    times=sorted(bars)
    candles=[bars[t] for t in times]
    values={}
    for n in PERIODS:
        sma,ema=array('d'),array('d')
        total=0.
        for i,(_,_,_,v) in enumerate(candles):
            total+=v
            if i>=n:total-=candles[i-n][3]
            sma.append(total/n)
            ema.append(v if not i else ema[-1]+(v-ema[-1])*2/(n+1))
        values['SMA',n]=sma
        values['EMA',n]=ema
    return times,candles,values

def snapshot(sym,t):
    for frame in FRAMES:
        times,bars,values=series(sym,frame)
        i=bisect.bisect_right(times,t)-1
        if i<200:continue
        for (kind,n),v in values.items():
            prior=bars[i-1][3]-v[i-1]
            diff=bars[i][3]-v[i]
            cross='Aufwärts' if prior<=0<diff else 'Abwärts' if prior>=0>diff else '–'
            yield frame,times[i],kind,n,v[i],v[i]-v[i-1],diff,cross

def scan():
    from datetime import datetime,timezone
    start=int(datetime(2025,1,1,tzinfo=timezone.utc).timestamp())
    stop=int(datetime(2026,12,1,tzinfo=timezone.utc).timestamp())
    times,bars,values=series('GOLD.pro',15)
    atr=bars[0][1]-bars[0][2]
    for i in range(1,len(times)-4):
        t=times[i]
        o,h,l,c=bars[i]
        prev=bars[i-1][3]
        scale=atr
        atr+=(max(h,prev)-min(l,prev)-atr)/14
        if t<start or t+3600>stop or times[i+4]-t!=3600 or t-times[i-1]!=900 or not scale:continue
        # Only evaluate outcomes on 12 fully observed M5 bars.
        mt,_=desk.candles('GOLD.pro')
        j=bisect.bisect_left(mt,t)
        if j+11>=len(mt) or mt[j]!=t or mt[j+11]!=t+3300:continue
        for d in (1,-1):
            level=max(d*r[1 if d==1 else 2] for r in bars[i-20:i])
            high=h if d==1 else -l
            if high<=level:continue
            confirmed=d*c>level
            surge=h-l>=1.5*scale
            edge=d*(c-o)>0 and high-d*c<=.25*(h-l)
            forward=bars[i+1:i+5]
            move=max(d*r[1 if d==1 else 2] for r in forward)-d*c
            back=d*forward[-1][3]<=level
            yield t,d,confirmed,surge,edge,move>=scale,back,d*(forward[-1][3]-c)/scale

def export():
    stats=defaultdict(lambda:[0,0,0,0.])
    for t,d,closed,surge,edge,hit,back,net in scan():
        segment='2025' if lab.stamp(t).startswith('2025') else '2026 bis November'
        def add(group):
            for k in ('Gesamt',segment):
                a=stats[k,group]
                a[0]+=1;a[1]+=hit;a[2]+=back;a[3]+=net
        if not closed:
            add('Nur Docht')
            continue
        add('Schluss außerhalb')
        if not surge or not edge:continue
        add('Starker Schluss')
        for frame in FRAMES:
            times,_,v=series('GOLD.pro',frame)
            j=bisect.bisect_right(times,t)-1
            for kind in ('SMA','EMA'):
                for n in PERIODS:
                    line=v[kind,n]
                    sign='mit' if d*(line[j]-line[j-1])>0 else 'ohne'
                    add(f'M{frame} {kind}{n} {sign} Steigung')
                if all(d*(v[kind,a][j]-v[kind,b][j])>0 for a,b in zip(PERIODS,PERIODS[1:])):
                    add(f'M{frame} {kind} 9/20/50/100/200 geordnet')
                fast,slow=v[kind,20],v[kind,50]
                if d*(fast[j]-slow[j])>0:
                    add(f'M{frame} {kind} 20/50')
                    if d*(fast[j-1]-slow[j-1])<=0:add(f'M{frame} {kind} 20/50 Kreuzung')
    with (phase.ROOT/'Durchschnitte.csv').open('w',encoding='utf-8-sig',newline='') as f:
        out=csv.writer(f,delimiter=';')
        out.writerow(['Zeitraum','Merkmal','Fälle','+1 ATR in 60 min','Nach 60 min zurück','Ø Richtung nach 60 min in ATR'])
        for (k,g),(n,h,b,s) in sorted(stats.items()):out.writerow([k,g,n,h,b,f'{s/n:.4f}'.replace('.',',')])

if __name__=='__main__':export()
