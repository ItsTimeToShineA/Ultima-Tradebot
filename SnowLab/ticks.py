"""V203 adapter. Reads only the report belonging to the current tester tag."""
import csv
import datetime as dt
from collections import defaultdict
from pathlib import Path
from .V203 import analyse, tester, vergleich, paare

PROFILES = {
    'K9': 'V203 MT5 · K9 korrigiert',
    'K7': 'V203 MT5 · K9 + K7 Short 7 %',
    'Retry': 'V203 MT5 · Schließung korrigiert',
    'Basis': 'V203 MT5 · R1 Diagnose',
}
def source(model):
    return 'R1' if model in ('K9','K7') else model

def sources(model):
    return [Path(__file__),Path(tester.__file__),*sorted((tester.HERE/source(model)).glob('*.mq*')),
            *sorted((tester.HERE/source(model)).glob('*.set'))]

def run(folder, query):
    model=query['model']
    tester.run(source(model),float(query['capital']),folder,
               dt.date.fromisoformat(query['start']),dt.date.fromisoformat(query['end']),model=='K7')
    collect(folder,query)

def collect(folder,query):
    from . import lab
    stats=analyse.analyse(folder,query)
    tag=(folder/'tag.txt').read_text().strip()
    groups=defaultdict(list)
    for row in lab.read(folder/f'SNOW5_R1_{tag}_deals.csv'):
        if row['position_id']!='0':
            groups[row['position_id']].append(row)
    trades=[]
    for group in groups.values():
        entry,exit=group[0],group[-1]
        if entry['entry_type']!='0' or exit['entry_type']!='1':
            raise ValueError('Unvollständige MT5-Position')
        net=sum(float(d[k]) for d in group for k in ('profit','commission','fee','swap'))
        trades.append(dict(entry=lab.stamp(entry['time']),exit=lab.stamp(exit['time']),
                           net=round(net,8),module=entry['module'],symbol=entry['symbol'],
                           lots=entry['volume'],reason=exit['reason'],side=entry['side']))
    trades.sort(key=lambda t:t['exit'])
    vergleich.compare(folder,query['start'],query['end'])
    pairs=paare.paired(folder)
    stats['matches']=len(pairs)
    stats['same_exit']=sum(row[9]==0 for row in pairs)
    stats['tag']=tag
    lab.write(folder/'trades.csv',trades,'entry exit net module symbol lots reason side'.split())
    lab.write(folder/'summary.csv',[stats],list(stats))

def diagnostics(folder,name):
    with (folder/(name+'.csv')).open(encoding='utf-8-sig',newline='') as f:
        return list(csv.reader(f,delimiter=';'))
