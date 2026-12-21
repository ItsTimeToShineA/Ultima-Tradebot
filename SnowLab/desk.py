"""MT5 cash flows, closed positions and archived broker candles for Ultima."""
import csv, gzip, datetime as dt, tempfile, bisect
from functools import lru_cache
from decimal import Decimal
from pathlib import Path
from . import lab, ticks, shield, small
from .V203 import tester

NAMES=('Sniper','Impulse','ORB','Predator','S2','Long reversal','Shock retest','Daily wick','Impulse reclaim','ML','H1 failed sweep','Double fake','NAS NY08')
ROOT=Path(__file__).parent
def strategy(k):
    return f'K{k} · {NAMES[int(k)]}'

def streaks(values):
    w=l=mw=ml=0
    for v in values:
        w=w+1 if v>0 else 0
        l=l+1 if v<0 else 0
        mw=max(w,mw)
        ml=max(l,ml)
    return mw,ml

def audit(p,kind):
    tag=(p/'tag.txt').read_text().strip()
    return lab.read(p/f'SNOW5_R1_{tag}_{kind}.csv')

@lru_cache(maxsize=12)
def load(p):
    stats={r['metric']:float(r['value']) for r in audit(p,'summary') if r['module']=='-1'}
    fills={}
    rebuild=set()
    mode='Normal'
    for event in audit(p,'events'):
        if event['stage']=='BRAKE_ON':mode='Reduziert'
        if event['stage']=='BRAKE_OFF':mode='Normal'
        if event['stage']=='REBUILD_FILL':rebuild.add(event['details'])
        if event['stage']=='FILL':
            fills[event['details']]=dict(event,mode='Aufbau' if event['details'] in rebuild else mode)
    pending={}
    trades=[]
    months={}
    balance=paid=Decimal(0)
    for d in audit(p,'deals'):
        stamp=lab.stamp(d['time'])
        row=months.setdefault(stamp[:7],[balance,Decimal(0),Decimal(0),balance])
        amount=sum(Decimal(d[k]) for k in ('profit','commission','fee','swap'))
        balance+=amount
        row[3]=balance
        key=d['position_id']
        if key=='0':
            row[1]+=amount
            paid+=amount
            continue
        row[2]+=amount
        if d['entry_type']=='0':
            pending[key]=(d,amount)
        else:
            a,fee=pending.pop(key)
            fill=fills.get(key,{})
            trades.append(dict(id=key,mode=fill.get('mode','–'),entry=lab.stamp(a['time']),exit=stamp,t=int(a['time']),u=int(d['time']),
                price=float(a['price']),close=float(d['price']),symbol=a['symbol'],side='Long' if a['side']=='0' else 'Short',
                sl=float(fill.get('sl',0)),tp=float(fill.get('tp',0)),module=a['module'],net=float(amount+fee),lots=a['volume']))
    if pending or len(trades)!=stats['total_trades'] or abs(float(balance-paid)-stats['profit'])>.02:
        raise ValueError('MT5-Abrechnung unvollständig')
    return stats,trades,months,paid,balance

@lru_cache(maxsize=2)
def candles(symbol):
    p=ROOT/'Kurse'/(symbol+'.csv.gz')
    if not p.exists():return [],[]
    with gzip.open(p,'rt') as f:
        rows=[(int(t),float(o),float(h),float(l),float(c)) for t,o,h,l,c in csv.reader(f)]
    return [r[0] for r in rows],rows

def excursions(t):
    """Retrospective bid-bar proxy in units of original stop distance."""
    times,bars=candles(t['symbol'])
    first=bisect.bisect_right(times,t['t'])
    last=bisect.bisect_left(times,(t['u']//300)*300)
    distance=abs(t['price']-t['sl'])
    if last<=first or not distance or not t['sl']:return None
    d=1 if t['side']=='Long' else -1
    gross=d*(t['close']-t['price'])/distance
    path=[d*(px-t['price'])/distance for bar in bars[first:last] for px in bar[2:4]]
    best=max(0.,gross,max(path))
    worst=min(0.,gross,min(path))
    return best,worst,gross,best-gross

def window(trade,span=42):
    times,rows=candles(trade['symbol'])
    i=bisect.bisect_right(times,trade['t'])-1
    j=bisect.bisect_right(times,trade['u'])-1
    if i<0 or trade['t']-times[i]>=300:return [],0,0,None
    gap=trade['u']-times[j]>=300
    start=max(0,i-span)
    prior=rows[max(0,i-24):i]
    levels=(max(r[2] for r in prior),min(r[3] for r in prior)) if len(prior)==24 else None
    data=[]
    for k in range(start,min(len(rows),j+span//2+1)):
        ma=[sum(r[4] for r in rows[k-n+1:k+1])/n if k+1>=n else None for n in (20,50)]
        data.append((*rows[k],*ma))
    if gap:
        data=data[:j-start+1]+[(trade['u'],None,None,None,None,None,None)]
        j+=1
    return data,i-start,j-start,levels

def rolling(model):
    """Same calendar duration as the reference, closed balance with prior state."""
    trades=load(ROOT/model/'Durchlauf')[1]
    days=dt.date.fromisoformat(lab.FULL[1])-dt.date.fromisoformat(lab.FULL[0])
    rows=[]
    for month in range(1,10):
        start=dt.date(2025,month,2 if month==1 else 1)
        end=start+days
        first=lab.epoch(start.isoformat())
        stop=lab.epoch(end.isoformat())+86400
        before=5000+sum(x['net'] for x in trades if x['u']<first)
        inside=[x['net'] for x in trades if first<=x['u']<stop]
        cash=peak=before
        dd=0
        for net in inside:
            cash+=net
            peak=max(peak,cash)
            dd=max(dd,100*(1-cash/peak))
        rows.append((start.isoformat(),end.isoformat(),before,cash,lab.return_pct(cash-before,before),dd,len(inside)))
    return rows

def request(model,cap,rate,start,end):
    if model not in ('Schutz','Adaptiv','Selektiv','Dynamik','Aufbau','Balance','Confirm9','Fade','Close10'):raise ValueError('Profil')
    q=lab.key('Confirm9' if model in ('Schutz','Adaptiv','Selektiv','Dynamik','Aufbau','Balance') else model,cap,start,end)
    r=Decimal(str(rate).replace(',','.'))
    if not r.is_finite() or r<0 or r!=r.quantize(Decimal('.01')):raise ValueError('Monatsrate prüfen')
    return model,q['capital'],f'{r:.2f}',start,end

def cached(args):
    model,cap,rate,a,b=args
    if rate=='0.00' and model in ('Balance','Dynamik'):
        from . import robust
        for key,dates in robust.WINDOWS.items():
            if key.startswith('Gold') or dates!=(a,b) or cap!=('1500.00' if key.startswith('Start') else '100.00' if key=='Klein' else '5000.00'):continue
            p=robust.folder(model,key)
            if (p/'tag.txt').exists():return p
    if cap=='1500.00' and rate=='250.00' and (a,b)==('2025-01-02','2025-08-29') and model in ('Dynamik','Balance'):
        p=ROOT/'Start1500'/('Plan'+model)
        if (p/'plan.txt').exists():return p
    if (a,b)==lab.FULL and cap==rate=='100.00':
        p=small.ROOT/'L100'/('Monatlich' if model=='Close10' else model)
        if (p/'Ergebnis.csv').exists() or (p/'plan.txt').exists():return p
    if (a,b)==lab.FULL and model=='Dynamik' and cap=='100.00' and rate=='250.00':
        p=small.ROOT/'L100/Dynamik250'
        if (p/'plan.txt').exists():return p
    if rate=='0.00' and model in ('Dynamik','Selektiv','Aufbau') and cap in ('100.00','500.00'):
        for name,dates in shield.QUARTERS.items():
            p=ROOT/model/cap.split('.')[0]/name
            if (a,b)==dates and (p/'tag.txt').exists():return p
    if cap=='5000.00' and rate=='0.00':
        if model in ('Schutz','Adaptiv','Selektiv','Dynamik','Aufbau'):
            for key,dates in dict(shield.WINDOWS|shield.QUARTERS,Durchlauf=shield.LONG).items():
                if dates==(a,b) and (ROOT/model/key/'tag.txt').exists():return ROOT/model/key
        elif (a,b)==lab.FULL:return ROOT/'archive'/model
    for p in lab.HOME.glob('plan-*'):
        if (p/'plan.txt').exists() and (p/'plan.txt').read_text().splitlines()==list(args):return p

def simulate(args):
    model,cap,rate,a,b=request(*args)
    if model=='Balance':
        from . import robust
        cfg=robust.settings(model)
    elif model in ('Adaptiv','Selektiv','Dynamik','Aufbau'):
        cfg=dict(ticks.settings('Confirm9'),brake=True,selective=model!='Adaptiv',depth=model in ('Dynamik','Aufbau'),rebuild=model=='Aufbau')
    else:cfg=shield.config() if model=='Schutz' else ticks.settings(model)
    if float(rate):
        cfg['modules']|=small.PLAN
        cfg['monthly']=float(rate)
    lab.HOME.mkdir(exist_ok=True)
    folder=Path(tempfile.mkdtemp(prefix='plan-',dir=lab.HOME))
    tag=tester.run('WickPattern',float(cap),folder,dt.date.fromisoformat(a),dt.date.fromisoformat(b),**cfg)
    report=(folder/(tag+'.htm')).read_text('utf16')
    stats,_,months,paid,_=load(folder)
    first,last=[dt.date.fromisoformat(lab.stamp(stats[k+'_observed_epoch'])[:10]) for k in ('first','last')]
    n=(last.year-first.year)*12+last.month-first.month
    if ('100% echter Ticks' not in report or 'AuditTag='+tag+'</b>' not in report or
        not 0<=(first-dt.date.fromisoformat(a)).days<=4 or not 0<=(dt.date.fromisoformat(b)-last).days<=4 or
        paid!=Decimal(cap)+n*Decimal(rate) or stats['monthly_payments']!=(n if float(rate) else 0) or
        stats['risk_scale']!=cfg['scale'] or stats['module_mask']!=cfg['mask'] or stats['gate_modules']!=cfg['modules'] or
        stats.get('recovery_brake',0)!=int(cfg.get('brake',False)) or
        stats.get('rebuild_mode',0)!=int(cfg.get('rebuild',False)) or
        stats.get('depth_only',0)!=int(cfg.get('depth',False)) or
        stats.get('selective_brake',0)!=int(cfg.get('selective',False)) or
        stats['k9_mode']!=cfg.get('k9mode',0)):
        raise ValueError('Tickdaten, Zeitraum oder Einzahlungen unvollständig')
    (folder/'plan.txt').write_text('\n'.join(args))
    print(folder)

if __name__=='__main__':
    import sys
    simulate(request(*sys.argv[1:]))
