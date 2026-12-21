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

## V205 im MT5-Strategietester

Das neue Tester-Lernmodul nutzt die vorhandene tickbasierte Paar-Simulation direkt im Expert Advisor. Jeder zulässige ursprüngliche Goldkandidat startet weiterhin die simulierten Original- und Gegenrichtungspfade. Sobald beide Pfade beendet sind, wird ihr R-Ergebnis gespeichert. Erst ab der nächsten beobachteten Sekunde darf es einen späteren Einstieg beeinflussen. Der Lernstand startet für jeden MT5-Lauf leer. Nächste Entscheidungen werden nach Modul und ursprünglicher Richtung aus den Mittelwerten der letzten vollständig bekannten Paarergebnisse abgeleitet (alle bisherigen Beobachtungen, mindestens 30). Gleichstände bevorzugen die Originalrichtung.

Acht Profile bleiben separat:

| Profil | Verhalten |
|---|---|
| Dynamik | Unveränderter ursprünglicher EA |
| Beobachten | Lernt und protokolliert Entscheidungen; führt stets die ursprüngliche Regel aus |
| Pause | Pausiert auch dort, wo die Gegenrichtung historisch besser war |
| Richtung | Prüft Originalrichtung, Gegenrichtung oder Pause; ein Richtungswechsel wird erneut durch alle ursprünglichen Orderprüfungen geführt |
| MarktPause | Pause unter Berücksichtigung der aktuellen M15/H1-Marktposition |
| MarktRichtung | Original, Gegenrichtung oder Pause unter Berücksichtigung der Marktposition |
| AktuellPause | Pause anhand der letzten 60 abgeschlossenen Paarergebnisse |
| AktuellRichtung | Original, Gegenrichtung oder Pause anhand der letzten 60 abgeschlossenen Paarergebnisse |  

Die Marktmodelle bilden acht Kontexte aus M15- und H1-Spannenposition (unter/über der Mitte) und M15-Bewegungseffizienz (unter/ab 0,35). Nur vollständig abgeschlossene M5-Gruppen werden herangezogen. Das Kontextmodell benötigt mindestens 15 abgeschlossene Beobachtungen in demselben Kontext und 30 auf Modulebene. Die Kontextsummen werden mit 30 Beobachtungen des übergeordneten Modul-Richtungs-Mittelwerts geglättet. Wenn die Historie oder abgeschlossene Kerzen fehlen, bleibt die Entscheidung beim allgemeinen Modell.

Die Aktuell-Varianten begrenzen ihr Gedächtnis auf die jüngsten 60 vollständig bekannten Paarergebnisse **je Modul und ursprünglicher Richtung**. Damit können sich ältere Ergebnisse aus dem Lernstand entfernen. Die ersten 29 Beobachtungen bleiben eine Lernphase. Ergebnisse einer laufenden Sekunde werden auch bei der Ringstruktur erst in einer späteren Sekunde verfügbar. Die Prüfgrenzen wurden für diesen Vergleich festgelegt; weitere Fenster bleiben zur Überprüfung erforderlich.

Der Richtungswechsel verwendet den Abstand und das Zielverhältnis des ursprünglichen Paares als Ausgangspunkt. Die Broker-Rundung, Spread- und Kostenprüfungen, die Richtungsregeln, Konflikte, Positionsgrößen und Margin-Limits können die neue Order ablehnen oder verändern. Es gibt keine automatische zweite Richtungsumkehr. Bei begrenzten Wiedereinstiegen nach einem Verluststopp bleibt die ursprüngliche Richtung bestehen. US100/K12 bleibt unverändert. Damit kann eine lernende Richtungsentscheidung nicht unmittelbar mit der theoretischen Paar-Rendite gleichgesetzt werden.

**Bedienung:** In Ultima im V205 Lernlabor das Fenster wählen und **MT5-Vergleich starten** klicken. Standardmäßig laufen Dynamik, Beobachten, Pause, Richtung und AktuellRichtung. Die Option **Alle 8 Profile** ergänzt die übrigen Varianten. Unter **Paarvergleich** ist die historische Vorprüfung abrufbar. Alternativ im Projektordner unter Windows bei geschlossenem MT5:

```powershell
py -3.13 -m SnowLab.V205.mt5 --window 01
py -3.13 -m SnowLab.V205.mt5 --window 12
```

Fenster 01 ist Januar–Dezember 2025, Fenster 12 Dezember 2025–November 2026. Sie überlappen um einen Monat. Jedes Profil startet mit 1.500 EUR, 1:20, ohne Einzahlungen und mit echten Ticks im bisherigen OANDA-MT5-Setup. Beobachten dient als Kontrolle, um festzustellen, ob das reine Protokollieren Dynamik verändert. Die Testergebnisse werden mit Quellenfingerabdruck archiviert. Bei unveränderten Quellen werden bereits verifizierte Ergebnisse wiederverwendet. Auswertbare neue Tests erscheinen unter `Backtests/V205/MT5/<Fenster>`. Ein Misslingen der Kontrolle wird im Bericht ausgewiesen. Einzelne fertiggestellte Tests bleiben gespeichert.

Die Python-Auditprüfung rekonstruiert aus den Zeitstempeln der Lernereignisse jede Entscheidung und gleicht alle gültigen Lernpaare mit dem Paarjournal ab. Kein Ergebnis aus derselben Sekunde darf in den Lernstand gelangen. Der EA wird in einer temporären Kopie verändert; die ursprünglichen V203-Dateien und die eingefrorene 2027-Prüfung bleiben unverändert. Der vorhandene EA verweigert Betrieb außerhalb des Strategietesters, einschließlich Chart- und Echtgeldbetrieb.

### Vorprüfung mit archivierten Paaren

[Interaktiver Paarvergleich](pair_benchmark.html) · [Ergebnisse der Paar-Vorprüfung](pair_benchmark.json) · `python -m SnowLab.V205.pair_benchmark`

Bei neu gestartetem Lernstand und vollständigen Paaren (ohne zensierte Pfade) ergibt sich:

| Profil | Jan.–Dez. 2025 (1.380 Paare) | Dez. 2025–Nov. 2026 (2.211 Paare) |
|---|---:|---:|
| Original | −56,2936 R | +159,2421 R |
| Pause | +31,7566 R | +185,7751 R |
| Richtung | +7,3405 R | +183,1998 R |
| MarktPause | +12,7592 R | +173,8579 R |
| MarktRichtung | −23,5025 R | +172,6166 R |
| AktuellPause | +23,6429 R | +186,6099 R |
| AktuellRichtung | +22,7073 R | +250,1857 R |

Die einfache Pause übertraf die MarktPause in beiden Fenstern. Auch MarktRichtung blieb unter Richtung. Der Kontext war bei 1.168 bzw. 1.800 Paaren verfügbar und wurde nach Erreichen der Stichprobengrenze bei 537 bzw. 924 Paaren genutzt. AktuellRichtung verbesserte die Paar-Summe gegenüber Richtung in beiden Fenstern, während die einfache Pause im ersten Fenster weiterhin vorn lag. Die priorisierte Testreihe verwendet daher zusätzlich AktuellRichtung. Diese Vorauswahl beruht auf bekannten Entwicklungsdaten und beweist keine Übertragbarkeit. Dies ist eine neue, separate Vorprüfung und keine neue MT5-Ausführung. Die Paar-R-Ergebnisse benutzen die bereits im EA berechneten simulierten Pfade mit Kostenmodell. Der spezielle Schutz für Wiedereinstiege lässt sich aus dem Paarjournal allein nicht rekonstruieren. Eine neue Simulation mit Broker-Lots, belegten Slots, Risikobudget und Positionsmanagement steht aus.

Bislang wurden alle acht Quellkopien erzeugt, die Python-Tests und die historische Paar-Vorprüfung ausgeführt. MetaEditor und Windows-MT5 stehen in der Entwicklungsumgebung nicht zur Verfügung. Die MQL5-Kompilierung und neuen Tickläufe sind deshalb noch offen. Es liegen keine neuen Portfolio-Renditen für diese Profile vor.

`python -m unittest SnowLab.V205.test_learning SnowLab.V205.test_research SnowLab.V205.test_mt5 -v` prüft die Software. `python -m SnowLab.V205.mt5 --prepare --output Backtests/V205/MT5Preparation` erstellt die fünf priorisierten isolierten Quellkopien ohne MT5. Für alle acht `--profiles Dynamik Beobachten Pause Richtung MarktPause MarktRichtung AktuellPause AktuellRichtung` ergänzen.

### Kosten- und Rückgangsvergleich der Paar-Vorprüfung

Der Paarbericht enthält zusätzlich Profit Factor, additive Rückgänge nach Pfadausstiegszeit, Monatssummen sowie den festen Kostenstress von zusätzlich 0,02 R je ausgewähltem Pfad. Zeitgleiche Pfadausstiege werden verrechnet. Die Rückgangszahlen sind keine Equity-Drawdowns und enthalten keine offenen Positionen.

| Profil | Stress-R 2025 | Stress-R 2025/26 | Rückgang in R 2025 | Rückgang in R 2025/26 |
|---|---:|---:|---:|---:|
| Original | −83,8936 | +115,0221 | 109,9271 | 57,7542 |
| Pause | +18,9766 | +164,6151 | 39,4302 | 35,3937 |
| AktuellPause | +9,3229 | +161,0499 | 41,6884 | 31,5617 |
| AktuellRichtung | +0,2273 | +213,1857 | 51,1948 | 39,9271 |

Der Richtungswechsel mit jüngeren Erfahrungen hat im zweiten Fenster das höchste Ergebnis nach dem modellierten Kostenstress, im ersten Fenster bleibt ihm nur ein kleiner positiver Betrag. Der einfachere Pausenfilter fällt im ersten Fenster deutlich robuster aus. Beide bleiben getrennte Tester-Kandidaten. Der Bericht weist alle sieben Paar-Varianten und ihre Monatswerte aus.
