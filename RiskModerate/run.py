"""Run the original R12 RiskModerate EA strictly in the local MT5 tester."""
from pathlib import Path
import argparse, csv, datetime as dt, os, re, subprocess, sys, uuid, math

HERE=Path(__file__).resolve().parent
def read(p):
    data=p.read_bytes()
    return data.decode('utf-16' if data.startswith(b'\xff\xfe') else 'utf-8-sig')

def run(cap,out,start=dt.date(2025,12,1),end=dt.date(2026,10,31)):
    if start>end:raise ValueError('Ungültiger Zeitraum')
    if not math.isfinite(cap) or cap<=0:raise ValueError('Ungültiger Betrag')
    root=Path(os.environ['APPDATA'])/'MetaQuotes'/'Terminal'
    mt=Path(os.environ.get('ULTIMA_MT5',r'C:\Program Files\OANDA TMS MT5 Terminal'))
    paths=[p.parent for p in root.glob('*/origin.txt') if Path(read(p).strip('\0\r\n '))==mt]
    if len(paths)!=1: raise RuntimeError('MT5-Datenordner fehlt. OANDA TMS MT5 prüfen.')
    if b'terminal64.exe' in subprocess.check_output(['tasklist','/FI','IMAGENAME eq terminal64.exe'],creationflags=subprocess.CREATE_NO_WINDOW).lower():
        raise RuntimeError('MT5 ist geöffnet. Vor dem separaten Test bitte MT5 schließen.')
    tag='Mod'+uuid.uuid4().hex[:12]
    folder=paths[0]/'MQL5'/'Experts'/'UltimaLab'/tag
    folder.mkdir(parents=True)
    for p in HERE.glob('*.mq*'):
        (folder/p.name).write_bytes(p.read_bytes())
    ea='SNOW5_RiskModerate'
    si=subprocess.STARTUPINFO()
    si.dwFlags|=subprocess.STARTF_USESHOWWINDOW
    si.wShowWindow=0
    editor=mt/'metaeditor64.exe'
    src=folder/(ea+'.mq5')
    log=folder/'build.log'
    subprocess.run(f'"{editor}" /compile:"{src}" /log:"{log}"',startupinfo=si,check=False)
    if not (folder/(ea+'.ex5')).exists(): raise RuntimeError('Kompilierung fehlgeschlagen '+str(folder/'build.log'))
    opts=dict(re.findall(r'^input \w+ (\w+)="?([^";]+)"?;',read(HERE/(ea+'.mq5')),re.M))
    opts.update(line.strip().split('=',1) for line in read(HERE/'RiskModLong.set').splitlines() if '=' in line)
    opts['AuditTag']=tag
    cfg=folder/'test.ini'
    cfg.write_text(f"""[Experts]
Enabled=0
[Tester]
Expert=UltimaLab\\{tag}\\{ea}
Symbol=GOLD.pro
Period=M1
Model=4
ExecutionMode=0
Optimization=0
FromDate={start:%Y.%m.%d}
ToDate={end+dt.timedelta(days=1):%Y.%m.%d}
ForwardMode=0
Deposit={cap:.2f}
Currency=EUR
Leverage=1:20
UseLocal=1
UseRemote=0
UseCloud=0
Visual=0
ShutdownTerminal=1
[TesterInputs]
"""+''.join(f'{k}={v}\n' for k,v in opts.items()),encoding='utf-16')
    out.mkdir(exist_ok=True,parents=True)
    (out/'tag.txt').write_text(tag)
    print(tag,flush=True)
    subprocess.run(f'"{mt}\\terminal64.exe" /config:"{cfg}"' ,startupinfo=si,check=False)
    collect(tag,cap,out)

def collect(tag,cap,out,source=None):
    common=source or Path(os.environ['APPDATA'])/'MetaQuotes/Terminal/Common/Files'
    def data(kind):
        f=common/f'SNOW5_R12_{tag}_{kind}.csv'
        if not f.exists():raise RuntimeError('Kein MT5-Bericht. Tester-Journal prüfen.')
        with f.open(encoding='cp1252') as stream:return list(csv.DictReader(stream))
    stats={r['metric']:float(r['value']) for r in data('summary') if r['module']=='-1'}
    if not math.isclose(stats['initial_deposit'],cap,abs_tol=.005) or stats['module_mask']!=7679:raise ValueError('Unpassende MT5-Einstellungen')
    events=data('events')
    sizes=[r['details'].split('|') for r in events if r['stage']=='RISK_SIZE']
    stats['moderate_signals']=sum(float(x[2])>float(x[1]) for x in sizes)
    stats['minlot_rejects']=sum(r['stage']=='SKIP_MIN_LOT' for r in events)
    positions={};records=[]
    deals=data('deals')
    stats['booked_fees']=sum(float(r['commission'])+float(r['fee']) for r in deals)
    stats['booked_swap']=sum(float(r['swap']) for r in deals)
    for r in deals:
        if r['position_id']=='0':continue
        stamp=dt.datetime.fromtimestamp(int(r['time']),dt.timezone.utc).strftime('%Y-%m-%d %H:%M:%S')
        pos=positions.setdefault(r['position_id'],[stamp,0.])
        pos[1]+=sum(float(r[k]) for k in ('profit','commission','swap','fee'))
        if r['entry_type']=='1':
            records.append([pos[0],stamp,pos[1],r['module'],r['symbol'],r['volume']])
            del positions[r['position_id']]
    if positions or len(records)!=stats['total_trades'] or abs(sum(x[2] for x in records)-stats['profit'])>.02:
        raise ValueError('MT5-Abrechnung stimmt nicht mit Trades überein')
    with (out/'trades.csv').open('w',newline='') as f:
        w=csv.writer(f);w.writerow(['entry','exit','net','module','symbol','lots']);w.writerows(records)
    with (out/'summary.csv').open('w',newline='') as f:
        w=csv.writer(f);w.writerow(stats);w.writerow(stats.values())

if __name__=='__main__':
    p=argparse.ArgumentParser()
    p.add_argument('--capital',type=float,default=200)
    p.add_argument('--out',type=Path,required=True)
    p.add_argument('--start',type=dt.date.fromisoformat,default='2025-12-01')
    p.add_argument('--end',type=dt.date.fromisoformat,default='2026-10-31')
    a=p.parse_args()
    run(a.capital,a.out,a.start,a.end)
