"""Build the standalone V203 comparison from validated local archives."""
from . import lab, ticks
from statistics import mean
from math import prod, log1p
import csv
from .growth import growth
from .entries import reconcile


def fmt(value):
    return f'{value:,.2f}'.translate(str.maketrans(',.', '.,'))


def quarter_table(model):
    from . import desk,shield
    rows=[]
    for name in shield.QUARTERS:
        a,t,_,_,balance=desk.load(desk.ROOT/model/name)
        cells=[name,*[lab.stamp(a[k+'_observed_epoch'])[:10] for k in ('first','last')],fmt(balance),
               fmt(lab.return_pct(a['profit']))+' %',fmt(a['equity_dd_pct'])+' %',
               len(t),int(a['braked_trades']),int(a['entry_locks'])]
        rows.append('<tr>'+''.join(f'<td>{x}</td>' for x in cells)+'</tr>')
    return ''.join(rows)


def rolling_table():
    from . import desk
    rows=[]
    for model in ('Dynamik','Selektiv'):
        for a,b,start,end,r,dd,n in desk.rolling(model):
            cells=[model,a,b,fmt(start),fmt(end),fmt(r)+' %',fmt(dd)+' %',n]
            rows.append('<tr>'+''.join(f'<td>{x}</td>' for x in cells)+'</tr>')
    return ''.join(rows)


def capital_table():
    from . import capital
    rows=[]
    for amount in capital.AMOUNTS:
        row=capital.summary(amount)
        cells=[amount,*map(fmt,row[1:5]),*row[5:7],fmt(row[7])+' %']
        rows.append('<tr>'+''.join(f'<td>{x}</td>' for x in cells)+'</tr>')
    return ''.join(rows)


def funded_table():
    from . import desk
    rows=[]
    for model,rate in [('Selektiv',100),('Dynamik',100),('Dynamik',250)]:
        p=desk.cached(desk.request(model,100,rate,*lab.FULL))
        a,t,_,paid,b=desk.load(p)
        cells=[model,rate,fmt(paid),fmt(b-paid),fmt(b),len(t),fmt(a['equity_dd_pct'])+' %']
        rows.append('<tr>'+''.join(f'<td>{x}</td>' for x in cells)+'</tr>')
    return ''.join(rows)


def adaptive_table():
    from . import desk,shield
    rows=[]
    for name,dates in dict(shield.WINDOWS,Durchlauf=shield.LONG).items():
        for model in ('Adaptiv','Selektiv','Dynamik'):
            if name=='Durchlauf' and model=='Adaptiv':continue
            a,t,_,_,balance=desk.load(desk.ROOT/model/name)
            cells=[model,' – '.join(dates),fmt(balance)+(' USD' if name=='Kontrolle' else ' €'),
                   fmt(lab.return_pct(a['profit']))+' %',fmt(a['equity_dd_pct'])+' %',
                   len(t),int(a['brake_starts']),int(a['braked_trades']),int(a['entry_locks'])]
            rows.append('<tr>'+''.join(f'<td>{x}</td>' for x in cells)+'</tr>')
    return ''.join(rows)


def cost_table():
    from . import robust
    rows=[]
    for model,key,p,_ in robust.cases(primary=True):
        n,net,_,one,two,five,limit,*_=robust.stress(p)
        cells=[model,*robust.WINDOWS[key],n,*map(fmt,(net,one,two,five)),'–' if limit is None else fmt(limit)+' %']
        rows.append('<tr>'+''.join(f'<td>{x}</td>' for x in cells)+'</tr>')
    return ''.join(rows)


def weekly_table():
    from . import robust
    rows=[]
    def percent(v):return fmt(v)+' %' if v is not None else '–'
    for model,key,p,(r,dd,n,count,avg,mid,lo,hi,neg,hit) in robust.cases():
        unit='1.500 €' if key.startswith('Start') else '5.000 USD' if key.startswith('Gold') else '100 €' if key=='Klein' else '5.000 €'
        cells=[model,*robust.WINDOWS[key],unit,percent(r),percent(dd),n,count,
               *map(percent,(avg,mid,lo,hi)),neg if count else '–',hit if count else '–']
        rows.append('<tr>'+''.join(f'<td>{x}</td>' for x in cells)+'</tr>')
    return ''.join(rows)


def shield_table():
    from . import desk,shield
    rows=[]
    for name,base,label in [
        ('Winter',desk.ROOT/'Zeitraeume/Fade/Vorperiode','Fade'),
        ('Sommer',desk.ROOT/'Zeitraeume/Fade/Sommer2025','Fade'),
        ('Referenz',desk.ROOT/'archive/Confirm9','Confirm9'),
        ('Kontrolle',shield.ROOT/'GoldBasis','Gold · USD')]:
        old=desk.load(base)[0]
        a,t,*_=desk.load(shield.ROOT/name)
        cells=[' – '.join(shield.WINDOWS[name]),label,*[fmt(lab.return_pct(x['profit']))+' %' for x in (old,a)],
               *[fmt(x['equity_dd_pct'])+' %' for x in (old,a)],len(t),*desk.streaks(x['net'] for x in t)]
        rows.append('<tr>'+''.join(f'<td>{x}</td>' for x in cells)+'</tr>')
    return ''.join(rows)


def month_table(root, profiles=None):
    profiles = profiles or ['Broker', *ticks.GATES]
    series = {}
    for model in profiles:
        rows = ticks.diagnostics(root/'archive'/model,'Monate')[1:]
        series[model] = {r[0]:100*float(r[2])/float(r[1]) for r in rows}
    baseline = series[profiles[0]]
    if any(v.keys()!=baseline.keys() for v in series.values()):
        raise ValueError('Monate im K7/K10-Vergleich stimmen nicht überein')
    html = '<tr><th>Monat</th>'+''.join(f'<th>{m}</th>' for m in profiles)+'</tr>'
    for month in sorted(baseline):
        html += f'<tr><th>{month}</th>'
        for model in profiles:
            value = series[model][month]
            html += f'<td>{fmt(value)} %</td>'
        html += '</tr>'
    html += f'<tr><th>Monate über {profiles[0]}</th><td>–</td>'
    for model in profiles[1:]:
        above = sum(series[model][m]>v for m,v in baseline.items())
        html += f'<td>{above} / {len(baseline)}</td>'
    return html + '</tr>'


STUDY = ['Second','Levels','Trend','Quotes','Fusion','Precision','Combined','Pro']


PRO_STUDY = ['Pro',*[m for m in ticks.ENTRIES if 2048<=ticks.ENTRIES[m]<65536]]
CLOCK_STUDY = ["Clock", *ticks.CLOCK_FLAGS]
CLOSE_STUDY = ["Close10", *ticks.CLOSE_FLAGS]
AI_STUDY = ["Fade", *ticks.K9_MODES]


def stability(root,profiles=STUDY):
    """Compare realized monthly growth factors, with a leave-one-month-out check."""
    def factors(model):
        data = ticks.diagnostics(root/'archive'/model,'Monate')[1:]
        values = {r[0]:float(r[4])/float(r[1]) for r in data}
        stats = lab.read(root/'archive'/model/'summary.csv')[0]
        if len(values)!=len(data) or abs(prod(values.values())*5000-5000-float(stats['profit']))>.05:
            raise ValueError(f'Monatsabrechnung für {model} stimmt nicht')
        return values

    baseline = factors(profiles[0])
    html = []
    for model in profiles[1:]:
        values = factors(model)
        if values.keys()!=baseline.keys():
            raise ValueError(f'Abweichende Monate für {model}')
        ratios = {m:values[m]/b for m,b in baseline.items()}
        relative = prod(ratios.values())
        best = max(ratios,key=ratios.get)
        won = sum(f>1 for f in ratios.values())
        minimum = relative/ratios[best]
        html.append(f'<tr><th>{model}</th><td>{won} / {len(values)}</td>'
                    f'<td>{fmt(100*(relative-1))} %</td><td>{best}</td>'
                    f'<td>{fmt(100*(minimum-1))} %</td></tr>')
        with (root/'archive'/model/'Monatsvergleich.csv').open('w',encoding='utf-8-sig',newline='') as f:
            writer=csv.writer(f,delimiter=';')
            writer.writerow(['Monat',profiles[0]+' %',model+' %','Differenz Prozentpunkte',
                             'Relativer Endsaldo ohne diesen Monat %'])
            for m,ratio in ratios.items():
                writer.writerow([m,round(100*(baseline[m]-1),3),round(100*(values[m]-1),3),
                                 round(100*(values[m]-baseline[m]),3),round(100*(relative/ratio-1),3)])
    return ''.join(html)


def session_table(root):
    html = []
    for model in [*CLOCK_STUDY,*ticks.CLOSE_FLAGS,*ticks.K9_MODES]:
        folder=root/'archive'/model
        groups = {(k,d,h):[0,0,0.] for k in ('7','10') for d in ('0','1') for h in (True,False)}
        cash=5000.
        for r in lab.read(folder/'trades.csv'):
            net=float(r['net'])
            key=(r['module'],r['side'],int(r['entry'][11:13])<8)
            if key in groups:
                info=groups[key]
                info[0]+=1
                info[1]+=int(net>0)
                info[2]+=100*log1p(net/cash)
            cash+=net
        cells=[model]
        with (folder/'Handelszeiten.csv').open('w',encoding='utf-8-sig',newline='') as fp:
            writer=csv.writer(fp,delimiter=';')
            writer.writerow(['Modul','Richtung','Einstieg Brokerzeit','Trades','Gewinner','Log-%'])
            for (k,d,early),(n,wins,gain) in groups.items():
                writer.writerow(['K'+k,'Long' if d=='0' else 'Short','vor 08 Uhr' if early else 'ab 08 Uhr',
                                 n,wins,round(gain,3)])
                if k=='7' and d=='0':
                    cells.extend([n,fmt(gain)])
        html.append('<tr>'+''.join(f'<td>{x}</td>' for x in cells)+'</tr>')
    return ''.join(html)


def period_table(model):
    from . import periods
    rows=[]
    for name,start,end,cash,ret,dd,count,wins,k9,locks in periods.results(model):
        cells=[name,start,end,fmt(cash),fmt(ret)+' %',fmt(dd)+' %',count,wins,k9,locks]
        rows.append('<tr>'+''.join(f'<td>{x}</td>' for x in cells)+'</tr>')
    return ''.join(rows)


def k9_table(root):
    rows=[]
    for model in AI_STUDY:
        folder=root/'archive'/model
        stats=lab.read(folder/'summary.csv')[0]
        events=lab.read(folder/('SNOW5_R1_'+stats['tag']+'_events.csv'))
        trades=lab.read(folder/'trades.csv')
        actual={(r['entry'][:16],'1' if r['side']=='0' else '-1'):float(r['net'])
                for r in trades if r['module']=='9'}
        passed=0
        seen=set()
        with (folder/'KI-Signale.csv').open('w',encoding='utf-8-sig',newline='') as fp:
            writer=csv.writer(fp,delimiter=';')
            writer.writerow(['Minute','Richtung','Score','Schwelle','Regelmaske','Über Schwelle','Ausgeführt','Netto EUR'])
            for e in events:
                if e['stage'] not in ('ML_PASS','ML_BELOW'):
                    continue
                key=(lab.stamp(e['minute'])[:16],e['signal_side'])
                if key in seen:
                    raise ValueError(f'Doppeltes K9-Signal in {model}')
                seen.add(key)
                ok=e['stage']=='ML_PASS'
                passed+=int(ok)
                writer.writerow([key[0],'Long' if key[1]=='1' else 'Short',*e['details'].split('|'),
                                 'Ja' if ok else 'Nein','Ja' if key in actual else 'Nein',actual.get(key,'')])
        if not actual.keys()<=seen:
            raise ValueError(f'K9-Ausführung ohne Score in {model}')
        cells=[model,passed,int(float(stats.get('k9_added',0))),int(float(stats.get('k9_removed',0))),
               len(actual),sum(x>0 for x in actual.values()),fmt(sum(actual.values())),
               sum(float(t['net'])>0 for t in trades),fmt(lab.return_pct(stats['profit']))+' %',
               fmt(float(stats['equity_dd_pct']))+' %']
        rows.append('<tr>'+''.join(f'<td>{x}</td>' for x in cells)+'</tr>')
    return ''.join(rows)


def k9_small(root):
    rows=[]
    for model in ['Close10',*AI_STUDY]:
        folder=root/'Kleinkonto/L100'/('Monatlich' if model=='Close10' else model)
        if not (folder/'Ergebnis.csv').exists():
            continue
        a=lab.read(folder/'Ergebnis.csv')[0]
        cells=[model,fmt(float(a['margin']))+' %',fmt(float(a['net'])),fmt(float(a['balance'])),
               a['wins']+' / '+a['trades'],fmt(float(a['dd']))+' %']
        rows.append('<tr>'+''.join(f'<td>{x}</td>' for x in cells)+'</tr>')
    return ''.join(rows)


def small_table(root):
    rows=[]
    for lev in (100,20):
        for mode in ('Einmalig','Monatlich'):
            folder=root/'Kleinkonto'/f'L{lev}'/mode
            a=lab.read(folder/'Ergebnis.csv')[0]
            cells=[mode,'1:'+str(lev),fmt(float(a['margin']))+' %',
                   *[fmt(float(a[key])) for key in ('capital','net','balance')],
                   a['wins']+' / '+a['trades'],fmt(float(a['dd']))+' %']
            rows.append('<tr>'+''.join(f'<td>{x}</td>' for x in cells)+'</tr>')
    return ''.join(rows)


def win_changes(root, profiles=CLOSE_STUDY):
    def index(model):
        trades=lab.read(root/'archive'/model/'trades.csv')
        result={(r['entry'][:16],r['symbol'],r['module'],r['side']):float(r['net']) for r in trades}
        if len(result)!=len(trades):
            raise ValueError(f'Mehrdeutige Einstiege in {model}')
        return result

    baseline=profiles[0]
    base=index(baseline)
    rows=[]
    for model in profiles:
        data=index(model)
        counts=[0]*4
        if model!=baseline:
            with (root/'archive'/model/'Gewinnvergleich.csv').open('w',encoding='utf-8-sig',newline='') as fp:
                writer=csv.writer(fp,delimiter=';')
                writer.writerow(['Minute','Symbol','Modul','Richtung',baseline+' EUR',model+' EUR','Änderung'])
                for key in sorted(base.keys()|data.keys()):
                    a,b=base.get(key),data.get(key)
                    if ((a or 0)>0)==((b or 0)>0):
                        continue
                    i=2 if a is None else 3 if b is None else 0 if b>0 else 1
                    counts[i]+=1
                    writer.writerow([key[0],key[1],'K'+key[2],'Long' if key[3]=='0' else 'Short',a,b,
                                     ['Neu im Plus','Nicht mehr im Plus','Nur Variante','Nur '+baseline][i]])
        wins=sum(x>0 for x in data.values())
        delta=wins-sum(x>0 for x in base.values())
        if delta!=counts[0]-counts[1]+counts[2]-counts[3]:
            raise ValueError(f'Gewinnvergleich für {model} stimmt nicht')
        cells=[model,wins,fmt(100*wins/len(data))+' %',*counts,delta]
        rows.append('<tr>'+''.join(f'<td>{x}</td>' for x in cells)+'</tr>')
    return ''.join(rows)


def changes(root, profiles):
    def index(model):
        trades = lab.read(root/'archive'/model/'trades.csv')
        result = {(t['entry'][:16],t['symbol'],t['module'],t['side']):t['exit'][:16] for t in trades}
        if len(result)!=len(trades):
            raise ValueError(f'Mehrdeutige Einstiege in {model}')
        return result

    base = index(profiles[0])
    rows = []
    for model in profiles[1:]:
        data = index(model)
        common = base.keys() & data.keys()
        changed = [key for key in common if data[key]!=base[key]]
        cells = [model,len(common),len(base)-len(common),len(data)-len(common),len(changed),
                 sum(key[2]=='7' for key in changed),sum(key[2]=='10' for key in changed)]
        rows.append('<tr>'+''.join(f'<td>{v}</td>' for v in cells)+'</tr>')
    return ''.join(rows)


def balance_chart(root, winner):
    """Compare booked account balances at each month end, including the final stub."""
    curves = []
    labels = []
    highest = 0
    histories = {}
    for model in (['Fade',winner] if winner!='Fade' else ['Close10',winner]):
        rows = ticks.diagnostics(root/'archive'/model,'Monate')[1:]
        values = [5000.] + [float(row[4]) for row in rows]
        highest = max(highest,max(values))
        histories[model] = values
    top = (int(highest/50000)+1)*50000
    for i in range(5):
        y = 242-i*54
        labels.append(f'<path d="M92 {y}H948" stroke="#354450"/>'
                      f'<text x="82" y="{y+5}" text-anchor="end">{top*i/4000:g} Tsd.</text>')
    for i,text in enumerate(['Start']+[r[0] for r in rows]):
        if i%2==0:
            labels.append(f'<text x="{92+856*i/len(rows)}" y="270" text-anchor="middle">{text}</text>')
    for i,(model,values) in enumerate(histories.items()):
        color = ['#f4cd7a','#70e1c4'][i]
        points = [(92+856*j/len(rows),242-216*v/top) for j,v in enumerate(values)]
        path = ' '.join(f'{x:.2f},{y:.2f}' for x,y in points)
        curves.append(f'<text x="{100+i*300}" y="16" fill="{color}">{model} · {fmt(values[-1])} €</text>'
                      f'<polyline points="{path}" stroke="{color}" stroke-width="3" fill="none"/>')
        for (x,y),value in zip(points,values):
            curves.append(f'<circle cx="{x}" cy="{y}" r="4" fill="{color}">'
                          f'<title>{model} · {fmt(value)} €</title></circle>')
    return ('<svg viewBox="0 0 1000 288" role="img" aria-label="Monatsendstände in Euro" '
            'fill="#bdcbd3" font-size="14">'+''.join(labels+curves)+'</svg>')


def build():
    root = lab.ROOT / 'SnowLab'
    rows = []
    details = []
    focus = []
    comparison = []
    results = []
    second_rows = []
    for model in reversed(ticks.PROFILES):
        folder = root / 'archive' / model
        s, orders = lab.validate(folder, lab.key(model, 5000, *lab.FULL))
        groups = growth(folder)
        same, missing, extra = reconcile(folder)
        if float(s.get('second_fills',0)):
            second = ticks.diagnostics(folder,'Wiedereinstiege')[1:]
            aligned = sum(r[-1]=='Ja' for r in second)
            second_rows.append(f'<li>{model} hat {len(second)} Wiedereinstiege. Davon entsprechen {aligned} den 39 zweiten Einstiegen in C++.</li>')
        if model == 'Session' or model in ticks.ENTRIES:
            comparison.append(f'<tr><th>{model}</th><td>{same}</td><td>{missing}</td><td>{extra}</td>'
                              f'<td>{missing+extra}</td><td>{int(float(s.get("slot_rejected",0)))}</td>'
                              f'<td>{fmt(lab.return_pct(s["profit"]))} %</td><td>{fmt(float(s["equity_dd_pct"]))} %</td></tr>')
        profit = float(s['profit'])
        results.append((profit,model,float(s['equity_dd_pct']),same,missing,extra))
        margin = fmt(float(s['gold_margin_pct'])) + ' %' if 'gold_margin_pct' in s else '–'
        wins=sum(float(t['net'])>0 for t in orders)
        rows.append(f"""<tr><th>{model}</th><td>1:{int(float(s['leverage']))}</td>
        <td>{fmt(float(s['risk_scale']))}</td><td>{fmt(5000+profit)}</td>
        <td>{fmt(lab.return_pct(profit))} %</td><td>{fmt(float(s['equity_dd_pct']))} %</td>
        <td>{fmt(float(s['profit_factor']))}</td><td>{len(orders)}</td><td>{wins}</td><td>{fmt(100*wins/len(orders))} %</td>
        <td>{s['matches']}</td><td>{margin}</td></tr>""")
        pairs = ticks.diagnostics(folder, 'Tradepaare')[1:]
        if len(pairs) != int(s['matches']):
            raise ValueError(f'Unvollständige Handelspaare für {model}')
        pair_info = []
        if model == 'Broker' or model in ticks.GATES:
            checks = ticks.diagnostics(folder,'Referenzdiagnose')[1:]
            for module in ('7','10'):
                rejected = sum(r[1]==module and r[5]=='SKIP_FRICTION' for r in checks)
                matched = sum(r[1]==module for r in pairs)
                trades = sum(r['module']==module for r in orders)
                log_growth = sum(r[5] for r in groups if r[0]=='K'+module)
                focus.append(f'<tr><th>{model}</th><td>K{module}</td><td>{trades}</td>'
                             f'<td>{matched}</td><td>{rejected}</td><td>{fmt(log_growth)}</td></tr>')
        for label, sample in [('Alle', pairs), ('K7', [r for r in pairs if r[1]=='7']),
                              ('K10', [r for r in pairs if r[1]=='10']),
                              ('Übrige', [r for r in pairs if r[1] not in ('7','10')])]:
            if not sample:
                continue
            same_exit = sum(int(r[9]) == 0 for r in sample)
            reversed_sign = sum(float(r[10])*float(r[11]) < 0 for r in sample)
            cpp, mt = (fmt(mean(float(r[i]) for r in sample)) for i in (12,13))
            pair_info.append(f'<tr><th>{label}</th><td>{len(sample)}</td><td>{same_exit}</td>'
                             f'<td>{reversed_sign}</td><td>{cpp}</td><td>{mt}</td></tr>')
        gaps = [sum(r[-1] for r in groups if r[1] == group) for group in ('gleich','abweichend')]
        table = ''.join('<tr>'+''.join(f'<td>{fmt(v) if isinstance(v,float) else v}</td>' for v in row)+'</tr>' for row in groups)
        details.append(f"""<details><summary>{model} · gleiche Einstiege {fmt(gaps[0])} · andere Einstiege {fmt(gaps[1])}</summary>
        <p>MT5-Kennung {s['tag']}</p>
        <table><tr><th>Paare</th><th>Anzahl</th><th>Gleiche Ausstiegsminute</th>
        <th>Anderes Vorzeichen</th><th>Ø R C++</th><th>Ø R MT5</th></tr>{''.join(pair_info)}</table>
        <p>Wachstumsbeiträge nach Modul</p><table><tr><th>Modul</th><th>Einstiege</th>
        <th>Trades C++</th><th>Trades MT5</th><th>Log-% C++</th><th>Log-% MT5</th>
        <th>MT5 minus C++</th></tr>{table}</table></details>""")
    gain, winner, dd, matched, absent, additional = max(results)
    page = f"""<!doctype html><html lang="de"><meta charset="utf-8">
    <meta name="viewport" content="width=device-width, initial-scale=1"><title>Ultima · V203</title>
    <style>body{{background:#101921;color:#e5efef;font:16px/1.6 system-ui;margin:4% auto;padding:0 3%;max-width:1180px}}
    h1,h2,summary{{color:#70e1c4}}div,details{{overflow:auto}}table{{width:100%;border-collapse:collapse;font-variant-numeric:tabular-nums}}
    th,td{{padding:9px;text-align:right;border-bottom:1px solid #354450;white-space:nowrap}}
    tr:hover,details{{background:#192733}}tr>*:first-child{{text-align:left}}details{{padding:12px;margin:6px 0}}
    summary{{cursor:pointer}}strong{{color:#f4cd7a}}p{{max-width:90ch}}</style>
    <header>ULTIMA &nbsp; / &nbsp; SNOW5 V203 &nbsp; / &nbsp; Kontrollläufe und Referenz</header>
    <h1>V203 im MT5-Strategietester</h1>
    <h2>Jahrescheck · automatische Strategieauswahl</h2>
    <p><a style="color:#67e8d2" href="Marktphasen/Jahrescheck.html">Radar, Dynamik und die Regeln aus den V203-Referenzen</a> ·
    1.500 € Start, Hebel 1:20, zwölf überlappende Jahresfenster mit echten Brokerticks. Kontrolltests mit RadarPause, Kern, Momentum20, Trail und Sichern.</p>
    <h2>1.500 € Start · 02.01. bis 29.08.2025</h2>
    <p>Ohne weitere Einzahlungen erreichte Dynamik +4,56 % bei 14,86 % maximalem Equity-Rückgang, Balance +2,76 % bei 15,97 %.
    Bei Dynamik waren 21 von 34 vollständigen Wochen negativ. Die beste Woche brachte +11,85 %.</p>
    <p>Mit sieben weiteren Einzahlungen à 250 € lagen die Endsalden bei 3.252,62 € für Dynamik und 3.217,51 € für Balance.
    Das entspricht +2,62 € und −32,49 € Handelsgewinn nach Abzug der gesamten 3.250 € Einzahlungen.</p>
    <h2>Zusätzliche Ausführungskosten · 1.500 €</h2>
    <p>R bezeichnet das geplante Risiko einer Position. Die Nachrechnung zieht je Trade einen zusätzlichen Anteil dieses Betrags ab.
    Ausführungen und Lots bleiben unverändert. Die Schwelle zeigt, welcher Aufschlag die Gewinne aufzehrt.</p>
    <div><table><tr><th>Profil</th><th>Von</th><th>Bis</th><th>Trades</th><th>Netto €</th><th>+1 % R</th>
    <th>+2 % R</th><th>+5 % R</th><th>Schwelle</th></tr>{cost_table()}</table></div>
    <h2>Wochenprüfung außerhalb der Referenz</h2>
    <p>Balance verwendet das halbe Risikobudget von Dynamik, lässt K4 und K5 aus und erlaubt einen vorsichtigen Wiedereinstieg wie Aufbau.
    Keine Variante erreichte 100 % in einer einzelnen getesteten Woche. Beide verloren in den älteren Goldtests und in der Dezemberwoche.</p>
    <div><table><tr><th>Profil</th><th>Von</th><th>Bis</th><th>Start</th><th>Gesamt</th><th>Max. Equity-DD</th>
    <th>Trades</th><th>Wochen</th><th>Ø Woche</th><th>Median</th><th>Tief</th><th>Hoch</th><th>Negativ</th><th>≥100 %</th></tr>
    {weekly_table()}</table></div>
    <p>Wochenwerte beruhen auf gebuchten Ergebnissen im Verhältnis zum Anfangssaldo jeder vollständigen Handelswoche.
    Teilwochen zählen nur bei der Gesamtrendite. Die Fenster überlappen sich. Der dreitägige Dezemberlauf verwendet neue Ticks.
    Die Goldläufe in USD schließen K0, K1, K2 und K12 aus. K9 führte in diesen Vergleichen keinen Trade aus.</p>
    <h2>Archiv der Referenz vom 01.09.2025 bis 11.12.2026</h2>
    <p>Startkapital 5.000 EUR · OANDA · MT5 meldet 100 % echte Ticks.
    Die C++-Referenz auf Minutenbasis endet bei <strong>517.949,70 EUR (+10.258,99 %)</strong>
    mit 1.327 Trades und 16,12 % maximalem Drawdown.</p>
    <p><strong>{winner} erreicht {fmt(5000+gain)} EUR (+{fmt(lab.return_pct(gain))} %)</strong> bei {fmt(dd)} % maximalem Equity-Rückgang.
    Zum Endsaldo der C++-Referenz fehlen {fmt(512949.70-gain)} EUR.
    Einschließlich US100 stimmen {matched} Einstiege überein. {absent} gibt es nur in C++, {additional} nur in MT5.</p>
    <h2>Adaptive Risikoerkennung · Confirm9</h2>
    <p>Adaptiv, Selektiv und Dynamik begrenzen das Risikobudget neuer Positionen in Verlustphasen auf 20 % des normalen Werts.
    Selektiv und Dynamik pausieren zusätzlich K4 und K5, solange die Bremse aktiv ist. Dynamik hat keine zeitabhängige Schwelle. Reduziert zählt ausgeführte Einstiege in diesen Phasen.
    Der Durchlauf startet im Januar 2025 und läuft ohne Neustart bis zum Referenzende.</p>
    <div><table><tr><th>Profil</th><th>Zeitraum</th><th>Saldo</th><th>Rendite</th><th>Max. Equity-DD</th>
    <th>Trades</th><th>Bremsphasen</th><th>Reduziert</th><th>20-%-Sperren</th></tr>{adaptive_table()}</table></div>
    <p>Die Regeln wurden anhand bekannter Verläufe entwickelt. Auch der isolierte Goldvergleich 2024 in USD war schon bekannt.
    Eine Bestätigung mit unabhängigen Daten steht aus. Die K9-Modelle beginnen erst 2026.</p>
    <h2>Wechselnde Starttermine</h2>
    <p>Sieben getrennte MT5-Läufe mit 5.000 € Start, ohne Einzahlungen. Die Quartale überlappen sich nicht.
    Die Renditen dürfen nicht addiert werden. Jedes Konto startet mit leerer Handelshistorie.</p>
    <div><table><tr><th>Quartal</th><th>Erster Tick</th><th>Letzter Tick</th><th>Saldo €</th><th>Rendite</th><th>Max. Equity-DD</th>
    <th>Trades</th><th>Reduziert</th><th>20-%-Sperren</th></tr><tr><th colspan="9">Dynamik</th></tr>{quarter_table('Dynamik')}
    <tr><th colspan="9">Selektiv</th></tr>{quarter_table('Selektiv')}</table></div>
    <h2>Gleiche Laufzeit, verschiedene Startmonate</h2>
    <p>Neun überlappende Ausschnitte je Durchlauf mit derselben Kalenderdauer wie der Referenztest.
    Der Risikostatus bleibt erhalten. Saldo und Saldo-DD berücksichtigen nur gebuchte Abschlüsse.</p>
    <div><table><tr><th>Profil</th><th>Von</th><th>Bis</th><th>Anfang €</th><th>Ende €</th>
    <th>Rendite</th><th>Saldo-DD</th><th>Abschlüsse</th></tr>{rolling_table()}</table></div>
    <h2>Startkapital · Dynamik ohne Nachzahlungen</h2>
    <p>Der Mittelwert zählt jedes der sieben Quartale gleich. Jede Simulation startet mit einem neuen Konto.
    Auch ein positiver Durchschnitt schützt nicht vor Verlusten. Der Hebel im MT5-Test beträgt 1:100.</p>
    <div><table><tr><th>Start €</th><th>Ø Netto €</th><th>Median €</th><th>Minimum €</th><th>Maximum €</th>
    <th>Verlustquartale</th><th>Ohne Trades</th><th>Max. Equity-DD</th></tr>{capital_table()}</table></div>
    <h2>Aufbau · Wiedereinstieg für das 100-€-Testkonto</h2>
    <p>Nach sieben Tagen Bremsphase kann Aufbau bei mehr als 90 % der Einzahlungen als Equity und ohne offene Position
    bis zu 50 % des regulären Risikobudgets nutzen. Dynamik blieb in dieser Situation bei 20 % und erreichte das Mindestlot nicht.</p>
    <p>Im zweiten Quartal 2025 reduzierte Aufbau den Verlust von 6,89 € auf 5,19 €, im dritten von 6,07 € auf 2,60 €.
    Der maximale Equity-Rückgang erhöhte sich von 7,78 % auf 8,65 % und von 6,78 % auf 7,63 %. Die übrigen fünf Quartale blieben gleich.
    Die Regel wurde nach Kenntnis der Verluste entwickelt.</p>
    <h2>Monatliche Einzahlung ab dem Folgemonat</h2>
    <p>100 € Start, 15 weitere Einzahlungen im Referenzzeitraum. Monatlich angepasste Kapitalbasis im MT5-Tester.</p>
    <div><table><tr><th>Profil</th><th>Rate €</th><th>Eingezahlt €</th><th>Handel netto €</th><th>Endsaldo €</th><th>Trades</th><th>Max. Equity-DD</th></tr>{funded_table()}</table></div>
    <h2>Schutzvariante · zwei Verlustphasen und eine Goldkontrolle</h2>
    <p>Confirm9 mit 35 % des Ausgangsrisikos ohne K4 und K5. K9 ist erst ab 2026 aktiv.
    Die Zeitfenster von 2025 wurden zur Auswahl verwendet. Die beiden Starttermine überschneiden sich.</p>
    <div><table><tr><th>Fenster</th><th>Vergleich</th><th>Rendite vorher</th><th>Schutz</th><th>Max. Equity-DD vorher</th><th>Max. Equity-DD Schutz</th><th>Schutz · Trades</th><th>Max. Gewinnserie</th><th>Max. Verlustserie</th></tr>
    {shield_table()}</table></div>
    <p>Der Goldtest 01.10.–30.12.2024 nutzt 5.000 USD ohne K0, K1, K2 und K12. Für das vollständige EUR-Portfolio fehlen Fremdmarktticks.
    Auch die Schutzvariante verlor Geld. Für eine unabhängige Prüfung der KI fehlen weitere Daten.</p>
    <p>Monatsplan der Schutzvariante im Referenzzeitraum mit 100 € Start und 15 weiteren Einzahlungen à 100 €.
    Endsaldo 3.294,35 €, Handelsgewinn 1.694,35 €, maximaler Equity-Rückgang 5,87 %. Simulation bei 1:100.</p>
    <h2>Fade und Confirm9 in anderen Zeiträumen</h2>
    <p><strong>Die rund 6.500 % wiederholten sich beim früheren Start nicht.</strong>
    Beide Profile endeten im gleich langen Test bei −3,32 %. Der Neustart im Juni 2025 verlor 18,86 % und löste erneut die Schutzsperre aus.
    Confirm9 lag im ersten Abschnitt 2026 vor Fade und im zweiten dahinter.</p>
    <p>Jeder Lauf beginnt ohne offene Positionen mit 5.000 € und identischen Einstellungen.
    Angezeigt sind erster und letzter beobachteter Handelstag. Der verschobene Lauf hat dieselbe
    Kalenderdauer wie die Referenz. Die Renditen sind kumuliert und hängen von der Laufzeit ab.</p>
    <div><table><tr><th>Lauf</th><th>Von</th><th>Bis</th><th>Saldo €</th><th>Rendite</th><th>Equity-DD</th>
    <th>Trades</th><th>Gewinner</th><th>K9-Trades</th><th>Sperren</th></tr>
    <tr><th colspan="10">Fade · K11 Trendprüfung</th></tr>{period_table('Fade')}
    <tr><th colspan="10">Confirm9 · KI K9 Bestätigung</th></tr>{period_table('Confirm9')}</table></div>
    <p>Die Vorperiode und der darin enthaltene Sommer 2025 liegen vor dem Referenztest. Beide liefen nur mit Fade, da K9 noch kein Modell hatte.
    Im Mai stoppte die 20-%-Sperre neue Einstiege. Den Sommer haben wir deshalb zusätzlich mit einem frischen Konto getestet.
    Dieser nachträglich gewählte Start zeigt die Abhängigkeit vom Starttermin. Die Sperre blieb in allen Läufen aktiv.
    Der verschobene Lauf überschneidet sich mit der Referenz. Wegen der Sperre am 22.05.2025 enthält er exakt dieselben 288 Trades wie die Vorperiode. Die beiden Abschnitte aus 2026
    liegen darin und der zweite endet bereits am 11. Dezember. Die Nachperiode mit neun Trades und keiner K9-Ausführung ist zu kurz
    für eine belastbare Aussage. Keine dieser Prüfungen bestätigt eine wiederholbare Rendite.</p>
    <h2>KI-Modul K9 im Vergleich zu Fade</h2>
    <p>Die K9-Modelle sind ab Januar 2026 verfügbar. Wide9 senkt die monatliche Schwelle um 0,05
    Scorepunkte. Blend9 gewichtet Score und Schwelle zu 75 % aus dem aktuellen Modell und
    zu 25 % aus dem Vormonat. Confirm9 senkt die Schwelle nur bei Zustimmung des Vormonats.
    Long9 senkt die Schwelle nur bei Käufen. Dieser Versuch entstand nach Auswertung von Wide9.
    Fehlt das frühere Modell, bleiben Blend9 und Confirm9 bei der Standardentscheidung.</p>
    <p>Neu und entfallen zählen Änderungen der KI-Entscheidung vor den Portfolio- und Risikoprüfungen.
    K9 netto enthält nur K9-Abschlüsse. Die letzten drei Spalten betreffen den gesamten Bot.
    Alle Varianten wurden auf denselben historischen Daten verglichen. Es gab kein neues Modelltraining.</p>
    <div><table><tr><th>Profil</th><th>KI positiv</th><th>Neu</th><th>Entfallen</th><th>K9-Trades</th>
    <th>K9-Gewinner</th><th>K9 netto €</th><th>Gewinner gesamt</th><th>Rendite</th><th>Equity-DD</th></tr>
    {k9_table(root)}</table></div>
    <div><table><tr><th>Profil</th><th>Bessere Monate</th><th>Endsaldo relativ zu Fade</th>
    <th>Stärkster relativer Monat</th><th>Ohne diesen Monat</th></tr>{stability(root,AI_STUDY)}</table></div>
    <p>Die letzte Spalte lässt den relativ stärksten Monat rechnerisch weg, ohne den Kontoverlauf neu zu simulieren.</p>
    <details><summary>Monatsrenditen gegenüber Fade</summary><table>{month_table(root,AI_STUDY)}</table></details>
    <details><summary>Gewinntrades gegenüber Fade</summary><table><tr><th>Profil</th><th>Gewinner</th>
    <th>Quote</th><th>Neu im Plus</th><th>Nicht mehr im Plus</th><th>Nur Variante</th><th>Nur Fade</th>
    <th>Δ Gewinner</th></tr>{win_changes(root,AI_STUDY)}</table></details>
    <h2>KI-Vergleich mit monatlichen Einzahlungen</h2>
    <p>Separate Tests mit 100 € Start und 15 weiteren virtuellen Einzahlungen zu je 100 €.
    MT5 1:100, insgesamt 1.600 € eingezahlt. Die neue KI-Variante wurde anhand des 5.000-€-Tests
    ausgewählt. Die Daten sind dieselben. Die Vergleichsläufe prüfen die andere Kontogröße.</p>
    <div><table><tr><th>Profil</th><th>Ø Gold-Margin</th><th>Handel netto €</th><th>Saldo €</th>
    <th>Gewinner / Trades</th><th>Equity-DD</th></tr>{k9_small(root)}</table></div>
    <h2>Close10 mit 100 € Startkapital</h2>
    <p>Vier eigene MT5-Läufe. Monatlich enthält ab dem Folgemonat 15 weitere virtuelle Einzahlungen
    von je 100 €. Nur die Spalte Handel netto zeigt das Handelsergebnis ohne Einzahlungen.
    Der Kontohebel ist eine Testeinstellung. Die durchschnittliche Gold-Margin stammt aus den
    Größenberechnungen im Tester. Das Zielkonto kann andere Konditionen haben.</p>
    <div><table><tr><th>Plan</th><th>MT5-Hebel</th><th>Ø Gold-Margin</th><th>Eingezahlt €</th>
    <th>Handel netto €</th><th>Saldo €</th><th>Gewinner / Trades</th><th>Equity-DD</th></tr>
    {small_table(root)}</table></div>
    <p>Bei MT5 1:100 mit monatlichen Einzahlungen entfielen 10.778,16 € des Nettoergebnisses
    auf November 2026. Die Tests enthalten keine zusätzliche Netzwerklatenz. Ob der Spreadaufschlag
    für kleine Konten enthalten ist, bleibt offen. Die Ergebnisse sind keine Prognose.</p>
    <h2>Gebuchter Saldo ab 5.000 €</h2>
    <p>Monatsendstände ab 5.000 EUR. Der letzte Punkt zeigt den 11. Dezember 2026.
    Offene Positionen fließen erst bei der Schließung ein.</p>
    {balance_chart(root,winner)}
    <div><table><tr><th>Profil</th><th>Hebel</th><th>Faktor</th><th>Saldo €</th><th>Rendite</th>
    <th>Equity-DD</th><th>PF</th><th>Trades</th><th>Gewinner</th><th>Quote</th><th>Goldpaare</th><th>Goldmargin</th></tr>
    {''.join(rows)}</table></div>
    <p>F100 erhöht ausschließlich den Risikofaktor von K9 auf 1,00. Priority priorisiert Goldsignale.
    Aligned nähert unter anderem Ausstiege, Zeitfilter und Risikoberechnung an C++ an.
    Broker ändert gegenüber Aligned nur den simulierten Kontohebel. Goldmargin zeigt den gemessenen
    Marginanteil am Nominalwert, soweit erfasst. PF steht für Profitfaktor.</p>
    <h2>Gewinntrades gegenüber K10 Minutenschluss (Close10)</h2>
    <p>Ein Gewinntrade hat ein positives Nettoergebnis. Gleiche Einstiege stimmen in Minute, Modul,
    Richtung und Symbol überein. Neu im Plus und nicht mehr im Plus beziehen sich auf diese Paare.
    Die nächsten beiden Spalten zählen Gewinner ohne passenden Einstieg im jeweils anderen Profil.</p>
    <div><table><tr><th>Profil</th><th>Gewinner</th><th>Quote</th><th>Neu im Plus</th><th>Nicht mehr im Plus</th>
    <th>Nur Variante</th><th>Nur Close10</th><th>Δ Gewinner</th></tr>{win_changes(root)}</table></div>
    <p>Swing zieht bei K4 und K5 den Stopp nach einem Minutenschluss ab 1,5 R Gewinn auf 0,25 R nach.
    Turn verlangt bei K4 und K5 eine vorherige Bewegung von 1,5 R, mindestens 0,5 R am Minutenschluss
    und eine negative Trendbewertung aus M15 und H1. Der Stopp zieht dann auf 0,25 R nach.
    Stretch verlängert bei Gold im starken Trend nach 80 % des Zielwegs am Minutenschluss das Ziel
    einmalig auf 125 % und zieht den Stopp gleichzeitig auf 60 % des ursprünglichen Wegs nach.
    Step zieht den K7-Stopp ab einem Minutenschluss von 1,5 R auf 0,75 R nach.
    Fade prüft die Sicherung aus Half nur bei K11 mit neutraler oder negativer Trendbewertung.
    Mirror übernimmt die Sicherung ab 1 R von K10 Short für K10 Long. Half sichert bei K7, K10 und K11
    nach der Hälfte der regulären Haltedauer ab 0,5 R einen Gewinn von 0,1 R zuzüglich eines Kostenpuffers,
    sofern der Broker die Änderung zulässt. R bezeichnet den anfänglichen Stoppabstand.</p>
    <div><table><tr><th>Profil</th><th>Bessere Monate</th><th>Endsaldo relativ zu Close10</th>
    <th>Stärkster relativer Monat</th><th>Ohne diesen Monat</th></tr>{stability(root,CLOSE_STUDY)}</table></div>
    <p>Die letzte Spalte lässt den relativ stärksten Monat rechnerisch weg. Alle Profile
    wurden im selben Zeitraum entwickelt. Es liegt kein unabhängiger Test vor.</p>
    <details><summary>Monatsrenditen gegenüber Close10</summary><table>{month_table(root,CLOSE_STUDY)}</table></details>
    <h2>Vergleich mit Minutenwechsel (Clock)</h2>
    <p>Guard überspringt K7-Käufe, wenn die gemeinsame Trendbewertung von M15 und H1 negativ ist.
    Reversal lässt stattdessen K7-Käufe bei positiver Bewertung aus. Beide erlauben neutrale Bewertungen.
    Dawn erlaubt K7-Käufe nur vor 08 Uhr Brokerzeit. Diese Grenze stammt aus der Risikostaffel von K7.
    Die Filter wirken auch beim Wiedereinstieg. Die Signalpriorität bleibt unverändert.
    Swift zieht bei K7 mit Kostenquote bis 5,5 % den Stopp ab 0,5 R statt 0,75 R auf 0,25 R Gewinn nach, soweit ausführbar.
    Close10 prüft bei K10-Verkäufen, ob der letzte Briefkurs der abgeschlossenen Minute mindestens
    1 R Gewinn bestätigt, bevor der Stopp auf 0,25 R Gewinn nachzieht. Close7 prüft bei K7 beide
    Richtungen mit der bisherigen Schwelle von 0,75 oder 1 R. R bezeichnet den anfänglichen
    Abstand zum Stopp. Bereits gesetzte Stopps bleiben bestehen oder werden enger.</p>
    <div><table><tr><th>Profil</th><th>Bessere Monate</th><th>Endsaldo relativ zu Clock</th>
    <th>Stärkster relativer Monat</th><th>Ohne diesen Monat</th></tr>{stability(root,CLOCK_STUDY)}</table></div>
    <p>Die letzte Spalte lässt den relativ stärksten Monat rechnerisch weg. Der Verlauf wird dafür
    nicht neu simuliert. Alle Varianten wurden im selben Zeitraum entwickelt und getestet.</p>
    <details><summary>Monatsrenditen gegenüber Clock</summary><table>{month_table(root,CLOCK_STUDY)}</table></details>
    <p>Gleiche Einstiege stimmen in Minute, Modul, Symbol und Richtung überein. Bei diesen Paaren
    vergleicht die Tabelle die Ausstiegsminute.</p>
    <div><table><tr><th>Profil</th><th>Gemeinsam</th><th>Nur Clock</th><th>Nur Variante</th>
    <th>Anderer Ausstieg</th><th>Davon K7</th><th>Davon K10</th></tr>{changes(root,CLOCK_STUDY)}</table></div>
    <h3>K7-Käufe nach Einstiegszeit</h3>
    <p>Beiträge zum logarithmischen Kontowachstum in Brokerzeit. Pro Abschluss wird der Logarithmus
    des Verhältnisses von neuem zu vorherigem Saldo mit 100 multipliziert. Die Beiträge addieren sich.
    Die Zeitgrenze wurde nach Sichtung der Ergebnisse getestet. In Ultima zeigt Diagnose → Handelszeiten
    auch die Verkäufe und K10.</p>
    <div><table><tr><th>Profil</th><th>Vor 08 Uhr</th><th>Log-%</th><th>Ab 08 Uhr</th><th>Log-%</th></tr>
    {session_table(root)}</table></div>
    <h2>Was ändert sich gegenüber Pro?</h2>
    <p>Anchor verwendet für die Ausstiegsschwellen dieselbe Kursbasis wie bei der Berechnung von
    Stopp und Ziel. Clock zählt Minutenwechsel ab der Einstiegsminute und nutzt für die Gewinnsicherung
    ab 1,25 R den letzten gültigen Tick der abgeschlossenen Minute. Cycle kombiniert beide Regeln.</p>
    <p>Window wartet an Fünfminutengrenzen auf einen Goldspread wie in der Vorminute. Ab Sekunde fünf
    gilt der nächste verfügbare Kurs bis einschließlich Sekunde 15. OpenRisk setzt für bereits offene
    Positionen nur die noch ausstehende Ausführung am Stopp an. Die Gebührenreserve bleibt erhalten.
    Beide Versuche verwenden Pro als Ausgangspunkt. Early ergänzt Clock nach Handelspausen um die Prüfung
    von K6, K8, K9 und K11 mit aktuellen M1-, M5-, M15- und H1-Daten, auch wenn M30 oder H4 noch fehlen.</p>
    <div><table><tr><th>Profil</th><th>Bessere Monate</th><th>Endsaldo relativ zu Pro</th>
    <th>Stärkster relativer Monat</th><th>Ohne diesen Monat</th></tr>{stability(root,PRO_STUDY)}</table></div>
    <p>Die letzte Spalte vergleicht die übrigen 15 Monatsfaktoren ohne neue Simulation.
    Dezember 2026 enthält nur die Tage bis zum 11.12. Alle Varianten nutzen denselben Entwicklungszeitraum.</p>
    <details><summary>Monatsrenditen gegenüber Pro</summary><table>{month_table(root,PRO_STUDY)}</table></details>
    <h3>Ein- und Ausstiege gegenüber Pro</h3>
    <p>Ein Einstieg zählt als gleich, wenn Minute, Symbol, Modul und Richtung übereinstimmen.
    Die letzten drei Spalten zählen abweichende Ausstiegsminuten bei diesen gemeinsamen Einstiegen.
    Preise und Positionsgrößen können auch bei gleicher Minute abweichen.</p>
    <div><table><tr><th>Profil</th><th>Gemeinsam</th><th>Nur Pro</th><th>Nur Variante</th>
    <th>Anderer Ausstieg</th><th>Davon K7</th><th>Davon K10</th></tr>{changes(root, PRO_STUDY)}</table></div>
    <h2>Vergleich mit Wiedereinstieg (Second)</h2>
    <p>Levels setzt Gold-Stopps und Ziele anhand der Vorminute und eines Slippage-Puffers.
    Trend filtert K7-Long-Einstiege mit mehr als 1,5 ATR Abstand zum EMA20 im 15-Minuten-Chart.
    Quotes ergänzt Trend um die Auswertung der tatsächlichen Geld- und Briefkurse ab Einstieg.
    Fusion kombiniert Levels und Trend. Precision ergänzt Fusion um die Reihenfolge gleichzeitiger
    Goldsignale nach Kostenanteil und zieht den K9-Stop nach einer günstigen Bewegung von 1,5 R auf 0,25 R nach,
    sofern der Broker dies erlaubt. Combined ergänzt Fusion um den Tickverlauf aus Quotes. Pro verbindet Precision mit dieser Tickauswertung.</p>
    <div><table><tr><th>Profil</th><th>Bessere Monate</th><th>Endsaldo relativ zu Second</th>
    <th>Stärkster relativer Monat</th><th>Ohne diesen Monat</th></tr>{stability(root)}</table></div>
    <p>Die letzte Spalte vergleicht die Produkte der übrigen monatlichen Wachstumsfaktoren.
    Positionsgrößen und Drawdown werden dabei nicht neu simuliert. Diese nachträgliche Prüfung
    ersetzt keinen Test auf unabhängigen Daten.</p>
    <details><summary>Monatsrenditen gegenüber Second</summary><table>{month_table(root,STUDY)}</table></details>
    <h2>Welche Einstiege weichen ab?</h2>
    <p>Session dient als Ausgangspunkt. Slot begrenzt zusätzliche Positionen nach Szenario 21 der
    C++-Version. Außerhalb von K0 darf bei belegtem Platz nur K10 oder K7 mit höchstens 5 % Kostenquote
    und maximal 1 % bereits offenem Risiko hinzukommen. Spread verwendet auch bei K8, K9 und K11 den
    kleinsten positiven Spread der Vorminute und berücksichtigt ihn bei der K9-Bewertung.
    Entry kombiniert beide Änderungen. Second erlaubt nach einem Stop mit Verlust einen zweiten
    Einstieg in gleicher Richtung, sofern die letzten abgeschlossenen Kerzen ihn bestätigen.
    Das geplante Risiko ist auf das Restbudget und höchstens die Hälfte des ersten Budgets begrenzt.
    Fresh verlangt zusätzlich für K10, dass die letzte abgeschlossene Stundenkerze zum Zeitpunkt
    der geprüften Fünfminutenkerze weniger als eine Stunde zurücklag. Die Orderausführung nutzt weiterhin Brokerkurse.</p>
    <div><table><tr><th>Profil</th><th>Paare</th><th>Nur C++</th><th>Nur MT5</th>
    <th>Summe ohne Paar</th><th>Positionsregel abgelehnt</th><th>Rendite</th><th>Equity-DD</th></tr>
    {''.join(comparison)}</table></div>
    <ul>{"".join(second_rows)}</ul>
    <p>Dieser Abgleich ordnet US100-Modul 0 der C++-Version dem MT5-Modul 12 zu.
    Der ursprüngliche Vergleich nach unveränderter Modulnummer zählt ausschließlich Goldpaare.
    Die Zahl abgelehnter Signale umfasst auch Signale ohne C++-Einstieg. Einzelfälle stehen in Ultima
    unter Diagnose → Abweichungen.</p>
    <details><summary>Monatsrenditen gegenüber Session</summary>
    <p>Gebuchte Ergebnisse in Prozent des Monatseröffnungssaldos. Dezember 2026 endet am 11.12.</p>
    <table>{month_table(root,['Session',*[m for m in ticks.ENTRIES if m not in STUDY[1:]+PRO_STUDY[1:]]])}</table></details>
    <h2>K7 und K10 im direkten Vergleich</h2>
    <p>Alle fünf Profile simulieren 1:100. Broker ist die Ausgangsversion. Wick verwendet für K7 den
    kleinsten positiven Spread der abgeschlossenen Vorminute, Pattern für K10 und Both für beide.
    Session prüft zusätzlich K7 und K10 bei fehlender aktueller M30- oder H4-Kerze,
    wenn M1, M5, M15 und H1 aktuell sind, und halbiert das K7-Long-Budget zusätzlich von 8 bis vor 19 Uhr
    statt bei negativer Trendbewertung. Die beiden Änderungen wirken gemeinsam.
    Die Kostenquote nach C++-Vorbild beeinflusst den Filter, die K10-Risikostufe und die K7-Gewinnsicherung. Bei fehlenden Kursen gilt der aktuelle Spread.
    Die Ausführung erfolgt zu MT5-Kursen. Der geschätzte aktuelle Kostenanteil darf bei den geänderten
    Modulen höchstens 15 % betragen.</p>
    <div><table><tr><th>Profil</th><th>Modul</th><th>MT5-Trades</th><th>Gleiche Einstiege</th>
    <th>Referenzeinstiege am Kostenfilter abgelehnt</th><th>Beitrag in Log-%</th></tr>
    {''.join(focus)}</table></div>
    <p>Die Module teilen sich das Portfoliorisiko. Änderungen eines Moduls können daher auch die
    Ausführung anderer Signale beeinflussen.</p>
    <details><summary>Monatsrenditen im Vergleich</summary>
    <p>Gebuchtes Nettoergebnis in Prozent des Monatseröffnungssaldos. Dezember 2026 endet am 11.12.
    Die letzte Zeile zählt die Monate, in denen die jeweilige Variante besser als Broker abschnitt.
    Die Monate gehören zum selben Entwicklungszeitraum.</p>
    <table>{month_table(root)}</table>
    <p>Der relative Vorsprung von Both gegenüber Broker konzentriert sich auf Juli 2026.
    Multipliziert man nur die übrigen 15 monatlichen Wachstumsfaktoren, liegt Both rund 0,01 %
    und Pattern 3,46 % vor Broker. Das ist eine nachträgliche Rechnung ohne erneute Simulation
    der Positionsgrößen und des Drawdowns.</p></details>
    <h2>Was bewirkt der simulierte Hebel?</h2>
    <p>Bei 1:20 begrenzte das Marginbudget in 957 von 1.454 Messungen die rechnerische Positionsgröße.
    Bei 1:100 trat das in keiner von 1.449 Messungen auf. Die mittlere Goldmargin sank von 24,78 % auf 4,96 %.
    Erfasst wurden auch Signale, die später verworfen wurden. Der C++-Vergleichswert liegt bei rund 5,06 %.</p>
    <h2>Wo entsteht die Differenz?</h2>
    <p>Beim Profil Broker stehen 928 Paaren weitere 399 C++-Trades und 312 MT5-Trades ohne Gegenstück gegenüber.
    Auf die Trades ohne Gegenstück entfallen rund 70 % des Abstands beim logarithmischen Wachstum.
    Über alle Einstiege sind K7 und K10 die beiden Module mit dem größten Rückstand.</p>
    <p>Die folgenden Detailtabellen behalten die ursprünglichen Modulnummern bei. Gleich bedeutet identische Einstiegsminute, Richtung, Symbol und Modul. Preis, Größe und Ausstieg
    können abweichen. R ist das Nettoergebnis geteilt durch das jeweils geplante Anfangsrisiko.
    Die Modultabellen summieren je Trade 100 × ln(Saldo danach / Saldo davor).
    Diese Beiträge lassen sich addieren. Sie sind keine einfachen Renditeprozente und belegen keine Ursache.</p>
    {''.join(details)}
    <p>Alle Varianten wurden auf demselben historischen Zeitraum untersucht. Ein unabhängiger Test auf
    neuen Daten steht aus. Die Ergebnisse sind Simulationen und keine Prognose.</p></html>"""
    (root / 'Forschung.html').write_text(page, encoding='utf-8')


if __name__ == '__main__':
    build()
