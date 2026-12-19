"""Attribute realized account growth to comparable groups of closed trades.

Log returns add across the sequence of closes, even when the account sizes
diverge. This is a retrospective decomposition, never input to an expert.
"""
import csv
import math
from collections import Counter
from . import lab, ticks


def growth(folder):
    stats = lab.read(folder / 'summary.csv')[0]
    if float(stats['initial_deposit']) != 5000:
        raise ValueError('Referenzvergleich setzt 5.000 EUR voraus')
    cpp = lab.read(tester_data / 'cpp203.csv')
    mt5 = lab.read(folder / 'trades.csv')
    def key(r, cpp):
        t = lab.stamp(r['entry']) if cpp else r['entry']
        d = int(r['side']) if cpp else (1 if r['side']=='0' else -1)
        return t[:16], r['symbol'], int(r['module']), d
    common = Counter(key(r, True) for r in cpp) & Counter(key(r, False) for r in mt5)
    if sum(common.values()) != int(stats['matches']):
        raise ValueError('Anzahl der Tradepaare stimmt nicht')
    def attribute(records, original):
        cash=5000.0
        count=Counter()
        contribution=Counter()
        shared=common.copy()
        for row in records:
            k=key(row,original)
            same=shared[k]>0
            if same:shared[k]-=1
            module='US100' if k[1]=='US100.pro' else 'K'+str(k[2])
            amount=float(row['pnl' if original else 'net'])
            count[module,same]+=1
            contribution[module,same]+=100*math.log1p(amount/cash)
            cash+=amount
        expected=517949.700512 if original else 5000+float(stats['profit'])
        if abs(cash-expected)>.01 or abs(sum(contribution.values())-100*math.log(cash/5000))>1e-6:
            raise ValueError('Wachstumsabgleich fehlgeschlagen')
        return count,contribution
    cn,cr=attribute(cpp,True)
    mn,mr=attribute(mt5,False)
    rows=[]
    for name in ['K'+str(i) for i in range(12)]+['US100']:
        for same in (True,False):
            k=name,same
            if cn[k]+mn[k]:
                rows.append([name,'gleich' if same else 'abweichend',cn[k],mn[k],round(cr[k],3),round(mr[k],3),round(mr[k]-cr[k],3)])
    with (folder/'Wachstum.csv').open('w',encoding='utf-8-sig',newline='') as fp:
        w=csv.writer(fp,delimiter=';')
        w.writerow(['Modul','Einstiege','Trades C++','Trades MT5','Log-% C++','Log-% MT5','Differenz'])
        w.writerows(rows)
    return rows

tester_data=lab.ROOT/'SnowLab/V203'
if __name__=='__main__':
    for model in ticks.PROFILES:
        folder=lab.ROOT/'SnowLab/archive'/model
        if not (folder/'summary.csv').exists():continue
        rows=growth(folder)
        print(model,'Gleiche / abweichende Einstiege, Differenz in Log-Prozent',
              [round(sum(r[-1] for r in rows if r[1]==s),2) for s in ('gleich','abweichend')])
