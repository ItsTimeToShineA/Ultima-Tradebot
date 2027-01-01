"""Show realized, risk-normalized outcomes for actual supplemental K10 fills."""
from .engine import HERE
import json
from html import escape

def table(headers,rows):
    def fmt(x):
        if x is None:return "–"
        return f"{x:.2f}".replace(".",",") if isinstance(x,float) else escape(str(x))
    return "<section><table><tr>"+"".join("<th>"+h+"</th>" for h in headers)+"</tr>"+"".join(
        "<tr>"+"".join("<td>"+fmt(v)+"</td>" for v in row)+"</tr>" for row in rows)+"</table></section>"

def render():
    rows=json.loads((HERE/"split.json").read_text("utf8"))
    html=(HERE/"report.html").read_text("utf8").split("<h1>")[0]
    html+="<h1>K10 · Sweep und Ausbruch</h1><p>Je ein isolierter Signaltyp mit maximal 2, 6 oder 12 abgeschlossenen M1-Kerzen Wartezeit. Der erste gültige Rücklauf löst das Setup auf. Ein Schluss auf der falschen Seite, eine Kurslücke oder der Fristablauf verwirft es. Dynamik dient in jedem Fenster als Kontrolllauf.</p>"
    from .split_summary import summary
    combined,ages=summary()
    if len(rows)!=21:
        raise ValueError("Unvollständige MT5-Serie")
    html+="<p>Bei den Ausbrüchen lag das 12-Minuten-Limit bei Trefferquote und CRV vorn. Bei Sweeps erzielten sechs Minuten die höchste Trefferquote und zwei Minuten das höchste CRV. Die Limits erlauben frühere Einstiege. Die meisten Ausbruch-Retests im 12-Minuten-Lauf erfolgten schon nach einer Minute.</p><p>Im neuen Zeitfenster am 18. August wurde derselbe einzelne Ausbruch-Trade in zwei Varianten eröffnet und zum Testende mit −0,41 USD geschlossen. Für Sweeps gab es keine Ausführung. Die Rangfolge beruht daher auf März und April.</p>"
    def metrics_table(data):
        return table(["Gruppe","Fills","Treffer %","CRV in R"],[[k,v["n"],v["win"],v["crv"]] for k,v in data.items()])
    html+="<h2>März und April zusammen</h2>"+metrics_table(combined)
    html+="<details><summary>Beobachtete Retest-Minuten in beiden Monaten</summary>"+metrics_table(ages)+"</details>"
    for key,title in [("dev","März 2022"),("check","April 2022 · neuer Vergleich auf bekannten Kursdaten"),("fresh","18. August 2022 · bis 15:59 Uhr Brokerzeit")]:
        group=[r for r in rows if r["window"]==key]
        html+=f"<h2>{title}</h2>"
        values=[]
        for r in group:
            m=r["native"] if r["variant"]=="Dynamik" else r["retests"]
            values.append([r["variant"],m["n"],m["win"],m["crv"],r["trades"],r["net"],r["stressed_net"],r["dd"]])
        html+=table(["Variante","K10-Fills¹","Treffer %¹","CRV in R¹","Alle Trades","Netto USD","Kostenstress USD","Equity-DD %"],values)
        html+="<p>¹ Bei Dynamik sind dies die ursprünglichen K10-Trades. Bei den sechs Varianten zählen ausschließlich zugeordnete neue Retest-Fills. Netto und Drawdown beziehen sich auf das gesamte getestete Goldkonto.</p>"
    html+="<h2>Tatsächliche Wartezeit</h2><p>Diese Aufschlüsselung verwendet nur die 12-Minuten-Läufe. So wird derselbe Einstieg nicht aus mehreren Wartefenstern mehrfach gezählt. Treffer und CRV beruhen auf gebuchten Ergebnissen. Für das CRV wird jeder Gewinn oder Verlust durch das geplante Anfangsrisiko der ausgeführten Position geteilt. Ohne Gewinn oder Verlust ist das Verhältnis nicht bestimmbar.</p>"
    detail=[]
    for r in rows:
        if r["variant"].endswith("-12"):
            for age,m in r["ages"].items():detail.append([r["start"],r["variant"],age,m["n"],m["win"],m["crv"]])
    html+=table(["Beginn","Variante","Minuten bis Retest","Fills","Treffer %","CRV in R"],detail)
    html+="<p>Startkapital 1.500 USD, Hebel 1:20, echte Broker-Ticks. Das Augustfenster endet vor dem früheren Handelsstart um 16:00 Uhr. Frühere Indikatoren konnten Kurse dieses Tages als Vorhistorie nutzen. Ein einzelner Teilhandelstag reicht nicht für eine belastbare Schätzung der Trefferquote.</p></html>"
    (HERE/"split.html").write_text(html,"utf8")
if __name__=="__main__":render()
