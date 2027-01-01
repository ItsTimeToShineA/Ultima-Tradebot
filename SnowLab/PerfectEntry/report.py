"""Build the compact pilot report from complete, verified local archives."""
from html import escape
import json
from .engine import HERE,CONFIGS

def write(second=False):
    rows=json.loads((HERE/("round2.json" if second else "progress.json")).read_text("utf8"))
    def fmt(x):
        return "–" if x is None else f"{x:.2f}".replace(".",",")
    html="""<!doctype html><html lang="de"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>Ultima · Perfect Entry V1</title><style>body{font:16px/1.5 system-ui;color:#183346;background:#f5f8fa;margin:4%;max-width:1180px}table{background:white;border-collapse:collapse;font-variant-numeric:tabular-nums}th,td{padding:9px;text-align:right;border-bottom:1px solid #d5e0e5}th{background:#173849;color:white}td:first-child{text-align:left}section{overflow:auto}p{max-width:90ch}</style><h1>Perfect Entry V1</h1><p>Lokaler MT5-Einstiegsvergleich mit 1.500 Kontoeinheiten je Lauf und Hebel 1:20. Die unveränderte Handelslogik von Dynamik bildet die Referenz. M1-4 und M1-8 prüfen bestehende Signale auf Sweep, Retest oder Momentum. K10-Retest ergänzt Einstiege nach einem Ausbruch und bestätigten Rücklauf im M15-Trend.</p><section><table><tr>"""
    if second:
        html=html[:html.index("<h1>")]+"<h1>Perfect Entry V1 · Zweite Runde</h1><p>M1-Trend verlangt EMA-Trendbestätigung und Ausbruch oder Retest. M1-Sweep verlangt die Rückeroberung einer über acht Vorperioden gebildeten Liquiditätsmarke und einen positiven Kerzenkörper in Signalrichtung. Beide Filter prüfen bestehende Signale. Referenz ist Dynamik.</p><section><table><tr>"
    if not second and (HERE/"round2.json").exists():
        html=html.replace("<section><table><tr>",'<p><a href="round2.html">Zweite Forschungsrunde öffnen</a></p><section><table><tr>',1)
    if not second and (HERE/"waiting.json").exists():
        html=html.replace("<section><table><tr>",'<p><a href="waiting.html">MT5-Vergleich mit wartendem Retest</a></p><section><table><tr>',1)
    if not second and (HERE/"split.json").exists():
        html=html.replace("<section><table><tr>",'<p><a href="split.html">K10 · Sweep und Ausbruch nach Wartezeit</a></p><section><table><tr>',1)
    if not second and (HERE/"quality.html").exists():
        html=html.replace("<section><table><tr>",'<p><a href="quality.html">K10 · Retest-Qualität im EUR-Portfolio</a></p><section><table><tr>',1)
    if not second and (HERE/"factors.html").exists():
        html=html.replace("<section><table><tr>",'<p><a href="factors.html">K10 · Einzelmerkmale und Kombinationen</a></p><section><table><tr>',1)
    if not second and (HERE/"phase.html").exists():
        html=html.replace("<section><table><tr>",'<p><a href="phase.html">Perfect Entry V3 · Marktphasen bei K10</a></p><section><table><tr>',1)
    if not second and (HERE/"impulse.html").exists():
        html=html.replace("<section><table><tr>",'<p><a href="impulse.html">Perfect Entry V2 · K10-Impulsvergleich</a></p><section><table><tr>',1)
    if not second and (HERE/"depth.html").exists():
        html=html.replace("<section><table><tr>",'<p><a href="depth.html">K10 · Kursverlauf, tiefere und spätere Retests</a></p><section><table><tr>',1)
    if not second and (HERE/"liquidity.html").exists():
        html=html.replace("<section><table><tr>",'<p><a href="liquidity.html">K10 · Liquidität, Fehlausbruch, Strukturbruch und Retest</a></p><section><table><tr>',1)
    cols=["Stichprobe","Variante","Trades","Treffer %","CRV Geld","CRV in R","Trades/Werktag","Max. DD %","Netto","Kostenstress netto","Neue Signale"]
    html+="".join("<th>"+h+"</th>" for h in cols)+"</tr>"
    for r in rows:
        stage={"train":"März 2022 · Gold USD","portfolio":"März 2025 · Portfolio EUR","validation":"08.–17.08.2022 · Gold USD" if second else "19.–30.09.2022 · Gold USD"}[r["window"]]
        values=[stage,r["variant"],r["trades"],fmt(r["win_pct"]),fmt(r["payoff"]),fmt(r["payoff_R"]),fmt(r["per_weekday"]),fmt(r["dd"]),fmt(r["net"]),fmt(r["stressed_net"]),r["new_signals"]]
        html+="<tr>"+"".join("<td>"+escape(str(v))+"</td>" for v in values)+"</tr>"
    html+="""</table></section><p>Das realisierte CRV ist der durchschnittliche gewonnene Geldbetrag geteilt durch den durchschnittlichen verlorenen Geldbetrag je geschlossener Position, einschließlich gebuchter Kosten. Das CRV in R normiert vorher jedes Nettoergebnis auf seinen beim tatsächlichen Einstieg protokollierten Risikobetrag. Spreads stammen aus den Broker-Ticks. Der Kostenstress zieht zusätzlich acht Kontoeinheiten je gehandeltem Gold-Lot bzw. zwei je Index-Lot ab. Die Frequenz zählt alle Wochentage im Fenster einschließlich Tagen ohne Trade.</p><p>Auswahl vor der Validierung nach der Summe der auf Startkapital normierten Ergebnisse unter Kostenstress bei mindestens drei Trades je Entwicklungsfenster. Das separate Validierungsfenster war bei der Auswahl gesperrt. Die Goldtests verwenden aufgrund der historischen Datenabdeckung weniger Module. Die Jahresrendite bleibt offen, da der Pilot nur kurze Zeiträume untersucht.</p><details><summary>Ausgeführte Positionen je Modul</summary><section><table><tr><th>Fenster</th><th>Variante</th>"""
    html+="".join(f"<th>K{k}</th>" for k in range(13))+"</tr>"
    for r in rows:
        html+=f"<tr><td>{r['window']}</td><td>{r['variant']}</td>"+"".join(f"<td>{r['modules'][f'K{k}']}</td>" for k in range(13))+"</tr>"
    (HERE/("round2.html" if second else "report.html")).write_text(html+"</table></section></details></html>","utf8")

if __name__=="__main__":
    write()
    if (HERE/"round2.json").exists():write(True)
