import csv
from pathlib import Path
def read(path):
    with path.open() as f:return list(csv.DictReader(f))
p=Path('Sensitivitaet')
trades=read(p/'full_trades_0_0.csv')
rows=[]
for r in read(p/'full_results_0_0.csv'):
    n=int(r['period'].split('_')[0][3:])
    a=[t for t in trades if t['period']==r['period']]
    assert len(a)==int(r['trades']) and abs(sum(float(t['pnl']) for t in a)+5000-float(r['end_equity']))<.01
    if n>=32:assert all(t['module']!='9' for t in a)
    rows.append([n,'25 %' if n&8 else '100 %','5 %' if n&16 else '7 %',['aktiv','nur Vorrang','aus'][n//32],r['end_equity'],r['return_pct'],r['dd_pct'],r['pf'],r['trades']])
assert len(rows)==12
with (p/'Vergleich.csv').open('w',encoding='utf-8-sig',newline='') as f:
    w=csv.writer(f,delimiter=';');w.writerow(['Job','Risikofaktor','K7 short Grenze','K9','Endsaldo','Rendite %','Max DD %','PF','Trades']);w.writerows(rows)
