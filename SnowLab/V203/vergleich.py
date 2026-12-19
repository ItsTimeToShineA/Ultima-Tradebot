from .analyse import base, read, stamp, Counter, defaultdict, csv
def compare(folder,start,end):
    tag=(folder/'tag.txt').read_text().strip()
    ev=read(folder/f'SNOW5_R1_{tag}_events.csv')
    groups=defaultdict(list)
    for r in ev:
        groups[stamp(r['minute']),int(r['module']),int(r['signal_side'])].append(r)
    bymod=defaultdict(Counter)
    details=[]
    for r in read(base/'Richtung.csv'):
        if not start<=r['entry'][:10]<=end:continue
        k=int(r['module']); t=r['entry'][:16];d=int(r['side'])
        items=groups[t,k,d] if r['symbol']=='GOLD.pro' else []
        a=next((x for x in items if x['stage']=='FILL' or x['stage'].startswith('SKIP_')),None)
        why=a['stage'] if a else 'OHNE_SIGNAL'
        bymod[k][why]+=1
        details.append([t,k,r['symbol'],d,r['price'],why,a['entry'] if a and why=='FILL' else '',a['friction'] if a and float(a['friction'])>0 else ''])
    with (folder/'Referenzdiagnose.csv').open('w',encoding='utf-8-sig',newline='') as f:
        w=csv.writer(f,delimiter=';');w.writerow(['Minute','Modul','Symbol','Richtung','C++ Kurs','MT5 Status','MT5 Kurs','Reibung falls erfasst']);w.writerows(details)
    print(sum(bymod.values(),Counter()))
    print(bymod[7],bymod[9])
    return bymod
