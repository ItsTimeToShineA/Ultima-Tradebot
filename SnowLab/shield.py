"""Frozen Confirm9 defensive variant, individual offline tester passes."""
from . import lab,ticks
from pathlib import Path
from datetime import date
import tempfile,shutil
ROOT=Path(__file__).parent/'Schutz'
WINDOWS={'Kontrolle':('2024-10-01','2024-12-30'),'Winter':('2025-01-02','2025-08-29'),'Sommer':('2025-06-02','2025-08-29'),'Referenz':lab.FULL}
LONG=('2025-01-02',lab.FULL[1])
QUARTERS={
    '2025-Q1':('2025-01-02','2025-03-31'),
    '2025-Q2':('2025-04-01','2025-06-30'),
    '2025-Q3':('2025-07-01','2025-09-30'),
    '2025-Q4':('2025-10-01','2025-12-31'),
    '2026-Q1':('2026-01-02','2026-03-31'),
    '2026-Q2':('2026-04-01','2026-06-30'),
    '2026-Q3':('2026-07-01','2026-09-30'),
}
def config():
    return dict(ticks.settings('Confirm9'),scale=.35,mask=8191 ^ (1<<4 | 1<<5))

def run(name,adaptive=False,selective=False,depth=False,capital=5000,rebuild=False):
    if rebuild:depth=True
    if depth:selective=True
    start,end=LONG if name=='Durchlauf' else (WINDOWS|QUARTERS)['Kontrolle' if name=='GoldBasis' else name]
    gold=name in ('Kontrolle','GoldBasis')
    cfg=ticks.settings('Confirm9') if name=='GoldBasis' else config()
    if adaptive or selective:cfg=dict(ticks.settings("Confirm9"),brake=True,selective=selective,depth=depth,rebuild=rebuild)
    if gold:cfg.update(mask=cfg['mask'] & ~4103,gold_usd=True)
    q=dict(start=start,end=end,capital=str(capital))
    lab.HOME.mkdir(exist_ok=True)
    folder=Path(tempfile.mkdtemp(prefix='shield-'+name+'-',dir=lab.HOME))
    print(folder,flush=True)
    tag=ticks.tester.run('WickPattern',capital,folder,date.fromisoformat(start),date.fromisoformat(end),**cfg)
    stats=ticks.analyse.analyse(folder,q,**cfg)
    report=(folder/(tag+'.htm')).read_text('utf16').lower()
    assert not any(v in report for v in ['kevin ','password=','login=','c:\\users'])
    dst=(ROOT.parent/"Aufbau" if rebuild else ROOT.parent/"Dynamik" if depth else ROOT.parent/"Selektiv" if selective else ROOT.parent/"Adaptiv" if adaptive else ROOT)/name
    if capital!=5000:dst=dst.parent/str(capital)/name
    if dst.exists():
        print('Neuer Lauf bleibt lokal',folder,flush=True)
        return folder
    dst.mkdir(parents=True,exist_ok=False)
    for f in folder.iterdir():
        if f.suffix in ('.csv','.png','.set','.ini','.htm','.txt'):shutil.copyfile(f,dst/f.name)
    print(name,stats['profit'],stats['equity_dd_pct'],stats['entry_locks'],flush=True)
if __name__=='__main__':
    import sys
    for name in sys.argv[1:]:
        if name not in ('--adaptive','--selective','--depth'):run(name,'--adaptive' in sys.argv,'--selective' in sys.argv,'--depth' in sys.argv)
