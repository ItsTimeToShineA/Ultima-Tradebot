"""Run the complete Ultima catalogue with EUR 1,500 in the offline tester."""
from . import lab,ticks,shield,desk,robust
from pathlib import Path
import tempfile,shutil,sys,json
from datetime import date
ROOT=desk.ROOT/'Start1500'
WEEK=robust.WINDOWS['Woche']

def path(key):
    if key in ('Radar','RadarPause','Kern','Momentum20','Trail','Sichern','Ausbruch'):
        from . import phase
        return phase.folder('Woche',key)
    if key in ('Kompass','Impuls'):
        from . import compass
        return compass.target('StartWoche',100,1 if key=='Kompass' else 2)
    if key in ('202','203'):return lab.DATA/'saved'/(key+'-job0_1764547200_1793491200-1-1500')
    if key in robust.MODELS:return robust.folder(key,'StartWoche')
    return ROOT/key

def generate(key):
    dst=path(key)
    if dst.exists():return
    lab.HOME.mkdir(exist_ok=True)
    p=Path(tempfile.mkdtemp(prefix='series-'+key+'-',dir=lab.HOME))
    print(key,p,flush=True)
    if key in ('Lab','12',*ticks.PROFILES):
        q=lab.key(key,1500,*(lab.DEFAULT if key=='Lab' else WEEK))
        (p/'request.json').write_text(json.dumps(q))
        lab.run(p)
        if key!='Lab':lab.validate(p,q)
    else:
        cfg=shield.config() if key=='Schutz' else dict(ticks.settings('Confirm9'),brake=True,selective=key!='Adaptiv',depth=key=='Aufbau',rebuild=key=='Aufbau')
        ticks.tester.run('WickPattern',1500,p,*map(date.fromisoformat,WEEK),**cfg)
        ticks.analyse.analyse(p,dict(start=WEEK[0],end=WEEK[1],capital='1500'),**cfg)
        desk.load(p)
    shutil.copytree(p,dst,ignore=shutil.ignore_patterns('*.log'))

if __name__=='__main__':
    if 'lab' in sys.argv:generate('Lab')
    else:
        for key in ['Confirm9','12','Schutz','Adaptiv','Selektiv','Aufbau',*ticks.PROFILES]:
            try:generate(key)
            except Exception as exc:
                print('FAILED',key,str(exc),flush=True)
                if ticks.tester.terminal_open():raise
