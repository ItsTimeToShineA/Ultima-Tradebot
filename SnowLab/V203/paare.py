from .analyse import base, read, stamp, Counter, csv
from statistics import median
def paired(fix):
    tag=(fix/'tag.txt').read_text().strip()
    ev=read(fix/f'SNOW5_R1_{tag}_events.csv')
    deals=read(fix/f'SNOW5_R1_{tag}_deals.csv')
    mt={(stamp(x['minute']),int(x['module']),int(x['signal_side'])):x for x in ev if x['stage']=='FILL'}
    assert len(mt)==sum(x['stage']=='FILL' for x in ev)
    lookup={x['position_id']:x for x in deals if x['entry_type']=='1'}
    pp=Counter()
    for x in deals:
        if x['position_id']!='0':pp[x['position_id']]+=sum(float(x[k]) for k in ('profit','swap','commission','fee'))
    rows=[]
    for x in read(base/'cpp203.csv'):
        k=stamp(x['entry']),int(x['module']),int(x['side'])
        if k not in mt or x["symbol"]!="GOLD.pro":continue
        y=mt[k];ex=lookup[y['details']]
        assert x['symbol']==ex['symbol']
        pid=y['details']
        rows.append([*k,x['symbol'],x['entry_px'],y['entry'],round(float(y['entry'])-float(x['entry_px']),6),stamp(x['exit']),stamp(ex['time']),int(ex['time'])//60-int(x['exit'])//60,float(x['pnl']),round(pp[pid],2),round(float(x['pnl'])/float(x['planned_risk']),4),round(pp[pid]/float(y['planned_risk_cash']),4),pid])
    with (fix/'Tradepaare.csv').open('w',encoding='utf-8-sig',newline='') as f:
        w=csv.writer(f,delimiter=';');w.writerow(['Einstieg','Modul','Richtung','Symbol','Kurs CPP','Kurs MT5','MT5 minus CPP','Ausstieg CPP','Ausstieg MT5','Differenz Minuten','Netto CPP','Netto MT5','R CPP','R MT5','Position MT5']);w.writerows(rows)
    if not rows:return rows
    print('Treffer',len(rows),'selbe Exitminute',sum(x[9]==0 for x in rows),'Median Kursabstand',median(abs(x[6]) for x in rows),'PNL MT5',sum(x[11] for x in rows),'unterschiedliches Vorzeichen',sum(x[10]*x[11]<0 for x in rows),'davon K7',sum(x[10]*x[11]<0 and x[1]==7 for x in rows))
    print('Mittel auf Risiko',sum(x[12] for x in rows)/len(rows),sum(x[13] for x in rows)/len(rows))
    return rows
