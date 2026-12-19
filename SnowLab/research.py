"""Build the standalone V203 comparison from validated local archives."""
from . import lab, ticks
from statistics import mean
from .growth import growth


def fmt(value):
    return f'{value:,.2f}'.translate(str.maketrans(',.', '.,'))


def build():
    root = lab.ROOT / 'SnowLab'
    rows = []
    details = []
    for model in reversed(ticks.PROFILES):
        folder = root / 'archive' / model
        s, orders = lab.validate(folder, lab.key(model, 5000, *lab.FULL))
        groups = growth(folder)
        profit = float(s['profit'])
        margin = fmt(float(s['gold_margin_pct'])) + ' %' if 'gold_margin_pct' in s else '–'
        rows.append(f"""<tr><th>{model}</th><td>1:{int(float(s['leverage']))}</td>
        <td>{fmt(float(s['risk_scale']))}</td><td>{fmt(5000+profit)}</td>
        <td>{fmt(profit/50)} %</td><td>{fmt(float(s['equity_dd_pct']))} %</td>
        <td>{fmt(float(s['profit_factor']))}</td><td>{len(orders)}</td>
        <td>{s['matches']}</td><td>{margin}</td></tr>""")
        pairs = ticks.diagnostics(folder, 'Tradepaare')[1:]
        if len(pairs) != int(s['matches']):
            raise ValueError(f'Unvollständige Handelspaare für {model}')
        pair_info = []
        for label, sample in [('Alle', pairs), ('K7', [r for r in pairs if r[1]=='7']),
                              ('Übrige', [r for r in pairs if r[1]!='7'])]:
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
    page = f"""<!doctype html><html lang="de"><meta charset="utf-8">
    <meta name="viewport" content="width=device-width, initial-scale=1"><title>Ultima · V203</title>
    <style>body{{background:#101921;color:#e5efef;font:16px/1.6 system-ui;margin:4% auto;padding:0 3%;max-width:1180px}}
    h1,h2,summary{{color:#70e1c4}}div,details{{overflow:auto}}table{{width:100%;border-collapse:collapse;font-variant-numeric:tabular-nums}}
    th,td{{padding:9px;text-align:right;border-bottom:1px solid #354450;white-space:nowrap}}
    tr:hover,details{{background:#192733}}tr>*:first-child{{text-align:left}}details{{padding:12px;margin:6px 0}}
    summary{{cursor:pointer}}strong{{color:#f4cd7a}}p{{max-width:90ch}}</style>
    <header>ULTIMA &nbsp; / &nbsp; SNOW5 V203 &nbsp; / &nbsp; 01.09.2025 – 11.12.2026</header>
    <h1>V203 im MT5-Strategietester</h1>
    <p>Startkapital 5.000 EUR · OANDA · MT5 meldet 100 % echte Ticks.
    Die C++-Referenz auf Minutenbasis endet bei <strong>517.949,70 EUR (+10.258,99 %)</strong>
    mit 1.327 Trades und 16,12 % maximalem Drawdown.</p>
    <div><table><tr><th>Profil</th><th>Hebel</th><th>Faktor</th><th>Saldo €</th><th>Rendite</th>
    <th>Equity-DD</th><th>PF</th><th>Trades</th><th>Gleich</th><th>Goldmargin</th></tr>
    {''.join(rows)}</table></div>
    <p>F100 erhöht ausschließlich den Risikofaktor von K9 auf 1,00. Priority priorisiert Goldsignale.
    Aligned nähert unter anderem Ausstiege, Zeitfilter und Risikoberechnung an C++ an.
    Broker ändert gegenüber Aligned nur den simulierten Kontohebel. Goldmargin zeigt den gemessenen
    Marginanteil am Nominalwert, soweit erfasst. PF steht für Profitfaktor.</p>
    <h2>Was bewirkt der simulierte Hebel?</h2>
    <p>Bei 1:20 begrenzte das Marginbudget in 957 von 1.454 Messungen die rechnerische Positionsgröße.
    Bei 1:100 trat das in keiner von 1.449 Messungen auf. Die mittlere Goldmargin sank von 24,78 % auf 4,96 %.
    Erfasst wurden auch Signale, die später verworfen wurden. Der C++-Vergleichswert liegt bei rund 5,06 %.</p>
    <h2>Wo entsteht die Differenz?</h2>
    <p>Beim Profil Broker stehen 928 Paaren weitere 399 C++-Trades und 312 MT5-Trades ohne Gegenstück gegenüber.
    Auf die Trades ohne Gegenstück entfallen rund 70 % des Abstands beim logarithmischen Wachstum.
    Über alle Einstiege sind K7 und K10 die beiden Module mit dem größten Rückstand.</p>
    <p>Gleich bedeutet identische Einstiegsminute, Richtung, Symbol und Modul. Preis, Größe und Ausstieg
    können abweichen. R ist das Nettoergebnis geteilt durch das jeweils geplante Anfangsrisiko.
    Die Modultabellen summieren je Trade 100 × ln(Saldo danach / Saldo davor).
    Diese Beiträge lassen sich addieren. Sie sind keine einfachen Renditeprozente und belegen keine Ursache.</p>
    {''.join(details)}
    <p>Alle Varianten wurden auf demselben historischen Zeitraum untersucht. Ein unabhängiger Test auf
    neuen Daten steht aus. Die Ergebnisse sind Simulationen und keine Prognose.</p></html>"""
    (root / 'Forschung.html').write_text(page, encoding='utf-8')


if __name__ == '__main__':
    build()
