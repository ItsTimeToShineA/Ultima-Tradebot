# Ultima V205 – Lernlabor

Der Forschungszweig ergänzt V203 Dynamik um eine automatische chronologische Auswertung. Der Expert Advisor und die Risikoregeln bleiben unverändert.

## Bedienung

- In Ultima unter **Forschung → V205 Lernlabor** öffnen. Alternativ `START_ULTIMA.bat V205`.
- **Bericht öffnen** lädt die letzte lokale Auswertung oder den mitgelieferten Bericht.
- **Neu lernen und auswerten** liest die vorhandenen MT5-Archive erneut, erstellt die Erfahrungsdatenbank und öffnet den aktualisierten Bericht.
- Ohne Oberfläche funktioniert `python -m SnowLab.V205.research`. Mit `--interval 3600` wiederholt der laufende Prozess die Archiv-Auswertung stündlich, bis er beendet wird. Er startet keine neuen MT5-Tests und sammelt keine Live-Kurse. Ein neues Training mit neu eingehenden Kandidaten erfordert eine entsprechende Datenquelle und einen erweiterten Import.
- Ausgabe standardmäßig in `Backtests/V205` mit `experience.sqlite`, `decisions.json`, `results.json` und `report.html`.
- Tests mit `python -m unittest SnowLab.V205.test_learning SnowLab.V205.test_research -v`.

Python 3.10+ genügt für den Offline-Code. Die Ultima-Oberfläche nutzt weiterhin ihre bestehenden Abhängigkeiten.

## Daten und Grenzen

Die Auswertung prüft Positionen, geplantes Geldrisiko, gebuchte Nettoergebnisse, Hebel und Kontostart gegen die MT5-Zusammenfassung. Aus dem Januar-2025-Fenster stammen 732 Trades. Aus dem Dezember-2025-Fenster werden nur die 996 Trades mit Einstieg ab Januar 2026 verwendet. Die beiden Konten haben unterschiedliche Vorhistorien. Wir simulieren keine durchgehende Kontokurve.

Die vier festen Filter lernen aus den bereits abgeschlossenen Kandidaten. Das Modulmodell unterscheidet Symbol und Modul, das Richtungsmodell zusätzlich Long und Short. Kontext verwendet außerdem die Brokerstunde, das geplante Chance-Risiko-Verhältnis und den Kostenindikator aus dem Fill. Marktposition lernt zusätzlich getrennt aus M15- und H1-Spannenposition und M15-Bewegungseffizienz, rekonstruiert aus vollständig abgeschlossenen M5-BID-Bars. M15 verlangt 20 aufeinanderfolgende vollständige Bars. H1 nutzt die letzten 20 vollständigen Bars innerhalb von 72 Stunden, die jüngste muss weniger als drei Stunden alt sein. So werden tägliche Handelspausen berücksichtigt. 1.352 Trades haben beide Merkmale. Fehlende Werte führen bei diesem Filter zu keiner Sperre. Das sind Informationen am Ausführungszeitpunkt. Für die spätere Verwendung vor Orderfreigabe müssen sie aus den vorab verfügbaren Signaldaten rekonstruiert werden. Verwendet werden mindestens 30 bekannte Ergebnisse für eine Sperre und eine Glättung von 30 Beobachtungen. Die Modelle sehen auch die späteren Ergebnisse ihrer abgelehnten Kandidaten. Die Regelvarianten werden getrennt ausgewertet. Das 2026-Ergebnis ist eine chronologische Prüfung auf bereits bekannten Entwicklungsdaten. Die eingefrorene 2027-Prüfung bleibt unangetastet.

Die historische Analyse ergibt Ende November 2026 für Dynamik +161,3708 R, für Kontext +156,4633 R. Kontext hat einen kleineren additiven Rückgang abgeschlossener R-Ergebnisse (9,4176 statt 11,5405 R). Bei einem zusätzlichen Abzug von 0,02 R pro Trade beträgt die Summe 142,1833 statt 141,4508 R. Marktposition erreicht 2026 +164,6631 R mit 911 Trades und 10,5984 R Rückgang gegenüber 996 Trades und 11,5405 R bei Dynamik. 2025 liegt Marktposition mit +22,3658 R unter den +24,4777 R der Referenz. Die Varianten sind noch keine neuen Portfoliotests. Insbesondere fehlen veränderte Positionsgrößen, verdrängte Signale und Margin-Wechselwirkungen.

Das Paarjournal bildet Originalrichtung und Gegenrichtung mit getrennten simulierten Ausstiegen ab. In einer zweiten, getrennten Auswertung lernt ein fester Filter aus den vergangenen Paarergebnissen, ob er Originalrichtung, Gegenrichtung oder Pause wählt. Die beiden Pfade müssen vollständig abgeschlossen sein. Ein Paar ohne passende Fill-Signalminute, Modul und Richtung ist ein möglicher verpasster Kandidat. Dies kann auch durch legitime Limits oder die Signalzuordnung bedingt sein. Paar-R und gebuchtes Netto-R haben unterschiedliche Berechnungen und werden nicht zusammengerechnet.

In der Paar-Simulation erreicht die Lernvariante 2025 +7,3405 R (Original −56,2936 R) und 2026 +227,4781 R (Original +154,3523 R). Die simultane Ausführbarkeit und Netto-Handelsprofitabilität sind noch nicht nachgewiesen. Die Software hat keine Regel für automatische Live-Freigabe.

Die Fehleranalyse zeigt Beobachtungen über verlorene Trades nach günstiger Bewegung und über Gewinnabgaben. Die MFE/MAE-Angaben sind die vorhandenen BID-Kerzen-Näherungen. Unbekannte Pfade bleiben leer. Ein Verlust oder eine Abgabe beweist keinen Fehler. Die Erfahrungsdatenbank speichert die ausgeführten Trades; die Paar-Simulation wird separat im Bericht ausgewertet.

## Nächste empirische Prüfung

Die ursprüngliche Richtung und den lernenden Paarfilter mit identischen Kosten und Portfoliogrenzen als getrennte MT5-Tester-Profile prüfen. Vorher die Ausführungssignale inklusive Ablehnungen sowie die Marktposition auf abgeschlossenen M15/H1/H4-Kerzen protokollieren. Erst dann darf ein Vergleich von Rendite, Equity-Drawdown und Tradeanzahl als Ergebnis einer neuen Handelsstrategie betrachtet werden. Die lokale Oberfläche wurde im Code ergänzt; der Windows-Start und neue Ticktests sind in der Linux-Umgebung nicht ausführbar.
