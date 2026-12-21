"""Prospective MT5 evaluation. No order routing outside the historical tester."""
from datetime import date
import hashlib,json
from . import phase,desk,lab

ROOT=phase.ROOT/'Pruefung2027'
MODELS=('Dynamik','Momentum20')
PERIODS={'Q1':(date(2027,1,1),date(2027,3,31)),'Jahr':(date(2027,1,1),date(2027,12,31))}

def versions():
    base=desk.ROOT
    v=base/'V203'
    files=[base/(k+'.py') for k in ('phase','compass','ticks','robust','blind','desk','lab')]
    files.extend([v/'Momentum20.mqh',v/'tester.py',v/'analyse.py',*(v/'WickPattern').glob('*.mq5'),*(v/'R1').glob('*.mqh'),*(v/'R1').glob('*.set')])
    return {f.relative_to(base).as_posix():hashlib.sha256(f.read_bytes().replace(b'\r\n',b'\n')).hexdigest() for f in files}

def verify():
    if versions()!=json.loads((ROOT/'Stand.json').read_text('utf8')):
        raise RuntimeError('Abweichender Quellstand. Für diesen Vergleich die eingefrorene Git-Version verwenden.')

def run(period):
    verify()
    start,end=PERIODS[period]
    if date.today()<=end:raise ValueError('Der festgelegte Prüfzeitraum ist noch nicht abgeschlossen.')
    for model in MODELS:
        p=ROOT/period/model
        phase.execute(p,model,start,end)
        s,_,months,paid,cash=desk.load(p)
        first,last=[date.fromisoformat(lab.stamp(s[k+'_observed_epoch'])[:10]) for k in ('first','last')]
        if not (start<=first<=last<=end and (first-start).days<=4 and (end-last).days<=4
                and len(months)==end.month and s['leverage']==20 and paid==1500 and not s['monthly_payments']
                and s.get('momentum20',0)==int(model=='Momentum20')):
            raise ValueError('Prüfdaten unvollständig oder falscher Lauf')
        print(period,model,'Endsaldo EUR',cash,'Rendite %',lab.return_pct(cash-paid,paid),'Equity-DD %',s['equity_dd_pct'])

if __name__=='__main__':
    import argparse
    parser=argparse.ArgumentParser()
    parser.add_argument('period',choices=list(PERIODS))
    run(parser.parse_args().period)
