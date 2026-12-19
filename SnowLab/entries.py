"""Post-test entry reconciliation. Never used by a trading signal."""
import csv
from collections import Counter
from . import lab, ticks


def reconcile(folder):
    cpp, mt = Counter(), Counter()
    for minute, symbol, module, side, n, m, _ in ticks.diagnostics(folder, 'Richtungsvergleich')[1:]:
        # C++ numbers modules per instrument, MT5 uses a global module ID.
        key = (minute, symbol, '12' if symbol=='US100.pro' and module=='0' else module, side)
        cpp[key] += int(n)
        mt[key] += int(m)
    reasons = {(r[0],r[2],r[1],r[3]):r[5] for r in ticks.diagnostics(folder,'Referenzdiagnose')[1:]
               if r[2]=='GOLD.pro'}
    paired = cpp & mt
    missing, extra = cpp-mt, mt-cpp
    stats = lab.read(folder/'summary.csv')[0]
    gold = sum(n for k,n in paired.items() if k[1]=='GOLD.pro')
    if gold != int(stats['matches']) or mt.total() != int(float(stats['total_trades'])):
        raise ValueError(f'Abgleich fehlgeschlagen in {folder.name}')
    rows = []
    for key in sorted(missing | extra):
        minute, symbol, module, side = key
        source = 'Nur C++' if missing[key] else 'Nur MT5'
        reason = reasons.get(key,'') if missing[key] else ''
        rows.append([minute,symbol,'K'+module,'Long' if side=='1' else 'Short',source,
                     missing[key]+extra[key],reason])
    with (folder/'Abweichungen.csv').open('w',encoding='utf-8-sig',newline='') as f:
        out = csv.writer(f,delimiter=';')
        out.writerow(['Minute','Symbol','Modul','Richtung','Einstieg','Anzahl','MT5-Status'])
        out.writerows(rows)
    if float(stats.get('second_fills',0))>0:
        second_entries(folder, stats)
    return paired.total(),missing.total(),extra.total()


def second_entries(folder, stats):
    reference = {(lab.stamp(r['entry'])[:16],r['module'],r['side'])
                 for r in lab.read(lab.ROOT/'SnowLab/V203/cpp203.csv') if r['leg']=='2'}
    events = lab.read(folder/f"SNOW5_R1_{stats['tag']}_events.csv")
    orders = [r for r in events if r['stage']=='SECOND_ENTRY']
    if len(orders)!=int(float(stats['second_fills'])):
        raise ValueError('Anzahl der Wiedereinstiege stimmt nicht')
    with (folder/'Wiedereinstiege.csv').open('w',encoding='utf-8-sig',newline='') as f:
        out = csv.writer(f,delimiter=';')
        out.writerow(['Minute','Modul','Richtung','Position','Budget EUR','Risiko EUR','Auch in C++'])
        for r in orders:
            k = lab.stamp(r['minute'])[:16],r['module'],r['signal_side']
            # SECOND_ENTRY records the remaining cap in the generic friction field.
            cap,risk = float(r['friction']),float(r['planned_risk_cash'])
            if not 0 < risk <= cap+1e-6:
                raise ValueError('Risikobudget beim Wiedereinstieg überschritten')
            out.writerow([k[0],'K'+k[1],'Long' if k[2]=='1' else 'Short',r['details'],
                          round(cap,4),round(risk,4),'Ja' if k in reference else 'Nein'])
