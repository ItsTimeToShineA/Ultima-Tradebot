from pathlib import Path
import csv,datetime as dt,hashlib,math,sys,re
from collections import Counter,defaultdict
base=Path(__file__).resolve().parent
def read(p):
    with p.open(encoding='utf-8-sig',errors='replace',newline='') as f:return list(csv.DictReader(f))
def stamp(x):return dt.datetime.fromtimestamp(int(float(x)),dt.timezone.utc).strftime('%Y-%m-%d %H:%M')
def check(ok,msg):
    if not ok:raise ValueError(msg)
def analyse(out,q,scale=.25,mask=8191,gate=False,leverage=20,modules=0,k9mode=0,gold_usd=False,brake=False,selective=False,depth=False,rebuild=False):
    start,end=q['start'],q['end']
    cap=float(q['capital'])
    until=dt.date.fromisoformat(end)+dt.timedelta(days=1)
    def in_range(row):return start<=row['entry'][:10]<=end
    tag=(out/'tag.txt').read_text().strip()
    check(re.fullmatch('Mod[0-9a-f]{12}',tag),'Kennung')
    cfg=(out/'test.ini').read_text('utf-16').splitlines()
    for line in ['AuditTag='+tag,'Report='+tag+'.htm','FromDate='+start.replace('-','.'),f'ToDate={until:%Y.%m.%d}','Model=4','Symbol=GOLD.pro','Currency=USD' if gold_usd else 'Currency=EUR','Period=M1',f'Leverage=1:{leverage}','Visual=0']:
        check(line in cfg,line)
    report=(out/(tag+'.htm')).read_text('utf-16')
    check('AuditTag='+tag+'</b>' in report,'HTML-Kennung stimmt nicht')
    risk_match=re.search(r'RiskScale=([0-9.]+)</b>',report)
    check(risk_match and float(risk_match.group(1))==scale,'Risiko im HTML-Bericht')
    check(f'<b>1:{leverage}</b>' in report,'Abweichender Hebel im HTML-Bericht')
    check(f'EnabledModuleMask={mask}</b>' in report,'Abweichende Modulmaske im HTML-Bericht')
    check('100% echter Ticks' in report or '100% real ticks' in report.lower(),'Tickqualitaet im Bericht pruefen')
    def audit(name):return read(out/('SNOW5_R1_'+tag+'_'+name+'.csv'))
    def write(name,header,rows):
        with (out/(name+'.csv')).open('w',encoding='utf-8-sig',newline='') as fp:
            w=csv.writer(fp,delimiter=';');w.writerow(header);w.writerows(rows)
    stats={r['metric']:float(r['value']) for r in audit('summary') if r['module']=='-1'}
    for k,v in dict(initial_deposit=cap,risk_scale=scale,module_mask=mask,test_module=-1,enable_tester_orders=1,leverage=leverage,visual_mode=0,adaptive_risk=0,adaptive_regime_filter=0,research_cost_gate=int(gate),exit_policy=0).items():check(stats[k]==v,k)
    check(stats.get('k9_mode',0)==k9mode,'K9-Modus')
    check(stats.get('recovery_brake',0)==int(brake),'Risikoautomatik')
    check(stats.get('selective_brake',0)==int(selective),'Selektive Bremse')
    check(stats.get('depth_only',0)==int(depth),'Drawdown-Modus')
    check(stats.get('rebuild_mode',0)==int(rebuild),'Wiedereinstieg')
    if rebuild:check('RebuildMode=true</b>' in report,'Wiedereinstieg im Bericht')
    if depth:check('DepthOnly=true</b>' in report,'Drawdown-Modus im Bericht')
    if selective:check('SelectiveBrake=true</b>' in report,'Selektive Bremse im Bericht')
    if brake:check('RecoveryBrake=true</b>' in report,'Risikoautomatik im Bericht')
    if k9mode:check(f'K9Mode={k9mode}</b>' in report,'K9-Modus im Bericht')
    if modules:
        check(stats['gate_modules']==modules and f'GateModules={modules}</b>' in report,'K7/K10-Profil')
    check('ResearchCostGate='+str(bool(stats['research_cost_gate'])).lower()+'</b>' in report,'Kostenprofil im Bericht')
    first,last=[stamp(stats[k+'_observed_epoch']) for k in ('first','last')]
    check(start<=first[:10]<=last[:10]<=end and (dt.date.fromisoformat(first[:10])-dt.date.fromisoformat(start)).days<=4 and (dt.date.fromisoformat(end)-dt.date.fromisoformat(last[:10])).days<=4,'Zeitraum unvollständig')
    check(hashlib.sha256((base/'KP1.csv').read_bytes()).hexdigest().upper()=='A46046FE9B1119F67FF595E7FEFCE733F873678DB4A925D558965006A344E0B8','C++ Referenz')
    cpp=list(filter(in_range,read(base/'KP1.csv')))
    deals=audit('deals');events=audit('events')
    trades=[r for r in deals if r['entry_type']=='0' and r['position_id']!='0']
    check(len(trades)==stats['total_trades'],'Tradezahl')
    def pnl(r):return sum(float(r[k]) for k in ('profit','swap','commission','fee'))
    net=sum(pnl(r) for r in deals if r['position_id']!='0')
    check(abs(net-stats['profit'])<.01,'Abweichung Deal-Summe')
    orig=Counter((r['entry'][:16],r['symbol'],int(r['module'])) for r in cpp)
    mt=Counter((stamp(r['time']),r['symbol'],int(r['module'])) for r in trades)
    both=orig&mt
    write('Einstiege',['Brokerminute','Symbol','Modul','C++','MT5','Treffer'],[(*k,orig[k],mt[k],both[k]) for k in sorted(orig|mt)])
    dirs=list(filter(in_range,read(base/'Richtung.csv')))
    refdir=Counter((r['entry'][:16],r['symbol'],int(r['module']),int(r['side'])) for r in dirs)
    mtdir=Counter((stamp(r['time']),r['symbol'],int(r['module']),1 if r['side']=='0' else -1) for r in trades)
    common=refdir&mtdir
    print('Mit Richtung',sum(common.values()))
    write('Richtungsvergleich',['Brokerminute','Symbol','Modul','Richtung','C++','MT5','Treffer'],[(*k,refdir[k],mtdir[k],common[k]) for k in sorted(refdir|mtdir)])
    stages=Counter((int(r['module']),r['stage']) for r in events)
    reasons=sorted({s for m,s in stages if s.startswith('SKIP_')})
    pos={r['position_id']:int(r['module']) for r in trades}
    mods=[]
    for i in range(13):
        vals=[sum(n for k,n in z.items() if k[2]==i) for z in (orig,mt,both)]
        cash=sum(pnl(r) for r in deals if pos.get(r['position_id'])==i)
        mods.append(['K'+str(i),*vals,round(cash,2),stages[i,'SIGNAL'],*[stages[i,s] for s in reasons]])
    write('Module',['Modul','C++','MT5','Treffer','Netto EUR','Signale',*reasons],mods)
    write('Ereignisse',['Modul','Stufe','Anzahl'],[(i,s,n) for (i,s),n in sorted(stages.items())])
    flags={stamp(t):d for t,i,d,_ in csv.reader((base/'phase50.csv').read_text().splitlines()) if i=='6' and start<=stamp(t)[:10]<=end}
    diag=defaultdict(list)
    for r in events:
        if r['module']=='9':diag[stamp(r['minute'])].append(r)
    detail=[]
    for t,d in sorted(flags.items()):
        ev=[r for r in diag[t] if r['signal_side']==d]
        ml=next((r for r in ev if r['stage'].startswith('ML_')),None)
        detail.append([t,d,orig[t,'GOLD.pro',9],ml['stage'] if ml else 'KEINE_BEWERTUNG',*(ml['details'].split('|') if ml else ['','','']),'/'.join(r['stage'] for r in ev if not r['stage'].startswith('ML_'))])
    write('K9',['Minute','Richtung','C++ Trade','Bewertung','Score','Schwelle','Regelmaske','Verlauf'],detail)
    months=Counter()
    for r in deals:
        if r['position_id']!='0':months[stamp(r['time'])[:7]]+=pnl(r)
    rows=[];balance=cap
    for m,n in sorted(months.items()):
        rows.append([m,round(balance,2),round(n,2),round(100*n/balance,3),round(balance+n,2)])
        balance+=n
    write('Monate',['Monat','Anfang EUR','Gebucht EUR','Prozent','Ende EUR'],rows)
    print(tag,first,last,stats)
    print('Nachgeholt',sum(r['details']=='retry' for r in events))
    print('Sperren',[r['details'] for r in events if r['stage']=='LOCK'])
    (out/'Kurzbericht.txt').write_text(f"""SNOW5 V203 / {tag}
Beobachtet von {first} bis {last} (Brokerzeit)
Hebel 1:{leverage} | Risiko {scale:.2f} | Start {cap:.2f} EUR | Gewinn {net:.2f} EUR | Ende {cap+net:.2f} EUR
Rendite {100*net/cap:.2f} % | Equity-Drawdown {stats['equity_dd_pct']:.2f} % | Profitfaktor {stats['profit_factor']:.3f}
{len(trades)} Trades | {sum(both.values())} Treffer nach Minute, Symbol und Modul | {sum(common.values())} auch mit gleicher Richtung
Sperren {int(stats['entry_locks'])} | Aufgeschobene Schliessungen {sum(r['stage']=='CLOSE_DEFERRED' for r in events)}
K9-Bewertung an den Referenzeinstiegen {dict(Counter(r[3] for r in detail if r[2]))}
Historischer Strategietest. Die Rendite ist keine Prognose.
""",encoding='utf-8-sig')
    print('Netto',net,'CPP',sum(float(r['net']) for r in cpp),'Matches',sum(both.values()))
    print('K9',Counter(r[3] for r in detail if r[2]),Counter(r[3] for r in detail))
    print('Stufen',Counter(r['stage'] for r in events))
    print('ML',Counter(r['stage'] for r in events if r['module']=='9'))
    print('Abgleich erfolgreich')
    if gold_usd:
        for path in [out/'Kurzbericht.txt',*out.glob('*.csv')]:
            if path.name.startswith('SNOW5_'):continue
            path.write_text(path.read_text(encoding='utf-8-sig').replace(' EUR',' USD'),encoding='utf-8-sig')
    return stats
