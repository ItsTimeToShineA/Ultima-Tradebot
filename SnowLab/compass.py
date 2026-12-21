"""Evaluate the frozen Kompass entry filter in an isolated tester build."""
from . import lab,desk,robust,ticks
import runpy,shutil,tempfile
from pathlib import Path
from datetime import date

ROOT=desk.ROOT/'Kompass'
KEYS=('StartWoche','Start2025-Q1','Start2025-Q2','StartEUR25','StartSommer','StartDezember')

def build(tmp,impulse=False,*,phase=False,pause=False,core=False,momentum=False,trail=False,protect=False):
    source=ticks.tester.HERE
    shutil.copyfile(source/'tester.py',tmp/'tester.py')
    for sub in ('R1','WickPattern'):
        (tmp/sub).mkdir()
        for f in (source/sub).iterdir():
            if f.suffix in ('.mqh','.mq5','.set'):shutil.copyfile(f,tmp/sub/f.name)
    ea,=(tmp/'WickPattern').glob('*.mq5')
    code='const bool ImpulseOnly='+str(impulse).lower()+';\n'+ticks.tester.read(ea)
    if trail or protect:
        if phase or impulse or core or pause or momentum:raise ValueError('Eigenständiger Ausstiegstest')
        marker='      desired=RoundPrice(sym,desired,-d);'
        event='            AuditEvent(t,k,d,"STOP_TIGHTENED"'
        metric_anchor='   Metric("depth_only"'
        if any(code.count(k)!=1 for k in (marker,event,metric_anchor)):raise ValueError('EA geändert')
        code=code.replace(marker,(source/('Sichern.mqh' if protect else 'Trail.mqh')).read_text('utf-8-sig')+'\n'+marker)
        code=code.replace(event,'            if(trailApplied)AuditEvent(t,k,d,"ATR_TRAIL",IntegerToString((long)ticket),fillPrice,desired,nextTP);\n'+event)
        ea.write_text(code.replace(metric_anchor,'   Metric("atr_trail",-1,1);\n'+metric_anchor),'utf-8-sig')
        if protect:
            ea.write_text(ea.read_text('utf-8-sig').replace('"atr_trail"','"protect_early"').replace('"ATR_TRAIL"','"PROTECT_EARLY"'),'utf-8-sig')
        return runpy.run_path(str(tmp/'tester.py'))['run']
    if momentum:
        if phase or impulse or core or pause:raise ValueError('Eigenständiger Dynamik-Test')
        anchor='   double frac=RiskFrac(k,d,t,riskCost);'
        metric_anchor='   Metric("depth_only"'
        if code.count(anchor)!=1 or code.count(metric_anchor)!=1:raise ValueError('EA geändert')
        code=code.replace(anchor,anchor+'\n'+(source/'Momentum20.mqh').read_text('utf-8-sig'))
        ea.write_text(code.replace(metric_anchor,'   Metric("momentum20",-1,1);\n'+metric_anchor),'utf-8-sig')
        return runpy.run_path(str(tmp/'tester.py'))['run']
    marker='   AuditEvent(t,k,d,"ELIGIBLE"'
    if code.count(marker)!=1:raise ValueError('Unbekannte EA-Version')
    snippet='Phase.mqh' if phase else 'Kompass.mqh'
    body=(source/snippet).read_text('utf-8-sig')
    if pause:
        rule='allow=reversal && location<=0.33 && turn;'
        if not phase or body.count(rule)!=1:raise ValueError('Seitwärtsregel fehlt')
        body=body.replace(rule,'route="PAUSE";allow=false;')
    if core:
        marker_info='      string note=phase+'
        if not pause or body.count(marker_info)!=1:raise ValueError('Kern benötigt die Pausenregel')
        body=body.replace(marker_info,'      if(k==0||k==1||k==2||k==8){route="CORE";allow=true;}\n'+marker_info)
    code=code.replace(marker,body+'\n'+marker)
    marker='   Metric("depth_only"'
    if code.count(marker)!=1:raise ValueError('Kennzeichnung fehlt')
    metric='phase_router' if phase else 'kompass'
    value='3' if core else '2' if pause else 'ImpulseOnly?2:1'
    ea.write_text(code.replace(marker,f'   Metric("{metric}",-1,{value});\n'+marker),'utf-8-sig')
    return runpy.run_path(str(tmp/'tester.py'))['run']

def pair(key,leverage=100):
    if leverage==100:return robust.folder('Dynamik',key),ROOT/key
    if leverage==20:return tuple(ROOT/'L20'/m/key for m in ('Dynamik','Kompass'))
    raise ValueError(leverage)

def target(key,leverage,mode):
    if mode==2:return ROOT/'Impuls'/('L'+str(leverage))/key
    return pair(key,leverage)[mode]

def run(key,leverage=100,mode=1):
    if key not in KEYS:raise ValueError(key)
    dst=target(key,leverage,mode)
    if dst.exists():return
    start,end=robust.WINDOWS[key]
    cfg=dict(robust.settings('Dynamik'),leverage=leverage)
    lab.HOME.mkdir(exist_ok=True)
    p=Path(tempfile.mkdtemp(prefix='Kompass-',dir=lab.HOME))
    print(key,p,flush=True)
    with tempfile.TemporaryDirectory() as work:
        tester=build(Path(work),mode==2) if mode else ticks.tester.run
        tester('WickPattern',1500,p,date.fromisoformat(start),date.fromisoformat(end),**cfg)
    s=ticks.analyse.analyse(p,dict(start=start,end=end,capital='1500'),**cfg)
    if s.get('kompass',0)!=mode or s['quote_gaps'] or s['postfill_unknown_or_breach']:raise ValueError('Prüfung fehlgeschlagen')
    if tuple(lab.stamp(s[k+'_observed_epoch'])[:10] for k in ('first','last'))!=(start,end):raise ValueError('Zeitraum')
    desk.load(p)
    shutil.copytree(p,dst,ignore=shutil.ignore_patterns('*.log'))
    print(key,robust.metrics(dst),flush=True)

CHECKS=[(k,100) for k in ('StartEUR25','Start2025-Q1','Start2025-Q2','StartSommer','StartWoche','StartDezember')]+[('StartEUR25',20),('StartWoche',20)]
REASONS={'QUIET':'Kein Impuls','TREND':'Gegentrend','TURN':'Wende fehlt','LATE':'Zu spät','PASS':'Freigegeben'}

def identity(event):
    return tuple(event[k] for k in ('minute','module','signal_side','now'))

def decisions(base,experiment):
    """Match only the same timestamp, strategy and side to actual baseline fills."""
    from collections import Counter
    events=desk.audit(base,'events')
    trades={trade['id']:(i,trade) for i,trade in enumerate(desk.load(base)[1])}
    fills={identity(e):trades[e['details']] for e in events if e['stage']=='FILL'}
    decisions=[e for e in desk.audit(experiment,'events') if e['stage'].startswith('COMPASS_')]
    counts=Counter(map(identity,decisions))
    base_counts=Counter(identity(e) for e in events if e['stage']=='FILL')
    for e in decisions:
        key=identity(e)
        reason=e['stage'][8:]
        i,t=fills[key] if counts[key]==base_counts[key]==1 else (None,None)
        params=dict(part.split('=') for part in e['details'].split())
        yield (lab.stamp(e['now']),'K'+e['module'],'Long' if e['signal_side']=='1' else 'Short',
               reason,int(params['grade']),int(params['turn']),float(params['stretch']),i,t['net'] if t else None)

def summary(p):
    ret,dd,n,*_=robust.metrics(p)
    trades=desk.load(p)[1]
    losses=desk.streaks(t['net'] for t in trades)[1]
    net=[t['net'] for t in trades]
    winners=sorted((x for x in net if x>0),reverse=True)
    without_two=round(sum(net)-sum(winners[:2]),2)
    return [ret,round(dd,2),n,len(winners),losses,round(robust.stress(p)[4],2),without_two]

def models(key,lev):
    for mode,name in enumerate(('Dynamik','Kompass','Impuls')):
        yield name,target(key,lev,mode)

def rolling(lev):
    # Four consecutive trading weeks, same account history including idle weeks.
    histories=[robust.weeks(p) for name,p in models('StartEUR25',lev)]
    dates=[d for d,*_ in histories[0]]
    if any([d for d,*_ in rows]!=dates for rows in histories[1:]):
        raise ValueError('Abweichende Wochen')
    for i in range(len(dates)-3):
        start=dates[i]
        end=date.fromisoformat(dates[i+3]).toordinal()+4
        gains=[100*sum(r[2] for r in rows[i:i+4])/rows[i][1] for rows in histories]
        yield start,date.fromordinal(end).isoformat(),*gains

def export():
    import csv
    with (ROOT/'Vergleich.csv').open('w',encoding='utf-8-sig',newline='') as f:
        writer=csv.writer(f,delimiter=';')
        writer.writerow(['Von','Bis','Hebel','Profil','Rendite %','Max. DD %','Trades','Gewinner','Verlustserie','Netto nach +2% R in EUR','Netto ohne zwei größte Gewinne EUR'])
        for key,lev in CHECKS:
            for model,p in models(key,lev):
                writer.writerow([*robust.WINDOWS[key],f'1:{lev}',model,*[str(x).replace('.',',') for x in summary(p)]])

    with (ROOT/'VierWochen.csv').open('w',encoding='utf-8-sig',newline='') as f:
        writer=csv.writer(f,delimiter=';')
        writer.writerow(['Von','Bis','Hebel','Dynamik %','Kompass %','Impuls %'])
        for lev in (100,20):
            for start,end,*gains in rolling(lev):
                writer.writerow([start,end,f'1:{lev}',*[f'{x:.4f}'.replace('.',',') for x in gains]])

if __name__=='__main__':
    for key in KEYS:run(key)
    for key,lev in CHECKS:
        if lev==20:
            run(key,20,0)
            run(key,20)
        run(key,lev,2)
    export()
