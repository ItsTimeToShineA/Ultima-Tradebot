"""Compact paired MT5 results with execution attribution."""
import json
from .engine import HERE
from html import escape

def write():
    rows=json.loads((HERE/"waiting.json").read_text("utf8"))
    html=(HERE/"report.html").read_text("utf8").split("<h1>")[0]
    html+="<h1>Wartender M1-Retest · K10</h1><p>Nach einem Sweep oder Ausbruch über acht abgeschlossene M1-Vorperioden merkt sich K10 das Kursniveau. Innerhalb der nächsten sechs Minuten muss eine spätere Kerze das Niveau berühren und in Signalrichtung darüber schließen (bei Short spiegelbildlich). Ein Schlusskurs auf der falschen Seite, eine Datenlücke oder Fristablauf verwirft das Setup. Die bestehenden K10-Stopps, Positionsgrenzen, Gewinnziele und Handelszeiten gelten weiter.</p>"
    headers=["Beginn","Ende","Profil","Konto","Trades","Neue Signale","Zugeordnete Fills","Treffer %","CRV in R","Trades/Werktag","Max. DD %","Netto","Netto Kostenstress"]
    html+="<section><table><tr>"+"".join("<th>"+h+"</th>" for h in headers)+"</tr>"
    def fmt(x):return "–" if x is None else f"{x:.2f}".replace(".",",") if isinstance(x,float) else str(x)
    for r in rows:
        values=[r[k] for k in ("start","end","variant","account","trades","new_signals","matched_fills","win_pct","payoff_R","per_weekday","dd","net","stressed_net")]
        html+="<tr>"+"".join("<td>"+escape(fmt(x))+"</td>" for x in values)+"</tr>"
    html+="</table></section><p>1.500 je Konto und Lauf, Hebel 1:20, MT5-Modell 4. Zuordnung eines Fills über Modul, Signalrichtung und Brokerminute. CRV in R verwendet das gebuchte Ergebnis je Position relativ zu ihrem geplanten Anfangsrisiko. Zusätzlicher Kostenstress wie im ersten Pilotversuch.</p><h2>Wartezeiten der bestätigten Signale</h2>"
    for r in rows:
        if r["variant"]=="Wait6":html+="<p>"+r["start"]+" · "+(", ".join(f"{key} min ({v}×)" for key,v in sorted(r["confirmed"].items())) or "Keine Signale")+"</p>"
    html+="<p>Die beiden Juli-Fenster umfassen zusammen drei Werktage und verwenden das reduzierte Goldprofil. Die übrigen Zeiträume sind bekannte Entwicklungsdaten.</p></html>"
    (HERE/"waiting.html").write_text(html,"utf8")

if __name__=="__main__":write()
