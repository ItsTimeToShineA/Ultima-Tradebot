"""Frozen Confirm9 defensive variant, individual offline tester passes."""
from . import lab,ticks
from pathlib import Path
from datetime import date
import tempfile,shutil
ROOT=Path(__file__).parent/'Schutz'
WINDOWS={'Kontrolle':('2024-10-01','2024-12-30'),'Winter':('2025-01-02','2025-08-29'),'Sommer':('2025-06-02','2025-08-29'),'Referenz':lab.FULL}
def config():
    return dict(ticks.settings('Confirm9'),scale=.35,mask=8191 ^ (1<<4 | 1<<5))

def run(name):
    start,end=WINDOWS['Kontrolle' if name=='GoldBasis' else name]
    gold=name in ('Kontrolle','GoldBasis')
    cfg=ticks.settings('Confirm9') if name=='GoldBasis' else config()
    if gold:cfg.update(mask=cfg['mask'] & ~4103,gold_usd=True)
    q=dict(start=start,end=end,capital='5000')
    lab.HOME.mkdir(exist_ok=True)
    folder=Path(tempfile.mkdtemp(prefix='shield-'+name+'-',dir=lab.HOME))
    print(folder,flush=True)
    tag=ticks.tester.run('WickPattern',5000,folder,date.fromisoformat(start),date.fromisoformat(end),**cfg)
    stats=ticks.analyse.analyse(folder,q,**cfg)
    report=(folder/(tag+'.htm')).read_text('utf16').lower()
    assert not any(v in report for v in ['kevin ','password=','login=','c:\\users'])
    dst=ROOT/name
    if dst.exists():
        print('Neuer Lauf bleibt lokal',folder,flush=True)
        return folder
    dst.mkdir(parents=True,exist_ok=False)
    for f in folder.iterdir():
        if f.suffix in ('.csv','.png','.set','.ini','.htm','.txt'):shutil.copyfile(f,dst/f.name)
    print(name,stats['profit'],stats['equity_dd_pct'],stats['entry_locks'],flush=True)
if __name__=='__main__':
    import sys
    for name in sys.argv[1:]:run(name)
