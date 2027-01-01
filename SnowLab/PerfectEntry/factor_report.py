"""Report screening and new account runs separately."""
from .confirm import ranking, fills, HERE, json, label
from .split_report import table

def render():
    screening,selected=ranking()
    rows=json.loads((HERE/"confirm.json").read_text())
    names=["Dynamik","F0"]+[f"F{i}" for i in selected]
    if [(r["window"],r["variant"]) for r in rows]!=[(w,n) for w in ("july","morning") for n in names]:
        raise ValueError("Serie unvollständig")
    header=(HERE/"report.html").read_text("utf8").split("<h1>")[0]
    html=header+"""<h1>K10 · Sechs Minuten nach dem Sweep</h1>
<p>Im ersten Schritt wurden 40 zusätzliche Sweep-Trades aus zwei MT5-Läufen mit echten Ticks im Mai und Juni 2025 nach Merkmalen gefiltert. Der zweite Schritt startete für jeden Finalisten ein eigenes MT5-Konto mit Dynamik als Referenz. Dadurch können auch andere Signale zum Zug kommen. Je Lauf 1.500 Kontoeinheiten und Hebel 1:20.</p>
<p>Jede Kombination verlangt alle genannten Merkmale. Die Auswahl verlangt mindestens drei Ausführungen in jedem Entwicklungsmonat. Jeweils für Einzelmerkmale und Kombinationen wurden die beste Summe in R im schlechteren Monat sowie die höchsten Trefferquoten und CRVs einschließlich Gleichständen ausgewählt. Die Rendite einzelner Trades in R ist ihr gebuchtes Nettoergebnis geteilt durch das beim Einstieg geplante Risiko.</p>"""
    for key,title in [("july","Juli 2025 · EUR-Portfolio"),("morning","7. Juli 2022 bis 12:59 Uhr · Gold in USD")]:
        values=[]
        for r in rows:
            if r["window"]!=key:continue
            n=r["variant"]
            m=r["native"] if n=="Dynamik" else r["retests"]
            samples=fills(r)
            if n!="Dynamik":
                mask=int(n[1:])
                assert all(bits&mask==mask for bits,_,_ in samples)
                n=label(mask) or "Sweep pur"
            values.append([n,m["n"],m["win"],m["crv"],r["trades"],r["net"],r["stressed_net"],r["dd"]])
        html+="<h2>"+title+"</h2>"+table(["Profil","K10¹","Treffer %¹","CRV¹","Trades gesamt","Netto","Kostenstress","Max. DD %"],values)
    html+="""<p>¹ Dynamik zeigt native K10-Positionen. Für Varianten zählen ausschließlich neue Sweep-Retests. Die letzten vier Spalten beziehen sich auf das gesamte Konto. Stress zieht zusätzlich acht Kontoeinheiten je Gold-Lot bzw. zwei je Index-Lot ab. Ein Strich steht für fehlende Trades oder ein mangels Gewinn oder Verlust undefiniertes CRV.</p>
<p>Die Julidaten 2025 sind aus früheren Studien bekannt. Das kurze Juli-Fenster 2022 endet vor dem früheren Handelsstart um 13 Uhr. Historische Vorlaufkerzen können in älteren Tests als Indikatordaten enthalten sein. Offene Positionen werden zum Testende abgerechnet.</p>
<h2>Vorprüfung · Mai und Juni 2025</h2><p>Die Zahlen beruhen auf Teilmengen der gleichen Ausgangstrades. Der ungefilterte Sweep dient als Vergleich. Sortierung nach Anzahl der Merkmale. Die Spalte „Schwächerer Monat“ gibt die niedrigere der beiden monatlichen R-Summen an.</p>"""
    data=[]
    for r in sorted(screening,key=lambda r:r["id"].bit_count()):
        data.append([r["label"],*r["counts"],r["win"],r["crv"],r["total"],r["score"] if min(r["counts"]) else None,"Ja" if r["id"] in selected else "–"])
    html+=table(["Merkmale","Mai","Juni","Treffer %","CRV","Summe R","Schwächerer Monat","Finalist"],data)
    html+="""<h2>Merkmale</h2><ul><li>Impuls · Körper der Sweep-Kerze ≥ 0,5 ATR in Signalrichtung und Rücklauf binnen drei Minuten.</li><li>Tiefe · Eindringen über das Niveau höchstens 0,25 ATR.</li><li>Kerze · Schluss im äußeren Viertel und stützender Docht ≥ ein Drittel oder Körper ≥ die halbe Spanne.</li><li>Trend · M5 und M15 stimmen überein. M15 ist bereits Pflicht.</li><li>Platz · Extrem der vorigen 24 M5-Kerzen überschritten oder mindestens zwei Stoppdistanzen Platz.</li></ul></html>"""
    (HERE/"factors.html").write_text(html,"utf8")

if __name__=="__main__":render()
