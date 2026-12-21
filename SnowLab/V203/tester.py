"""Run the SNOW5 V203 validation EA strictly in the local MT5 tester."""
from pathlib import Path
import shutil, json, argparse, csv, datetime as dt, os, re, subprocess, sys, uuid, math

HERE=Path(__file__).resolve().parent
def read(p):
    data=p.read_bytes()
    return data.decode('utf-16' if data.startswith(b'\xff\xfe') else 'utf-8-sig')

def terminal_open():
    return b'terminal64.exe' in subprocess.check_output(['tasklist','/FI','IMAGENAME eq terminal64.exe'],creationflags=subprocess.CREATE_NO_WINDOW).lower()

def run(profile,cap,out,start=dt.date(2025,12,1),end=dt.date(2026,10,31),gate=False,scale=.25,mask=8191,leverage=20,modules=0,k9mode=0,*,gold_usd=False,monthly=None,bars=False,brake=False,selective=False,depth=False,rebuild=False):
    if profile not in ('Basis','Retry','R1','Priority','Aligned','WickPattern'):raise ValueError('Profil')
    if rebuild and not depth:raise ValueError('Dynamik fehlt')
    if depth and not selective:raise ValueError('Selektive Bremse fehlt')
    if selective and not brake:raise ValueError('Risikoautomatik fehlt')
    if (brake or gold_usd or monthly is not None or bars) and profile!='WickPattern':raise ValueError('WickPattern erforderlich')
    if gold_usd and (mask & 4103 or monthly is not None or bars):raise ValueError('Nur Gold ohne Fremdsignale')
    if monthly is not None and (not math.isfinite(monthly) or monthly<=0 or round(monthly,2)!=monthly or not modules&268435456):
        raise ValueError('Ungültige Einzahlung')
    base=HERE/profile
    if start>end:raise ValueError('Ungültiger Zeitraum')
    if not math.isfinite(cap) or cap<=0:raise ValueError('Ungültiger Betrag')
    root=Path(os.environ['APPDATA'])/'MetaQuotes'/'Terminal'
    mt=Path(os.environ.get('ULTIMA_MT5',r'C:\Program Files\OANDA TMS MT5 Terminal'))
    paths=[p.parent for p in root.glob('*/origin.txt') if Path(read(p).strip('\0\r\n '))==mt]
    if len(paths)!=1 or not (mt/'terminal64.exe').exists():
        from tkinter.filedialog import askopenfilename
        picked=askopenfilename(title='OANDA MT5 terminal64.exe auswählen',filetypes=[('MT5','terminal64.exe')])
        if not picked or Path(picked).name.lower()!='terminal64.exe':raise RuntimeError('Kein MT5 ausgewählt')
        mt=Path(picked).parent
        paths=[p.parent for p in root.glob('*/origin.txt') if Path(read(p).strip('\0\r\n '))==mt]
    if len(paths)!=1: raise RuntimeError('MT5-Datenordner fehlt. OANDA TMS MT5 prüfen.')
    if terminal_open():
        raise RuntimeError('MT5 ist geöffnet. Vor dem separaten Test bitte MT5 schließen.')
    tag='Mod'+uuid.uuid4().hex[:12]
    folder=paths[0]/'MQL5'/'Experts'/'UltimaLab'/tag
    folder.mkdir(parents=True)
    shared=HERE/'R1' if profile in ('Priority','Aligned','WickPattern') else base
    for p in [*shared.glob('*.mqh'),*base.glob('*.mq5')]:
        (folder/p.name).write_bytes(p.read_bytes())
    ea=next(base.glob('*.mq5')).stem
    si=subprocess.STARTUPINFO()
    si.dwFlags|=subprocess.STARTF_USESHOWWINDOW
    si.wShowWindow=0
    editor=mt/'metaeditor64.exe'
    src=folder/(ea+'.mq5')
    if gold_usd or monthly is not None or bars:
        code=read(src).replace("\r\n","\n")
        def change(old,new):
            nonlocal code
            if code.count(old)!=1:raise ValueError('Tester-Vorlage geändert: '+old)
            code=code.replace(old,new)
        if gold_usd:
            change('ACCOUNT_CURRENCY)!="EUR"','ACCOUNT_CURRENCY)!="USD"')
            change('lots*c*price/fx.bid','lots*c*price')
            # USD profit and USD collateral have no currency conversion.
            fx_line,=[line for line in code.splitlines() if 'if(!SymbolInfoTick(EurUsdSymbol,fx)' in line]
            change(fx_line+'\n','')
        if monthly is not None:
            change('input int K9Mode','input double MonthlyEUR=100;\ninput int K9Mode')
            change('TesterDeposit(100.0)','TesterDeposit(MonthlyEUR)')
            change('paidCapital+=100.0;closedHigh+=100.0','paidCapital+=MonthlyEUR;closedHigh+=MonthlyEUR')
            change('peak+=100.0','peak+=MonthlyEUR')
            change('"100 EUR"','DoubleToString(MonthlyEUR,2)+" EUR"')
        if bars:
            code=read(HERE/'Bars.mq5')
        src.write_text(code,encoding='utf-8-sig')
    log=folder/'build.log'
    print('Kompiliere Expert im MetaEditor ...',flush=True)
    subprocess.run(f'"{editor}" /compile:"{src}" /log:"{log}"',startupinfo=si,check=False)
    if log.exists():shutil.copy2(log,out/log.name)
    if not (folder/(ea+'.ex5')).exists(): raise RuntimeError('Kompilierung fehlgeschlagen '+str(folder/'build.log'))
    opts=dict(re.findall(r'^input \w+ (\w+)="?([^";]+)"?;',read(base/(ea+'.mq5')),re.M))
    opts.update(line.strip().split('=',1) for line in read(next(shared.glob('*.set'))).splitlines() if '=' in line)
    opts.update(RiskScale=str(scale),EnabledModuleMask=str(mask))
    if bars:opts={}
    if monthly is not None:opts['MonthlyEUR']=f'{monthly:.2f}'
    if rebuild:opts['RebuildMode']='true'
    if depth:opts['DepthOnly']='true'
    if selective:opts['SelectiveBrake']='true'
    if brake:opts['RecoveryBrake']='true'
    if k9mode:opts['K9Mode']=str(k9mode)
    if modules:opts['GateModules']=str(modules)
    opts['AuditTag']=tag
    opts['ResearchCostGate']=str(gate).lower()
    preset=paths[0]/'MQL5/Profiles/Tester'
    preset.mkdir(exist_ok=True,parents=True)
    params=preset/(tag+'.set')
    params.write_text(''.join(f'{k}={v}\n' for k,v in opts.items()),encoding='utf-16')
    shutil.copy2(params,out/'inputs.set')
    cfg=folder/'test.ini'
    cfg.write_text(f"""[Experts]
Enabled=0
[Tester]
Expert=UltimaLab\\{tag}\\{ea}
ExpertParameters={tag}.set
Report={tag}.htm
ReplaceReport=0
Symbol=GOLD.pro
Period=M1
Model=4
ExecutionMode=0
Optimization=0
FromDate={start:%Y.%m.%d}
ToDate={end+dt.timedelta(days=1):%Y.%m.%d}
ForwardMode=0
Deposit={cap:.2f}
Currency={"USD" if gold_usd else "EUR"}
Leverage=1:{leverage}
UseLocal=1
UseRemote=0
UseCloud=0
Visual=0
ShutdownTerminal=1
[TesterInputs]
"""+''.join(f'{k}={v}\n' for k,v in opts.items()),encoding='utf-16')
    out.mkdir(exist_ok=True,parents=True)
    (out/'tag.txt').write_text(tag)
    shutil.copy2(cfg,out/'test.ini')
    print('Starte MT5 mit Modell 4. Kennung',tag,flush=True)
    print('Bitte bis zum automatischen Ende warten. Nach manuellem Stopp MT5 schließen.',flush=True)
    subprocess.run(f'"{mt}\\terminal64.exe" /config:"{cfg}"',startupinfo=si,check=False)
    for loc in (paths[0],mt):
        for report in loc.glob(tag+'*'):
            if report.suffix.lower() in ('.htm','.html','.png','.gif'):shutil.copy2(report,out/report.name)
    common=root/'Common'/'Files'
    for f in common.glob(f'SNOW5_R1_{tag}_*.csv'):shutil.copy2(f,out/f.name)
    return tag
