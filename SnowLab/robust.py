"""Paired MT5 tests with fixed settings. No model selection on the evaluation period."""
from datetime import date,timedelta
from statistics import mean,median
from pathlib import Path
import tempfile,shutil
from . import lab,ticks,desk
from .shield import QUARTERS
ROOT=Path(__file__).parent/'Robustheit'
WINDOWS={
    'Gold23':('2023-01-03','2023-12-29'),
    'Gold24':('2024-01-02','2024-09-30'),
    'EUR25':('2025-01-02','2025-08-29'),
    'Klein':('2025-01-02','2025-08-29'),
    'Sommer':('2025-06-02','2025-08-29'),
    'Woche':('2026-12-14','2026-12-18'),
    'Dezember':('2026-12-16','2026-12-18'),
}
WINDOWS.update({'Start'+k:v for k,v in WINDOWS.items() if k in ('EUR25','Sommer','Woche','Dezember')})
WINDOWS.update({'Start'+k:v for k,v in QUARTERS.items() if k.startswith('2025-Q') and k[-1] in '12'})
MODELS=('Dynamik','Balance')
def settings(model,gold=False):
    if model not in MODELS:raise ValueError(model)
    cfg=dict(ticks.settings('Confirm9'),brake=True,selective=True,depth=True)
    if model=='Balance':
        cfg.update(scale=.50,mask=8191 & ~48,rebuild=True)
    if gold:cfg.update(mask=cfg['mask'] & ~4103,gold_usd=True)
    return cfg

def folder(model,window):
    if window.startswith('Start'):return ROOT/model/window
    if model=='Dynamik' and window in ('EUR25','Sommer'):
        return desk.ROOT/model/('Winter' if window=='EUR25' else window)
    return ROOT/model/window

def run(model,window):
    dst=folder(model,window)
    if dst.exists():return
    cap=1500 if window.startswith('Start') else 100 if window=='Klein' else 5000
    start,end=WINDOWS[window]
    cfg=settings(model,window.startswith('Gold'))
    lab.HOME.mkdir(exist_ok=True)
    p=Path(tempfile.mkdtemp(prefix=f'robust-{model}-{window}-',dir=lab.HOME))
    print(p,flush=True)
    tag=ticks.tester.run('WickPattern',cap,p,date.fromisoformat(start),date.fromisoformat(end),**cfg)
    s=ticks.analyse.analyse(p,dict(start=start,end=end,capital=str(cap)),**cfg)
    if s['quote_gaps'] or s['postfill_unknown_or_breach']:raise ValueError('Kurs- oder Risikoprüfung')
    if (lab.stamp(s['first_observed_epoch'])[:10],lab.stamp(s['last_observed_epoch'])[:10])!=(start,end):raise ValueError('Unvollständige Tickdaten')
    desk.load(p)
    dst.mkdir(parents=True)
    for f in p.iterdir():
        if f.suffix in ('.csv','.png','.set','.ini','.htm','.txt'):
            shutil.copyfile(f,dst/f.name)
    print(model,window,s['profit'],s['equity_dd_pct'],flush=True)

if __name__=='__main__':
    import sys
    for name in sys.argv[1:]:
        for model in MODELS:run(model,name)

def weeks(p):
    """Monday to Friday broker weeks, return on opening balance. Include idle weeks."""
    from decimal import Decimal
    stats,_,_,capital,final=desk.load(p)
    if stats['monthly_payments']:raise ValueError('Nur ohne Einzahlungen')
    first,last=[date.fromisoformat(lab.stamp(stats[k+'_observed_epoch'])[:10]) for k in ('first','last')]
    by_day={}
    for d in desk.audit(p,'deals'):
        if d['position_id']=='0':continue
        day=date.fromisoformat(lab.stamp(d['time'])[:10])
        by_day[day]=by_day.get(day,Decimal(0))+sum(Decimal(d[k]) for k in ('profit','commission','fee','swap'))
    start=first-timedelta(days=first.weekday())
    rows=[]
    while start<=last:
        pnl=sum((by_day.get(start+timedelta(days=i),0) for i in range(7)),Decimal(0))
        if start>=first and start+timedelta(days=4)<=last:
            rows.append((start.isoformat(),float(capital),float(pnl),float(100*pnl/capital)))
        capital+=pnl
        start+=timedelta(days=7)
    if abs(capital-final)>Decimal('.01'):raise ValueError('Unvollständige Wochenbilanz')
    return rows

def metrics(p):
    s,t,_,initial,final=desk.load(p)
    r=[x[-1] for x in weeks(p)]
    return [lab.return_pct(final-initial,initial),s['equity_dd_pct'],len(t),len(r),
            mean(r) if r else None,median(r) if r else None,min(r,default=None),max(r,default=None),
            sum(v<0 for v in r),sum(v>=100 for v in r)]

def cases(primary=False):
    for key in sorted(WINDOWS,key=lambda key:not key.startswith('Start')):
        if primary and not key.startswith('Start'):continue
        paths=[folder(model,key) for model in MODELS]
        if all((p/'tag.txt').is_file() for p in paths):
            for model,p in zip(MODELS,paths):
                yield model,key,p,metrics(p)

def export():
    import csv
    with (ROOT/'Wochen.csv').open('w',encoding='utf-8-sig',newline='') as f:
        writer=csv.writer(f,delimiter=';')
        writer.writerow(['Profil','Test','Startkapital','Währung','Montag','Startsaldo','Gebucht','Rendite %'])
        for model,key,p,_ in cases():
            capital=int(desk.load(p)[3])
            for day,cash,pnl,r in weeks(p):
                writer.writerow([model,key,capital,'USD' if key.startswith('Gold') else 'EUR',day,*[f'{x:.4f}'.replace('.',',') for x in (cash,pnl,r)]])

def stress(p):
    """Fixed fills only. Extra cost per position as a share of its initial risk."""
    a,trades,_,capital,end=desk.load(p)
    fills={row['details']:row for row in desk.audit(p,'events') if row['stage']=='FILL'}
    if len(fills)!=len(trades):raise ValueError('Fehlende Ausführungen')
    total=sum(float(fills[t['id']]['planned_risk_cash']) for t in trades)
    if total<=0:raise ValueError('Kein geplantes Risiko')
    net=float(end-capital)
    cheap=[t for t in trades if float(fills[t['id']]['friction'])<=.05]
    low_net=sum(x['net'] for x in cheap)
    return (len(trades),net,total,net-.01*total,net-.02*total,net-.05*total,
            100*net/total if net>0 else None,len(cheap),low_net,len(trades)-len(cheap),net-low_net)

def export_stress():
    import csv
    with (ROOT/'Kosten.csv').open('w',encoding='utf-8-sig',newline='') as f:
        writer=csv.writer(f,delimiter=';')
        writer.writerow(['Profil','Start','Ende','Trades','Netto EUR','Summe Risikobudgets EUR','Netto +1% R','Netto +2% R','Netto +5% R','Gewinnschwelle % R','Günstig n','Günstig EUR','Teurer n','Teurer EUR'])
        for model,key,p,_ in cases(primary=True):
            writer.writerow([model,*WINDOWS[key],*[str(round(v,4)).replace('.',',') if v is not None else '–' for v in stress(p)]])
