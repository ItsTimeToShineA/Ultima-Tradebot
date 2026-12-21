"""Breakout research variant. Isolated tester only."""
from pathlib import Path
import tempfile,shutil,csv,bisect
from . import compass,phase,ticks,lab,desk,robust

def build(tmp):
    test=compass.build(tmp)
    ea,=(tmp/'WickPattern').glob('*.mq5')
    code=ticks.tester.read(ticks.tester.HERE/'WickPattern'/ea.name)
    def insert(marker,body):
        nonlocal code
        if code.count(marker)!=1:raise ValueError(marker)
        code=code.replace(marker,body+'\n'+marker)
    insert('            SecondEntry(sig,t);',(ticks.tester.HERE/'Break.mqh').read_text('utf-8-sig'))
    insert('   Metric("depth_only"','   Metric("breakout20",-1,1);')
    insert('      desired=RoundPrice(sym,desired,-d);',"""
      // Ratchet after a completed minute. No target increase without a tighter stop.
      bool runner=false;
      if((k==2||k==0)&&context&&ctx==2&&lastExit>0&&d*(lastExit-fillPrice)>=0.8*d*(tp-fillPrice))
      {
         double lockedPrice=RoundPrice(sym,fillPrice+0.6*(tp-fillPrice),-d);
         double further=RoundPrice(sym,tp+d*r,d);
         if(d*(lockedPrice-desired)>0&&d*(further-nextTP)>0&&StopValid(sym,d,lockedPrice,further,q,true))
         {desired=lockedPrice;nextTP=further;runner=true;}
      }""")
    insert('            AuditEvent(t,k,d,"STOP_TIGHTENED"','            if(runner)AuditEvent(t,k,d,"BREAK_RUN",IntegerToString((long)ticket),fillPrice,desired,nextTP);')
    ea.write_text(code,encoding='utf-8-sig')
    return test

def run(key):
    dst=phase.folder(key,'Ausbruch')
    if dst.exists():return
    start,end=phase.WINDOWS[key]
    p=Path(tempfile.mkdtemp(prefix='Ausbruch-',dir=lab.HOME))
    print('START',key,p,flush=True)
    cfg=dict(robust.settings('Dynamik'),leverage=20)
    with tempfile.TemporaryDirectory() as work:
        build(Path(work))('WickPattern',1500,p,start,end,**cfg)
    s=ticks.analyse.analyse(p,dict(start=start.isoformat(),end=end.isoformat(),capital='1500'),**cfg)
    if s.get('breakout20')!=1 or s['quote_gaps'] or s['postfill_unknown_or_breach']:raise ValueError('Ausbruch prüfen')
    desk.load(p)
    shutil.copytree(p,dst,ignore=shutil.ignore_patterns('*.log'))
    print('DONE Ausbruch',key,s['profit'],s['equity_dd_pct'],flush=True)

def events(key):
    p=phase.folder(key,'Ausbruch')
    log=desk.audit(p,'events')
    signals={compass.identity(e) for e in log if e['stage']=='BREAK_NEW'}
    trades={t['id']:(i,t) for i,t in enumerate(desk.load(p)[1])}
    fills={compass.identity(e):trades[e['details']] for e in log if e['stage']=='FILL'}
    times,bars=desk.candles('GOLD.pro')
    cutoff=int(desk.load(p)[0]['last_observed_epoch'])
    for e in log:
        if e['stage'] not in ('BREAK_OK','BREAK_REJECT'):continue
        d=int(e['signal_side'])
        uid=compass.identity(e)
        t=int(e['minute'])
        data=dict(z.split('=') for z in e['details'].split())
        level=float(data['level'])
        price=float(e['entry'])
        atr=float(data['atr'])
        j=bisect.bisect_left(times,t)
        window=bars[j:j+12]
        hit=back=None
        if t+3600<=cutoff and len(window)==12 and window[0][0]==t and window[-1][0]==t+3300:
            hit=int(any(d*((r[2] if d==1 else r[3])-price)>=atr for r in window))
            back=int(d*(window[-1][4]-level)<=0)
        idx,trade=fills.get(uid,(None,None)) if uid in signals else (None,None)
        yield (lab.stamp(t),'Long' if d==1 else 'Short',level,price,
               *[int(data[k]) for k in ('close','surge','strong','trend')],
               int(uid in signals),hit,back,idx,trade['net'] if trade else None)

def export():
    with (phase.ROOT/'Ausbrueche.csv').open('w',encoding='utf-8-sig',newline='') as f:
        out=csv.writer(f,delimiter=';')
        out.writerow(['Test ab','Brokerzeit','Richtung','Marke','Schluss','Außerhalb','1,5 ATR','Schluss am Rand','H1','Zusatzsignal','+1 ATR in 60 min','Nach 60 min zurück','Trade-Index','Netto EUR'])
        for key in phase.CONTROLS:
            for row in events(key):
                out.writerow([phase.YEARS[key][0],*['' if x is None else str(x).replace('.',',') for x in row]])

if __name__=='__main__':
    for key in ('Woche',*phase.CONTROLS):run(key)
    export()
