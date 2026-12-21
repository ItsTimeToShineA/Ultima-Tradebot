"""Exchange opens in the archived broker clock. Research only."""
from . import lab,desk,phase
import bisect,csv

VENUES={'Tokio':'XTKS','Hongkong':'XHKG','London':'XLON','New York':'XNYS'}

def openings():
    import exchange_calendars as xc
    for city,name in VENUES.items():
        calendar=xc.get_calendar(name)
        for t in calendar.schedule.loc['2025-01-01':'2026-11-30','open']:
            yield city,int(t.tz_convert('Europe/Warsaw').tz_localize(None).tz_localize('UTC').timestamp())

def export():
    times,bars=desk.candles('GOLD.pro')
    opens=list(openings())
    def save(name,fields,rows):
        with (phase.ROOT/name).open('w',encoding='utf-8-sig',newline='') as f:
            w=csv.writer(f,delimiter=';')
            w.writerow(fields)
            for row in rows:w.writerow([str(v).replace('.',',') if isinstance(v,float) else v for v in row])
    details=[]
    for city,t in opens:
        j=bisect.bisect_left(times,t)
        window=bars[j:j+12]
        if len(window)!=12 or window[0][0]!=t or window[-1][0]!=t+3300:continue
        hi=max(r[2] for r in window[:3])
        lo=min(r[3] for r in window[:3])
        signal=next((r for r in window[3:-1] if r[4]>hi or r[4]<lo),None)
        side=0 if not signal else 1 if signal[4]>hi else -1
        end=window[-1][4]
        held=int(side==1 and end>hi or side==-1 and end<lo)
        rg=100*(max(r[2] for r in window)-min(r[3] for r in window))/window[0][1]
        details.append((city,lab.stamp(t),hi,lo,side,lab.stamp(signal[0]+300) if side else '',held,round(rg,5)))
    save('Eroeffnungen.csv',['Börse','Brokerzeit','Hoch 15 min','Tief 15 min','Richtung','Erster Schluss außerhalb','Nach 1h außerhalb in gleicher Richtung','Spanne %'],details)
    summary=[]
    for city in VENUES:
        for period in ('2025','2026','Gesamt'):
            rows=[r for r in details if r[0]==city and (period=='Gesamt' or r[1].startswith(period))]
            signals=[r for r in rows if r[4]]
            summary.append((city,period,len(rows),len(signals),sum(r[6] for r in signals),round(100*sum(r[6] for r in signals)/len(signals),2),round(sum(r[7] for r in rows)/len(rows),3)))
    save('Handelszeiten.csv',['Börse','Zeitraum','Stunden','Ausbrüche','Gehalten','Gehalten %','Ø Spanne %'],summary)
    windows=[]
    for city in VENUES:
        active=sorted(t for c,t in opens if city==c)
        for key in phase.YEARS:
            trades=desk.load(phase.folder(key,'Dynamik'))[1]
            subset=[t for t in trades if t['symbol']=='GOLD.pro' and 0<=t['t']-active[bisect.bisect_right(active,t['t'])-1]<3600]
            windows.append((city,phase.YEARS[key][0],len(subset),sum(t['net']>0 for t in subset),round(sum(t['net'] for t in subset),2)))
    save('Sessiontrades.csv',['Börse','Start Dynamik','Trades','Gewinner','Netto EUR'],windows)
if __name__=='__main__':export()
