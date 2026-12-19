"""Separate MT5 small-account experiments. Never treat deposits as trading P&L."""
import csv
import datetime as dt
from decimal import Decimal
import re
import tempfile
from pathlib import Path
from . import lab, ticks
from .V203 import tester

ROOT = Path(__file__).parent / 'Kleinkonto'
PLAN = 268435456


def monthly_models():
    return [model for model in ['Fade',*ticks.K9_MODES]
            if (ROOT/'L100'/model/'Ergebnis.csv').is_file()]


def run(model='Close10', monthly=True, leverage=20):
    out = Path(tempfile.mkdtemp(prefix=f'small-{model}-{int(monthly)}-L{leverage}-',dir=lab.HOME))
    print(out,flush=True)
    cfg = ticks.settings(model)
    cfg['leverage'] = leverage
    if monthly:
        cfg['modules'] |= PLAN
    tester.run('WickPattern',100,out,*map(dt.date.fromisoformat,lab.FULL),**cfg)
    return analyse(out,model,monthly,leverage)


def require(ok, message):
    if not ok:
        raise ValueError(message)


def analyse(folder, model, monthly, leverage=20):
    tag = (folder/'tag.txt').read_text().strip()
    require(re.fullmatch('Mod[0-9a-f]{12}',tag),'Testkennung')
    ini = (folder/'test.ini').read_text('utf-16').splitlines()
    mask = ticks.ENTRIES[model] | (PLAN if monthly else 0)
    for line in ['Deposit=100.00','Model=4','Currency=EUR',f'Leverage=1:{leverage}','AuditTag='+tag,
                 'FromDate=2025.09.01','ToDate=2026.12.12','ExecutionMode=0',f'GateModules={mask}']:
        require(line in ini,line)
    report = (folder/(tag+'.htm')).read_text('utf-16')
    for item in ['100% echter Ticks','AuditTag='+tag+'</b>',f'GateModules={mask}</b>',f'<b>1:{leverage}</b>']:
        require(item in report,item)
    prefix = 'SNOW5_R1_'+tag
    stats = {r['metric']:Decimal(r['value']) for r in lab.read(folder/(prefix+'_summary.csv')) if r['module']=='-1'}
    mode=ticks.K9_MODES.get(model,0)
    require(stats.get('k9_mode',0)==mode,'K9-Modus')
    if mode:
        require(f'K9Mode={mode}' in ini and f'K9Mode={mode}</b>' in report,'K9-Profil')
    for k,v in dict(initial_deposit=100,leverage=leverage,risk_scale=1,gate_modules=mask,
                    monthly_payments=15 if monthly else 0).items():
        require(stats[k]==v,k)
    for key,date in zip(('first_observed_epoch','last_observed_epoch'),lab.FULL):
        require(lab.stamp(float(stats[key]))[:10]==date,key)
    months = [f'{2025+i//12}-{i%12+1:02}' for i in range(8,24)]
    flows = {m:[] for m in months}
    pnl = {m:Decimal(0) for m in months}
    closed = {m:[] for m in months}
    active = {}
    for d in lab.read(folder/(prefix+'_deals.csv')):
        m=lab.stamp(d['time'])[:7]
        value=sum(Decimal(d[k]) for k in ('profit','commission','fee','swap'))
        key=d['position_id']
        if key=='0':
            flows[m].append(value)
        else:
            pnl[m]+=value
            if d['entry_type']=='0':
                require(key not in active,'Doppelte Position')
                active[key]=value
            else:
                require(d['entry_type']=='1' and key in active,'Unklare Schließung')
                closed[m].append(active.pop(key)+value)
    require(not active,'Offene Positionen')
    capital=Decimal(0)
    balance=Decimal(0)
    wins=trades=0
    rows=[]
    for m in months:
        require(flows[m]==([100] if monthly or m==months[0] else []),'Einzahlung '+m)
        amount=sum(flows[m])
        capital+=amount
        balance+=amount+pnl[m]
        n=len(closed[m])
        pos=sum(x>0 for x in closed[m])
        trades+=n
        wins+=pos
        rows.append([m,amount,capital,round(pnl[m],2),round(balance,2),n,pos])
    require(trades==stats['total_trades'],'Tradezahl')
    require(abs(balance-stats['final_balance'])<Decimal('.01'),'Endsaldo')
    require(abs(balance-capital-stats['profit'])<Decimal('.01'),'Handelsergebnis')
    with (folder/'Monatsplan.csv').open('w',encoding='utf-8-sig',newline='') as fp:
        w=csv.writer(fp,delimiter=';')
        w.writerow(['Monat','Einzahlung','Eingezahlt','Handel netto','Saldo','Trades','Gewinner'])
        w.writerows(rows)
    events=lab.read(folder/(prefix+'_events.csv'))
    small=sum(r['stage'] in ('SKIP_SIZE_ZERO_OR_SPEC','SKIP_MIN_LOT') for r in events)
    summary=dict(profile=model,leverage=leverage,tag=tag,capital=capital,net=round(balance-capital,2),balance=round(balance,2),
                 trades=trades,wins=wins,dd=round(stats['equity_dd_pct'],2),skips=small,
                 locks=stats['entry_locks'],breaches=stats['postfill_unknown_or_breach'],
                 minlot=stats['gold_min_lot'],margin=round(stats['gold_margin_pct'],3))
    lab.write(folder/'Ergebnis.csv',[summary],list(summary))
    return summary


if __name__=='__main__':
    import argparse
    parser=argparse.ArgumentParser()
    parser.add_argument('model',choices=['Close10',*ticks.CLOSE_FLAGS,*ticks.K9_MODES],default='Close10',nargs='?')
    parser.add_argument('--einmalig',action='store_true')
    parser.add_argument('--leverage',type=int,choices=(20,100),default=20)
    args=parser.parse_args()
    print(run(args.model,not args.einmalig,args.leverage))
