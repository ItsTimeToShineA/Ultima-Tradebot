"""Run independent-account MT5 windows with the frozen Fade and Confirm9 profiles."""
from pathlib import Path
import tempfile
from . import lab, ticks

ROOT = Path(__file__).parent / 'Zeitraeume'
WINDOWS = {
    'Vorperiode': ('2025-01-02','2025-08-29'),
    'Sommer2025': ('2025-06-02','2025-08-29'),
    'Verschoben': ('2025-01-02','2026-04-13'),
    'Halbjahr1': ('2026-01-01','2026-06-30'),
    'Halbjahr2': ('2026-07-01','2026-12-11'),
    'Nachperiode': ('2026-12-14','2026-12-15'),
}


PROFILES = ('Fade','Confirm9')


def windows(model):
    # Before 2026 both profiles have no K9 model. Run this control only once.
    return {k:v for k,v in WINDOWS.items() if v[1]>='2026-01-01' or model=='Fade'}


def run(name,model='Fade'):
    if ticks.tester.terminal_open():
        raise RuntimeError('MT5 ist geöffnet. Keine zweite Instanz starten.')
    q=lab.key(model,5000,*windows(model)[name])
    p=Path(tempfile.mkdtemp(prefix='run-'+model+'Period-'+name+'-',dir=lab.HOME))
    (p/'request.json').write_text(lab.json.dumps(q))
    print(p,flush=True)
    lab.run(p)
    return p


def results(model='Fade'):
    rows=[]
    for name,dates in [('Referenz',lab.FULL),*windows(model).items()]:
        p=ROOT.parent/'archive'/model if name=='Referenz' else ROOT/model/name
        q=lab.key(model,5000,*dates)
        stats,trades=lab.validate(p,q)
        start,end=[lab.stamp(float(stats[k+'_observed_epoch']))[:10] for k in ('first','last')]
        rows.append((name,start,end,float(stats['profit'])+5000,lab.return_pct(stats['profit']),
                     float(stats['equity_dd_pct']),len(trades),sum(float(t['net'])>0 for t in trades),
                     sum(t['module']=='9' for t in trades),int(float(stats['entry_locks']))))
    return rows


if __name__=='__main__':
    import argparse
    parser=argparse.ArgumentParser()
    parser.add_argument('window',choices=list(WINDOWS))
    parser.add_argument('--model',choices=PROFILES,default='Fade')
    args=parser.parse_args()
    run(args.window,args.model)
