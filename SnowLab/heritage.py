"""Compare old V203 modules in planned-risk units, without compounding bias."""
from collections import Counter
import csv
from functools import lru_cache
from . import lab,desk,robust,phase

GROUPS={'K0':(0,),'Kern':(0,1,2,8),'K7/10/11':(7,10,11)}
def original():
    for t in lab.read(desk.ROOT/'V203'/'cpp203.csv'):
        if int(t['case_id'])!=203 or float(t['start_equity'])!=5000:raise ValueError('Referenz geändert')
        yield (lab.stamp(t['entry'])[:16],t['symbol'],int(t['module']),int(t['side'])),float(t['pnl']),float(t['planned_risk'])

def mt5(p):
    fills={e['details']:float(e['planned_risk_cash']) for e in desk.audit(p,'events') if e['stage']=='FILL'}
    for t in desk.load(p)[1]:
        yield (t['entry'][:16],t['symbol'],int(t['module']),1 if t['side']=='Long' else -1),t['net'],fills[t['id']]

def samples():
    yield 'C++ V203 · 5.000 €',list(original())
    yield 'MT5 Dynamik · 5.000 €',list(mt5(desk.ROOT/'Dynamik'/'Referenz'))
    yield 'Jan–Aug 2025 · 1.500 €',list(mt5(robust.folder('Dynamik','StartEUR25')))
    yield 'Dynamik 2025 · 1.500 €',list(mt5(phase.folder('01','Dynamik')))
    yield 'Radar 2025 · 1.500 €',list(mt5(phase.folder('01')))

def metrics(rows,modules):
    subset=[(sig,pnl,risk) for sig,pnl,risk in rows if sig[2] in modules]
    r=[pnl/risk for sig,pnl,risk in subset]
    return (len(r),sum(v>0 for v in r),round(sum(v for sig,v,risk in subset),2),
            round(sum(r),3),round(sum(r)/len(r),3) if r else None,
            round(sum(r)-sum(sorted([x for x in r if x>0])[-2:]),3))

def matches(modules):
    (a,orig),(b,ref),*_=samples()
    def signals(rows):return Counter(sig for sig,pnl,risk in rows if sig[2] in modules)
    return sum((signals(orig)&signals(ref)).values())

@lru_cache(maxsize=1)
def annual():
    return {key:list(mt5(phase.folder(key,'Dynamik'))) for key in phase.YEARS}

def stability(modules):
    entries=[metrics(rows,modules) for rows in annual().values()]
    scores=[x[4] for x in entries if x[4] is not None]
    return (len(scores),sum(x[2]>0 for x in entries),sum(x[3]>0 for x in entries),
            sum(x[5]>0 for x in entries),min(scores,default=None),max(scores,default=None))

def export():
    with (phase.ROOT/'Stabilitaet.csv').open('w',encoding='utf-8-sig',newline='') as f:
        writer=csv.writer(f,delimiter=';')
        writer.writerow(['Dynamik','Fenster mit Trades','Positiv in EUR','Positiv in R','Positiv in R ohne Top 2','Kleinstes Ø R','Größtes Ø R'])
        for label,group in [('Alle',range(13)),*list(GROUPS.items())[1:],*[(desk.strategy(i),(i,)) for i in range(13)]]:
            writer.writerow([label,*[str(x).replace('.',',') for x in stability(group)]])

    with (phase.ROOT/'Bausteine.csv').open('w',encoding='utf-8-sig',newline='') as f:
        writer=csv.writer(f,delimiter=';')
        writer.writerow(['Datensatz','Modul oder Gruppe','Trades','Gewinner','Netto EUR','Summe R','Ø R','Summe R ohne zwei größte R-Gewinne'])
        for name,rows in samples():
            for label,modules in [('Alle',range(13)),*list(GROUPS.items())[1:],*[(f'K{i}',(i,)) for i in range(13)]]:
                writer.writerow([name,label,*['' if x is None else str(x).replace('.',',') for x in metrics(rows,modules)]])

if __name__=='__main__':export()
