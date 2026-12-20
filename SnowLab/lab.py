"""Private, local test history and C++ runner. All dates in broker wall time."""
import csv, datetime as dt, json, os, sys, subprocess, hashlib, shutil, tempfile
from pathlib import Path
from decimal import Decimal, ROUND_HALF_UP
from SnowLab.driver import generate,WAVE
from SnowLab import ticks

ROOT=Path(__file__).resolve().parents[1]
PROJECT=ROOT
DATA=ROOT/'SnowData'
HOME=ROOT/'Backtests'
DEFAULT=('2025-12-01','2026-10-31')
FULL=('2025-09-01','2026-12-11')
RULES=['Original','K7 bis 10 %','K7 bis 15 %','K8–11 bis 15 %','K7 10 % + K8–11 15 %','Kombi + DD-Bremse','DD-Bremse']
def return_pct(net, start=5000):
    # Reconcile float sums at account precision before rounding the percentage.
    cents=Decimal('0.01')
    gain=Decimal(str(net)).quantize(cents,rounding=ROUND_HALF_UP)
    initial=Decimal(str(start)).quantize(cents,rounding=ROUND_HALF_UP)
    return (gain*100/initial).quantize(cents,rounding=ROUND_HALF_UP)

def epoch(day):
    return (dt.date.fromisoformat(day)-dt.date(1970,1,1)).days*86400
def stamp(n):
    return dt.datetime.fromtimestamp(int(n),dt.timezone.utc).strftime('%Y-%m-%d %H:%M:%S')
def read(p):
    with p.open(encoding='utf-8-sig',newline='') as f:return list(csv.DictReader(f))
def write(p,rows,cols):
    with p.open('w',encoding='utf8',newline='') as f:
        w=csv.DictWriter(f,fieldnames=cols);w.writeheader();w.writerows(rows)
def key(model,cap,start,end,k=1,r=0):
    if model not in ('Lab','12','202','203',*ticks.PROFILES):raise ValueError('Unbekanntes Profil')
    c=Decimal(str(cap).strip().replace(',','.'))
    if not c.is_finite() or c<=0 or c!=c.quantize(Decimal('.01')):raise ValueError('Positiven Eurobetrag mit höchstens zwei Nachkommastellen eingeben')
    if epoch(start)>epoch(end):raise ValueError('Start liegt nach dem Ende')
    if model in ticks.PROFILES:
        if start<'2025-01-02' or end>dt.date.today().isoformat():raise ValueError('MT5-Zeitraum ab 02.01.2025 bis heute wählen')
    elif model in ('202','203'):
        if start<FULL[0] or end>FULL[1]:raise ValueError('C++ verfügbar vom 01.09.2025 bis 11.12.2026')
        if k not in (1,2,3,5) or r not in range(len(RULES)):raise ValueError('Ungültiges Profil')
    elif model=='Lab' and (start,end)!=DEFAULT:raise ValueError('BotLab hat feste Walk-Forward-Fenster')
    return dict(model=model,capital=f'{c:.2f}',start=start,end=end,cost=k,rule=r)
def signature(model):
    h=hashlib.sha256()
    if model in ticks.PROFILES:
        paths=ticks.sources(model)
    elif model=='12':
        paths=sorted(p for p in (ROOT/'RiskModerate').glob('*') if p.suffix in ('.mq5','.mqh','.set','.py'))
    elif model=='Lab':
        paths=[PROJECT/'BotLab/run.py',PROJECT/'GoldWF/run.py']
    else:paths=[ROOT/'SnowLab/driver.py',DATA/'manifest.txt']
    for p in paths:
        if p.exists():h.update(p.read_bytes().replace(b'\r\n',b'\n'))
    return h.hexdigest()
def save(p,q,source):
    tmp=p/'meta.tmp'
    tmp.write_text(json.dumps(dict(query=q,source=source,version=signature(q['model']))),encoding='utf8')
    tmp.replace(p/'meta.json')
def validate(p,q):
    a=read(p/'summary.csv')[0]; t=read(p/'trades.csv')
    if q['model']=='12':
        for field in ('first_observed_epoch','last_observed_epoch'):
            if field in a and not q['start']<=stamp(float(a[field]))[:10]<=q['end']:
                raise ValueError('MT5-Bericht liegt außerhalb des gewählten Zeitraums')
    if not all(Decimal(a[k]).is_finite() for k in ('initial_deposit','profit','equity_dd_pct','total_trades')) or any(not Decimal(x['net']).is_finite() for x in t):raise ValueError('Ungültige Kennzahlen')
    if (Decimal(a['initial_deposit'])!=Decimal(q['capital']) or len(t)!=float(a['total_trades'])
        or abs(sum(float(x['net']) for x in t)-float(a['profit']))>.02
        or any(not q['start']<=x['entry'][:10]<=x['exit'][:10]<=q['end'] for x in t)):
        raise ValueError('Unvollständige Abrechnung oder abweichender Zeitraum')
    return a,t
def history(model):
    folders=[ROOT/'SnowLab/Start1500'/model,*HOME.glob('run-*')]
    if model in ('202','203'):folders.extend((DATA/'saved').glob(model+'-*'))
    if model in ticks.PROFILES:folders.append(ROOT/'SnowLab/archive'/model)
    if model in ('Fade','Confirm9'):folders.extend((ROOT/'SnowLab/Zeitraeume'/model).glob('*'))
    if model=='Close10':folders.append(ROOT/'SnowLab/Kleinkonto/L100/Einmalig')
    if model in ('12','Lab'):
        base=ROOT/'RiskModerate' if model=='12' else PROJECT/'BotLab'
        if model=='12' and PROJECT!=ROOT:folders+=[p for p in (PROJECT/'RiskModerate/local').glob('gui-*') if not (base/'local'/p.name).exists()]
        folders+=[*sorted((base/'local').glob('gui-*')),base/'reference']
        if model=='12':folders.append(base/'archive')
    hits=[]
    version=signature(model)
    for p in folders:
        try:
            if not (p/'summary.csv').is_file():continue
            if (p/'meta.json').is_file():
                meta=json.loads((p/'meta.json').read_text(encoding='utf8'))
                q=meta['query']
                if q['model']!=model:continue
                source=meta['source']
                if meta['version']!=version:source='Älterer Stand'
            elif p.parent==HOME or p.parent==DATA/'saved' or model in ticks.PROFILES:continue
            else:
                source='Altbestand'
                if model=='12':
                    q=key(model,read(p/'summary.csv')[0]['initial_deposit'],*(FULL if p.name=='archive' else DEFAULT))
                else:q=key(model,read(p/'folds.csv')[0]['start'],*DEFAULT)
            if model!='Lab':
                if not (p/'trades.csv').is_file():continue
                if p.parent!=DATA/'saved':validate(p,q)
            elif not all((p/x).exists() for x in ('training.csv','trades.csv','folds.csv')):continue
            hits.append(((p/'summary.csv').stat().st_mtime,p,q,source))
        except (OSError,ValueError,KeyError,IndexError,ArithmeticError,TypeError,csv.Error):continue
    return sorted(hits,reverse=True,key=lambda x:x[0])
def convert(p,a,items,q,source):
    p.mkdir(parents=True,exist_ok=True)
    stats=dict(initial_deposit=a['start_equity'],profit=float(a['end_equity'])-float(a['start_equity']),
               total_trades=a['trades'],equity_dd_pct=a['dd_pct'],profit_factor=a['pf'],halt=a['halt'])
    rows=[dict(entry=stamp(t['entry']),exit=stamp(t['exit']),net=t['pnl'],module=t['module'],symbol=t['symbol'],lots=t['qty'],reason=t['reason']) for t in items]
    write(p/'trades.csv',rows,'entry exit net module symbol lots reason'.split())
    write(p/'summary.csv',[stats],list(stats));validate(p,q);save(p,q,source)
def cpp(p,q):
    manifest=DATA/'manifest.txt'
    if not manifest.exists():raise ValueError('SnowData aus dem Datenpaket in Ultima-Tradebot entpacken')
    for line in manifest.read_text().splitlines():
        sha,name=line.split('  ',1)
        if hashlib.sha256((DATA/name).read_bytes()).hexdigest()!=sha:raise ValueError('Prüfsumme falsch für '+name)
    src=generate(DATA)
    headers='algorithm array bitset cassert cerrno cfloat climits cmath cstdint cstdio cstdlib cstring ctime deque fstream functional iomanip iostream limits map numeric queue random set sstream stdexcept string tuple unordered_map unordered_set utility vector chrono'
    src=src.replace('#include <bits/stdc++.h>',chr(10).join('#include <'+x+'>' for x in headers.split()))
    exe=HOME/(hashlib.sha256(src.encode()).hexdigest()[:20]+('.exe' if os.name=='nt' else '.bin'))
    if not exe.exists():
        compiler=['g++'] if shutil.which('g++') else ['zig','c++']
        if not shutil.which(compiler[0]):
            import importlib.util
            if not importlib.util.find_spec('ziglang'):raise ValueError('Für neue Tests g++ oder Zig installieren, z. B. py -3.13 -m pip install ziglang==0.13.0')
            compiler=[sys.executable,'-m','ziglang','c++']
        tmp=p/'driver.cpp';tmp.write_text(src,encoding='utf8')
        subprocess.run([*compiler,'-std=c++17','-O2',tmp.name,'-o',exe.name],cwd=p,check=True)
        (p/exe.name).replace(exe)
    job=f"{q['model']} {q['cost']} {q['rule']} {epoch(q['start'])} {epoch(q['end'])+86400} {q['capital']}"
    env=dict(os.environ,SNOW_OUT=os.path.relpath(p,DATA).replace(os.sep,'/'),SNOW_JOBS=job,P77B_STAGE='1',P76_SHOCK='0',PHASE65_STRESS='0',PHASE65_VARIANTS='1')
    subprocess.run([str(exe),'Phase59/extended'],env=env,cwd=DATA,check=True)
    a,=read(p/'full_results_0_0.csv')
    convert(p,a,read(p/'full_trades_0_0.csv'),q,'C++')
def run(p):
    q=json.loads((p/'request.json').read_text())
    m=q['model']
    if key(m,q['capital'],q['start'],q['end'],q['cost'],q['rule'])!=q:raise ValueError('Ungültiger Testauftrag')
    if m in ticks.PROFILES:
        ticks.run(p,q)
        validate(p,q)
        save(p,q,'MT5-Ticks')
        return
    if m in ('202','203'):cpp(p,q);return
    args=[sys.executable,str(ROOT/'RiskModerate/run.py' if m=='12' else PROJECT/'BotLab/run.py'),'--capital',q['capital'],'--out',str(p)]
    if m=='12':args+=['--start',q['start'],'--end',q['end']]
    subprocess.run(args,cwd=ROOT if m=="12" else PROJECT,check=True)
    if m=='12':validate(p,q)
    elif len(read(p/'folds.csv'))!=110:raise ValueError('Unvollständiger BotLab-Test')
    save(p,q,'MT5' if m=='12' else 'BotLab')
if __name__=='__main__':run(Path(sys.argv[1]))
