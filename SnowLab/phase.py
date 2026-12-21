"""Paired MT5 runs on rolling calendar years. No live trading."""
from datetime import date,timedelta
from pathlib import Path
from dataclasses import dataclass
from functools import lru_cache
import tempfile,shutil
from . import compass,desk,lab,robust,series,ticks

ROOT=desk.ROOT/'Marktphasen'
YEARS={f'{m:02}':(date(2025,m,1),date(2026,m,1)-timedelta(days=1)) for m in range(1,13)}
WINDOWS={**YEARS,'Woche':tuple(map(date.fromisoformat,series.WEEK))}
TARGET=19500
CONTROLS=('01','07','12')
MODELS=('Dynamik','Radar','RadarPause','Kern')
def folder(key,model='Radar'):
    return ROOT/model/key

def run(key,model='Radar'):
    execute(folder(key,model),model,*WINDOWS[key])

def execute(dst,model,start,end):
    if model not in (*MODELS,'Momentum20','Trail','Sichern'):raise ValueError(model)
    if dst.exists():return
    cfg=dict(robust.settings('Dynamik'),leverage=20)
    lab.HOME.mkdir(exist_ok=True)
    p=Path(tempfile.mkdtemp(prefix='Phase-',dir=lab.HOME))
    print('START',model,start,end,p,flush=True)
    with tempfile.TemporaryDirectory() as work:
        if model=='Sichern':test=compass.build(Path(work),protect=True)
        elif model=='Trail':test=compass.build(Path(work),trail=True)
        elif model=='Momentum20':test=compass.build(Path(work),momentum=True)
        else:test=compass.build(Path(work),phase=True,pause=model in MODELS[2:],core=model=='Kern') if model!='Dynamik' else ticks.tester.run
        test('WickPattern',1500,p,start,end,**cfg)
    s=ticks.analyse.analyse(p,dict(start=start.isoformat(),end=end.isoformat(),capital='1500'),**cfg)
    valid=s.get('protect_early')==1 if model=='Sichern' else s.get('atr_trail')==1 if model=='Trail' else s.get('momentum20')==1 if model=='Momentum20' else s.get('phase_router',0)==MODELS.index(model)
    if not valid or s['quote_gaps'] or s['postfill_unknown_or_breach']:
        raise ValueError('Prüfung der Tickdaten oder Risikogrenze fehlgeschlagen')
    desk.load(p)
    shutil.copytree(p,dst,ignore=shutil.ignore_patterns('*.log'))
    print('DONE',model,start,end,s['profit'],s['equity_dd_pct'],flush=True)


NAMES={'RANGE':'Seitwärts','TREND':'Trend','MIXED':'Übergang','NAS':'US100'}
ROUTES={'RANGE':'Umkehr am Rand','TREND':'Impuls','MIXED':'Dynamik','NAS':'K12 unverändert'}

@dataclass
class Decision:
    time:str
    module:str
    side:str
    phase:str
    passed:bool
    data:dict
    index:int|None=None
    net:float|None=None

@lru_cache(maxsize=16)
def decisions(key,model='Radar'):
    p=folder(key,model)
    trades={t['id']:(i,t) for i,t in enumerate(desk.load(p)[1])}
    pending={}
    rows=[]
    for e in desk.audit(p,'events'):
        stage=e['stage']
        sig=compass.identity(e)
        if stage in ('PHASE_BLOCK','PHASE_PASS') or (stage=='ELIGIBLE' and e['module']=='12'):
            phase,route,*fields=e['details'].split() if stage!='ELIGIBLE' else ('NAS','NAS')
            data={k:float(v) for k,v in (field.split('=') for field in fields)}
            row=Decision(lab.stamp(e['now']),e['module'],'Long' if e['signal_side']=='1' else 'Short',
                         phase,stage!='PHASE_BLOCK',data)
            rows.append(row)
            pending[sig]=row
        elif stage=='FILL':
            row=pending.pop(sig)
            if not row.passed:raise ValueError('Gesperrtes Signal ausgeführt')
            i,t=trades.pop(e['details'])
            row.index,row.net=i,t['net']
    if trades:raise ValueError('Trades ohne Signal')
    return rows

def breakdown(key):
    rows=decisions(key)
    for name in NAMES:
        subset=[r for r in rows if r.phase==name]
        fills=[r.net for r in subset if r.net is not None]
        yield (NAMES[name],ROUTES[name],len(subset),sum(r.passed for r in subset),
               len(fills),sum(n>0 for n in fills),round(sum(fills),2))

@lru_cache(maxsize=32)
def result(key,model='Radar'):
    p=folder(key,model)
    stats,trades,months,paid,end=desk.load(p)
    r,dd,n,w,loss,cost,trim=compass.summary(p)
    if paid!=1500 or stats['leverage']!=20:raise ValueError('Anderes Konto')
    return r,dd,n,w,loss,round(end,2),cost,trim,end>=TARGET

def snapshot():
    # Keep the interactive overview fast. Individual signals always use MT5 files.
    import csv
    from decimal import Decimal
    out={}
    with (ROOT/'Jahre.csv').open(encoding='utf-8-sig',newline='') as f:
        rows=csv.reader(f,delimiter=';')
        next(rows)
        for start,end,model,paid,lev,r,dd,n,w,loss,cash,cost,trim,hit in rows:
            key=start[5:7]
            if tuple(map(str,YEARS[key]))!=(start,end) or paid!='1500' or lev!='1:20':
                raise ValueError('Ungültiger Jahresbericht')
            def number(s):return Decimal(s.replace(',','.'))
            out[key,model]=(number(r),float(number(dd)),int(n),int(w),int(loss),number(cash),float(number(cost)),float(number(trim)),hit=='Ja')
    return out

def export():
    import csv
    def write(name,header,rows):
        with (ROOT/name).open('w',encoding='utf-8-sig',newline='') as f:
            writer=csv.writer(f,delimiter=';')
            writer.writerow(header)
            for row in rows:writer.writerow([str(v).replace('.',',') if not isinstance(v,str) else v for v in row])
    runs=[]
    phases=[]
    for key,(a,b) in YEARS.items():
        for model in ((*MODELS,'Momentum20','Trail','Sichern') if key in CONTROLS else MODELS[:2]):
            *stats,hit=result(key,model)
            runs.append([a,b,model,1500,'1:20',*stats,'Ja' if hit else 'Nein'])
        for row in breakdown(key):phases.append([a,b,*row])
    write('Jahre.csv',['Von','Bis','Profil','Start EUR','Hebel','Rendite %','Max. Equity-DD %','Trades','Gewinner',
                       'Max. Verlustserie','Endsaldo EUR','Netto mit Zusatzkosten EUR','Netto ohne Top 2 EUR','Ziel erreicht'],runs)
    write('Phasen.csv',['Von','Bis','Phase','Strategie','Signale','Freigaben','Trades','Gewinner','Netto EUR'],phases)

    def paths():
        for key in CONTROLS:
            for model in ('Dynamik','Momentum20','Trail','Sichern'):
                for t in desk.load(folder(key,model))[1]:
                    moves=desk.excursions(t)
                    yield [*YEARS[key],model,t['entry'],t['exit'],desk.strategy(t['module']),t['side'],
                           t['price'],t['close'],t['net'],*([round(x,4) for x in moves] if moves else ['']*4)]
    write('Tradewege.csv',['Von','Bis','Profil','Entry','Exit','Modul','Richtung','Einstiegskurs','Ausstiegskurs','Netto EUR',
                            'Günstigste Bewegung','Ungünstigste Bewegung','Exit brutto','Abgabe vom Hoch'],paths())

if __name__=='__main__':
    run('Woche')
    for key in YEARS:
        run(key)
        run(key,'Dynamik')
    for key in (*CONTROLS,'Woche'):
        for model in (*MODELS[2:],'Momentum20','Trail','Sichern'):run(key,model)
    export()
    from . import heritage,phase_report
    heritage.export()
    phase_report.render()
    from . import exits
    exits.export()
