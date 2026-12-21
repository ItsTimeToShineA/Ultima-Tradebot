"""Standalone annual report. Values are read from reconciled MT5 deals."""
from statistics import median
from . import desk,phase,heritage

def number(n):
    return f'{n:,.2f}'.translate(str.maketrans(',.','.,'))

def chart(key):
    a,b=phase.YEARS[key]
    traces=[]
    for model in ('Radar','Dynamik'):
        months=desk.load(phase.folder(key,model))[2]
        traces.append([1500]+[float(v[3]) for v in months.values()])
    low,high=min(map(min,traces)),max(map(max,traces))
    span=max(high-low,1)
    def y(v):return 180-150*(v-low)/span
    def line(values,color):
        points=' '.join(f'{90+62*i},{y(v):.2f}' for i,v in enumerate(values))
        return f'<polyline points="{points}" stroke="{color}" stroke-width="3" fill="none"/>'
    labels=''.join(f'<text x="{90+62*i}" y="208" text-anchor="middle">{m[5:]}/{m[2:4]}</text>' for i,m in enumerate(months,1))
    return f"""<svg viewBox="0 0 885 220" role="img" aria-label="Monatssalden von Radar und Dynamik in Euro">
    <text x="0" y="34">{number(high)}</text><text x="0" y="184">{number(low)}</text>
    <path d="M90 {y(1500)} H834" stroke="#7186a4" stroke-dasharray="4 5"/>
    {line(traces[1],'#ffbc74')}{line(traces[0],'#63e1c6')}{labels}</svg>"""

def render():
    years=[]
    cards=[]
    for key,(a,b) in phase.YEARS.items():
        r=phase.result(key)
        d=phase.result(key,'Dynamik')
        years.append((r,d))
        rows=''.join(f'<tr><td>{name}</td><td>{route}</td><td>{s}</td><td>{p}</td><td>{n}</td><td>{w}</td><td>{number(net)}</td></tr>'
                     for name,route,s,p,n,w,net in phase.breakdown(key))
        profiles=[('Radar',r),('Dynamik',d)]
        if key in phase.CONTROLS:
            profiles.extend((m,phase.result(key,m)) for m in (*phase.MODELS[2:],'Momentum20','Trail','Sichern'))
            if phase.folder(key,'Ausbruch').exists():profiles.append(('Ausbruch',phase.result(key,'Ausbruch')))
        results=''.join(f'<tr><td>{name}</td><td>{number(x[0])} %</td><td>{number(x[5])}</td><td>{number(x[1])} %</td><td>{x[2]}</td><td>{number(100*x[3]/x[2])} %</td><td>{x[4]}</td><td>{number(x[6])}</td><td>{number(x[7])}</td></tr>' for name,x in profiles)
        cards.append(f"""<details {'open' if key=='01' else ''}><summary>
        <span>{a:%d.%m.%Y} – {b:%d.%m.%Y}</span><b>Radar {number(r[0])} %</b><em>Dynamik {number(d[0])} %</em>
        <span>{'Ziel erreicht' if r[-1] else 'Unter Ziel'}</span></summary>
        <section><h3>Saldo zum Monatsende in Euro</h3>{chart(key)}
        <div><table><tr><th>Profil</th><th>Rendite</th><th>Endsaldo €</th><th>Max. DD</th><th>Trades</th><th>Treffer</th><th>Verlustserie</th><th>+2 % R €</th><th>Ohne Top 2 €</th></tr>{results}</table></div>
        <h3>Radar nach Marktphase beim Einstieg</h3><div><table><tr><th>Phase</th><th>Strategie</th><th>Signale</th><th>Freigaben</th><th>Trades</th><th>Gewinner</th><th>Netto €</th></tr>{rows}</table></div>
        </section></details>""")
    returns=[(r[5]-1500)/15 for r,d in years]
    tiles=[('Ziel +1.200 %',f'{sum(r[-1] for r,d in years)} / 12'),('Radar vor Dynamik',f'{sum(r[5]>d[5] for r,d in years)} / 12'),
           ('Tief',number(min(returns))+' %'),('Median',number(median(returns))+' %'),('Hoch',number(max(returns))+' %')]
    page="""<!doctype html><html lang="de"><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
    <title>Ultima · Jahrescheck Radar</title><style>
    *{box-sizing:border-box}body{margin:auto;max-width:1060px;background:#09121f;color:#eaf2ff;font:16px/1.5 system-ui;padding:4vw 2vw}
    h1{font-size:clamp(28px,5vw,46px);margin:12px 0}h3{font-size:16px}p,small,text{color:#b4c6dc;fill:#b4c6dc}text{font-size:12px}
    header,b,strong{color:#63e1c6}em{color:#ffbc74;font-style:normal}summary,main{display:flex;flex-wrap:wrap;justify-content:space-between;gap:12px}
    main{margin:28px 0}article{flex:auto;background:#182941;padding:14px;border-radius:10px}strong{display:block;font-size:22px}
    details{background:#101f31;margin-bottom:8px;border-radius:9px}summary,section{padding:16px}summary{cursor:pointer;font-variant-numeric:tabular-nums}
    summary:hover,details[open] summary{background:#1a304a}summary:before{content:'＋'}details[open] summary:before{content:'−'}
    table{width:100%;border-collapse:collapse;font-size:14px}td,th{padding:9px;text-align:right;white-space:nowrap;border-bottom:1px solid #273952}
    td:first-child,th:first-child{text-align:left}th{color:#a7bfdd}div{overflow:auto}svg{width:100%}
    @media print{body{background:white;color:black}details,article{break-inside:avoid;background:white}}
    </style><header>ULTIMA &nbsp; / &nbsp; MT5 &nbsp; / &nbsp; OANDA TMS</header>
    <h1>Radar im Jahresvergleich</h1>
    <p>Jeder Lauf startet mit 1.500 € ohne Einzahlungen. Testhebel 1:20, echte Brokerticks. Für +1.200 % müsste der Endsaldo jedes Mal 19.500 € erreichen. Benachbarte Fenster teilen elf Monate.</p><main>"""
    page+=''.join(f'<article><small>{label}</small><strong>{value}</strong></article>' for label,value in tiles)
    page+='</main><p>Zeile aufklappen für Monatsverlauf, Risiko und Einzelergebnisse. Die gestrichelte Linie markiert 1.500 €.</p>'+''.join(cards)
    page+="""<h3>Was blieb vom ursprünglichen V203-Ergebnis?</h3>
    <p>Die Referenz vom 01.09.2025 bis 11.12.2026 lief länger als zwölf Monate. Mit 5.000 € Start ergaben sich +10.258,99 % im C++-Minutenmodell und +6.578,76 % für Dynamik in MT5. 1.120 Einstiege stimmen nach Minute, Symbol, Modul und Richtung überein. Unter den vier Kernmodulen sind es 109.</p>
    <p>Die folgende Tabelle zeigt das mittlere Nettoergebnis pro Trade geteilt durch dessen geplantes Risiko R. K0 ist im Kern enthalten. Diese Gruppen stammen aus der Rückschau.</p>
    <div><table><tr><th>Test</th><th>K0</th><th>Kern (K0, 1, 2, 8)</th><th>K7, 10, 11</th></tr>"""
    for name,trades in heritage.samples():
        page+='<tr><td>'+name+'</td>'
        for group in heritage.GROUPS.values():
            n,_,_,_,avg,_=heritage.metrics(trades,group)
            page+=f'<td>{number(avg)} R ({n})</td>'
        page+='</tr>'
    page+='</table></div>'
    page+='<h3>Dynamik in zwölf überlappenden Jahresfenstern</h3><div><table><tr><th>Modul</th><th>Aktiv</th><th>Positiv in €</th><th>Positiv in R</th><th>Positiv ohne Top 2 in R</th><th>Min. Ø R</th><th>Max. Ø R</th></tr>'
    for name,group in [('Kern',heritage.GROUPS['Kern']),*[(desk.strategy(k),(k,)) for k in range(13)]]:
        active,cash,pos,trim,lo,hi=heritage.stability(group)
        page+=f'<tr><td>{name}</td><td>{active}</td><td>{cash}</td><td>{pos}</td><td>{trim}</td><td>{number(lo)}</td><td>{number(hi)}</td></tr>'
    page+='</table></div><p>Unterschiedliche Positionsgrößen können das Vorzeichen des Euro-Ergebnisses gegenüber dem Ergebnis in R ändern. Die Zahlen messen die tatsächlich ausgeführten Trades im Gesamtportfolio.</p>'
    page+="""<h3>Wie die Umschaltung funktioniert</h3>
    <p>Radar teilt die absolute Kursänderung über 16 abgeschlossene M15-Intervalle durch die Summe der absoluten Einzeländerungen.
    Bei höchstens 0,20 lässt der Filter nur bestätigte Umkehrsignale am Rand zu. Ab 0,35 verlangt er einen Impuls in Trendrichtung.
    Dazwischen gelten die bisherigen Dynamik-Regeln. US100 behält K12. Die Einordnung bezieht sich auf Goldsignale nach den Vorprüfungen.</p>
    <p>In den drei Kontrollläufen mit Start im Januar, Juli und Dezember verzichtet RadarPause auf Gold-Einstiege im Seitwärtsmarkt. Kern lässt dort und in Trendphasen die ursprünglichen K0-, K1-, K2- und K8-Einstiege nach den bisherigen Prüfungen zu. Momentum20 halbiert bei Dynamik das K7-Risikobudget gegen den 20-Tage-Trend. Trail testet einen volatilitätsabhängigen Ausstieg. Sichern zieht für K7, K10 und K11 den Stopp früher nach. Alle Zusatzvarianten sind explorativ.</p>
    <p>Max. DD ist der größte relative Equity-Rückgang im jeweiligen Test. Die Monatskurven zeigen gebuchte Salden.
    +2 % R zieht zusätzlich 2 % des geplanten Geldrisikos je Position vom Nettogewinn ab. Ohne Top 2 entfernt die beiden größten Gewinne.
    Beide Nachrechnungen lassen spätere Positionen unverändert. Die Zeiträume umfassen bekannte Daten und liefern keine unabhängige Renditeprognose.</p></html>"""
    (phase.ROOT/'Jahrescheck.html').write_text(page,encoding='utf-8')

if __name__=='__main__':render()
