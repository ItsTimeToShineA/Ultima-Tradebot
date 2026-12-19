"""V203 adapter. Reads only the report belonging to the current tester tag."""
import csv
import datetime as dt
from collections import defaultdict
from pathlib import Path
from .V203 import analyse, tester, vergleich, paare

PROFILES = {
    'Long9': 'V203 MT5 · KI K9 Long',
    'Confirm9': 'V203 MT5 · KI K9 Bestätigung',
    'Blend9': 'V203 MT5 · KI K9 Modellmix',
    'Wide9': 'V203 MT5 · KI K9 Spielraum',
    'Fade': 'V203 MT5 · K11 Trendprüfung',
    'Step': 'V203 MT5 · K7 zweite Stufe',
    'Stretch': 'V203 MT5 · Trendziel',
    'Turn': 'V203 MT5 · K4/K5 Gegentrend',
    'Swing': 'V203 MT5 · K4/K5 Sicherung',
    'Mirror': 'V203 MT5 · K10 beidseitig',
    'Half': 'V203 MT5 · Halbe Haltedauer',
    'Swift': 'V203 MT5 · K7 frühe Sicherung',
    'Dawn': 'V203 MT5 · K7 Frühhandel',
    'Reversal': 'V203 MT5 · K7 Gegenbewegung',
    'Guard': 'V203 MT5 · K7 Trendprüfung',
    'Close10': 'V203 MT5 · K10 Minutenschluss',
    'Close7': 'V203 MT5 · K7 Minutenschluss',
    'Early': 'V203 MT5 · Pro Sitzungsstart',
    'Window': 'V203 MT5 · Pro Spreadfenster',
    'OpenRisk': 'V203 MT5 · Pro offenes Risiko',
    'Cycle': 'V203 MT5 · Pro Kurs + Zeit',
    'Clock': 'V203 MT5 · Pro Minutenwechsel',
    'Anchor': 'V203 MT5 · Pro Signalabstand',
    'Pro': 'V203 MT5 · Rangfolge + Tickverlauf',
    'Combined': 'V203 MT5 · Referenz + Tickverlauf',
    'Precision': 'V203 MT5 · Rangfolge und K9',
    'Fusion': 'V203 MT5 · K7 + Referenzkurse',
    'Quotes': 'V203 MT5 · K7 + Tickverlauf',
    'Trend': 'V203 MT5 · K7 EMA-Abstand',
    'Levels': 'V203 MT5 · Referenzkurse',
    'Fresh': 'V203 MT5 · Wiedereinstieg + H1',
    'Second': 'V203 MT5 · Wiedereinstieg',
    'Entry': 'V203 MT5 · Einstieg kombiniert',
    'Spread': 'V203 MT5 · Spread K8/K9/K11',
    'Slot': 'V203 MT5 · Positionsregeln',
    'Session': 'V203 MT5 · K7 + K10 Sitzung',
    'Both': 'V203 MT5 · K7 + K10 Vorperiode',
    'Pattern': 'V203 MT5 · K10 Vorperiode',
    'Wick': 'V203 MT5 · K7 Vorperiode',
    'Broker': 'V203 MT5 · Broker 1:100',
    'Aligned': 'V203 MT5 · C++-Regeln 100 %',
    'Priority': 'V203 MT5 · Signalvorrang 100 %',
    'F100': 'V203 MT5 · Forschungsrisiko 100 %',
    'K9': 'V203 MT5 · K9 korrigiert',
    'K7': 'V203 MT5 · K9 + K7 Short 7 %',
    'Retry': 'V203 MT5 · Schließung korrigiert',
    'Basis': 'V203 MT5 · R1 Diagnose',
}
GATES = {'Wick':1, 'Pattern':2, 'Both':3, 'Session':7}

ENTRIES = {'Slot':15, 'Spread':23, 'Entry':31, 'Second':63, 'Fresh':127, 'Levels':191, 'Trend':319, 'Quotes':831, 'Fusion':447, 'Precision':1471, 'Combined':959, 'Pro':1983, 'Anchor':4031, 'Clock':6079, 'Cycle':8127, 'Window':10175, 'OpenRisk':18367, 'Early':38847}
CLOCK_FLAGS = {'Guard':65536, 'Close10':131072, 'Close7':262144, 'Reversal':524288, 'Dawn':1048576, 'Swift':2097152}
ENTRIES.update({model: ENTRIES['Clock'] | flags for model,flags in CLOCK_FLAGS.items()})

CLOSE_FLAGS = {'Swing':8388608, 'Mirror':4194304, 'Half':16777216, 'Turn':33554432, 'Stretch':67108864, 'Step':134217728, 'Fade':536870912}
ENTRIES.update({model: ENTRIES['Close10'] | flags for model,flags in CLOSE_FLAGS.items()})

K9_MODES = {'Wide9':1, 'Blend9':2, 'Confirm9':3, 'Long9':4}
ENTRIES.update({model: ENTRIES['Fade'] for model in K9_MODES})

def settings(model):
    if model not in PROFILES:
        raise ValueError('Unbekanntes MT5-Profil')
    if model in K9_MODES:
        return dict(settings("Fade"),k9mode=K9_MODES[model])
    if model in ENTRIES or model in GATES:
        return dict(scale=1.,mask=8191,gate=True,leverage=100,modules=(ENTRIES | GATES)[model])
    return dict(
        scale=1.0 if model in ('F100','Priority','Aligned','Broker') else .25,
        mask=8191,
        gate=model in ('K7','Aligned','Broker'),
        leverage=100 if model=='Broker' else 20,
    )

def source(model):
    if model in ENTRIES or model in GATES:return 'WickPattern'
    if model=='Broker':return 'Aligned'
    return 'R1' if model in ('K9','K7','F100') else model

def sources(model):
    shared=tester.HERE/'R1' if source(model) in ('Priority','Aligned','WickPattern') else tester.HERE/source(model)
    return [Path(__file__),Path(tester.__file__),*sorted(shared.glob('*.mqh')),*sorted((tester.HERE/source(model)).glob('*.mq5')),
            *sorted(shared.glob('*.set'))]

def run(folder, query):
    model=query['model']
    tester.run(source(model),float(query['capital']),folder,
               dt.date.fromisoformat(query['start']),dt.date.fromisoformat(query['end']),**settings(model))
    collect(folder,query)

def collect(folder,query):
    from . import lab
    stats=analyse.analyse(folder,query,**settings(query["model"]))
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

    from .entries import reconcile
    reconcile(folder)

def diagnostics(folder,name):
    with (folder/(name+'.csv')).open(encoding='utf-8-sig',newline='') as f:
        return list(csv.reader(f,delimiter=';'))
