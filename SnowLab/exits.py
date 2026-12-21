"""Trace realized exit reasons. No look-ahead data enters the EA."""
from . import desk,phase
from collections import defaultdict, Counter
from functools import lru_cache
import csv

LABEL={'session':'Handelsschluss','timeout':'Zeitlimit','stagnation':'Stillstand','priority':'Vorrang',
       'adverse':'Gegensignal','retry':'Nachgeholter Exit'}

@lru_cache(maxsize=10)
def review(p):
    events=desk.audit(p,'events')
    tightened={e['details'] for e in events if e['stage']=='STOP_TIGHTENED'}
    requested=defaultdict(list)
    for e in events:
        if e['stage']=='CLOSE_REQUEST_DONE':
            requested[e['now'],e['module']].append(e['details'])
    closes={d['position_id']:d for d in desk.audit(p,'deals') if d['entry_type']=='1'}
    records=[]
    for i,t in enumerate(desk.load(p)[1]):
        d=closes[t['id']]
        if d['reason']=='4':
            why='SL nachgezogen' if t['id'] in tightened else 'SL ursprünglich'
        elif d['reason']=='5':why='Kursziel'
        elif d['reason']=='3':
            choices=requested[d['time'],d['module']]
            why=LABEL.get(choices[0],'EA sonstig') if len(choices)==1 else 'EA unklar'
        else:why='Sonstiger Exit'
        path=desk.excursions(t)
        records.append((i,t,why,path))
    return records

def summary(p):
    groups=defaultdict(list)
    for _,t,why,path in review(p):groups[why].append(t['net'])
    for why,values in sorted(groups.items(),key=lambda x:-len(x[1])):
        yield why,len(values),sum(v>0 for v in values),sum(v<0 for v in values),round(sum(values),2)

def export():
    def de(x):return str(round(x,4)).replace('.',',')
    with (phase.ROOT/'Ausstiege.csv').open('w',encoding='utf-8-sig',newline='') as f:
        out=csv.writer(f,delimiter=';')
        out.writerow(['Start','Profil','Entry','Exit','Modul','Richtung','SL bei Entry','Exitkurs','Grund','Netto EUR','Günstig','Ungünstig','Exit brutto','Abgabe'])
        for key in phase.YEARS:
            models=(*phase.MODELS,'Momentum20','Trail','Sichern','Ausbruch') if key in phase.CONTROLS else phase.MODELS[:2]
            for m in models:
                if m=='Ausbruch' and not phase.folder(key,m).exists():continue
                for i,t,why,path in review(phase.folder(key,m)):
                    out.writerow([phase.YEARS[key][0],m,t['entry'],t['exit'],desk.strategy(t['module']),t['side'],
                                  de(t['sl']),de(t['close']),why,de(t['net']),*([de(v) for v in path] if path else ['']*4)])
if __name__=='__main__':export()
