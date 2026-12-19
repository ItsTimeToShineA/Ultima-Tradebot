# Ultima · Backtest-Labor

Das Hauptprogramm liegt im Projektstamm. Unter Windows mit Python 3.13 und Tk über **START_ULTIMA.bat** starten. In der Bot-Auswahl bleiben auch die bisherigen Ansichten und R12 verfügbar.

## Arbeiten mit dem Archiv

- **Laden / testen** lädt einen vorhandenen passenden Lauf. Fehlt ein Treffer, startet ein Test. **Neu testen** erstellt immer einen eigenen Lauf. Nach Änderungen an den Eingaben den Anzeigenamen, das Kapital und den Zeitraum im Diagramm prüfen.
- **Läufe vergleichen** zeigt gespeicherte MT5- und C++-Tests für den gewählten Zeitraum mit Kapital, Profil, Rendite, Equity-Drawdown und Profitfaktor. Doppelklick öffnet den gewählten Lauf.
- **Diagnose** öffnet durchsuchbare Tabellen zu Modulen, K9, Ablehnungen, Einstiegen und Handelspaaren. Beim archivierten K7-Test liegt auch die isolierte Gegenüberstellung vor. **MT5-Bericht** zeigt die zum Lauf gehörende HTML-Datei. **V203-Bericht** ist die feste Studie der vier Referenzläufe. Bei C++ öffnet **V203-Gegenproben** die zwölf historischen Szenarien.
- Monats-, Wochen- und Tageswerte beruhen auf abgeschlossenen Trades in Brokerzeit. Monats-DD bezieht sich auf den Saldo. Der gesamte Equity-Drawdown stammt aus dem Tester. Rohdaten liegen unter **Dateien**.
- Neue Tests werden unter Backtests/run-* gespeichert und bleiben lokal. Nur vollständig abgerechnete Tests mit Metadaten werden in den Verlauf aufgenommen. Ältere Programmstände können über die Liste geöffnet werden.

## Referenzen

01.09.2025 bis einschließlich 11.12.2026, 5.000 EUR, MT5 Modell 4, Hebel 1:20 und Risikofaktor 0,25. Standard ist die korrigierte K9-Version mit K7-Grenze 5 %. Die 7-%-Variante veränderte nur K7 Short. Mit der erweiterten Grenze stimmten 827 statt 783 Einstiege mit der C++-Referenz überein. Das Endkapital lag um 9,87 EUR niedriger.

| Profil | Endkapital EUR | Max. Equity-DD | Trades |
|---|---:|---:|---:|
| R1 Diagnose | 5.517,76 | 3,80 % | 139 |
| Schließung korrigiert | 9.155,79 | 9,78 % | 1.246 |
| K9 korrigiert | 9.985,79 | 6,27 % | 1.320 |
| K9 und K7 Short 7 % | 9.975,92 | 6,35 % | 1.351 |

R1 sperrt nach einem fehlgeschlagenen Schließversuch bei geschlossenem Markt weitere Einstiege. Retry merkt sich betroffene Positionen und versucht den Ausstieg erneut. K9 ergänzt bei fehlendem Balkenspread den aktuellen Tick-Spread. K7 verwendet denselben Quellstand mit ResearchCostGate=true. Die EA-Quellen liegen unter V203/Basis, V203/Retry und V203/R1. Die Vergleichsdateien werden erst nach dem Test ausgewertet. Für individuelle Zeiträume wird der entsprechende Ausschnitt der festen C++-Referenz verwendet. Außerhalb ihres Zeitraums ist kein Abgleich möglich.

## Neue Tests

- MT5 benötigt einen lokalen OANDA-TMS-Terminal mit EUR-Hedging und Historie für GOLD.pro, US100.pro und EURUSD. Vor dem Test die laufende Instanz schließen. Optional ULTIMA_MT5 auf den Installationsordner setzen. Eigene Kennung, separater Expert-Ordner und lokale Agents je Lauf. V203 akzeptiert nur den Einzel-Strategietest. Die Prüfung erwartet 100 % echte Ticks im deutschen oder englischen Bericht.
- C++ bietet V202 und V203 für 01.09.2025 bis 11.12.2026, vier Kostenprofile und sieben Regeln. Die 176 vorab gespeicherten Läufe sind ohne Compiler abrufbar. Für neue Berechnungen g++ mit C++17 oder Zig verwenden. Getestet mit Zig 0.13.0. Alternativ unter Windows mit „py -3.13 -m pip install ziglang==0.13.0“ bereitstellen. Beim ersten Lauf dauert die Kompilierung länger. 26 Eingaben werden anhand von SnowData/manifest.txt geprüft. Das Programm speichert die kompilierte Datei im lokalen Backtests-Ordner.
- Für die zwölf zusätzlichen C++-Gegenproben im Ordner SnowData mit „zig c++ -std=c++17 -O2 varianten.cpp -o varianten.exe“ kompilieren und in einer Arbeitskopie szenarien.py sowie pruefe_szenarien.py ausführen. Die Skripte aktualisieren Sensitivitaet. „Nur Vorrang“ sperrt K9-Trades und erhält die Signalpriorität, „aus“ entfernt beides.
- Tests aus dem Stammordner mit „py -3.13 -m unittest SnowLab.test_lab SnowLab.test_integration“ ausführen. Sie lösen keine Terminalaufträge aus.

Alle Ergebnisse sind historische Simulationen. C++ verwendet eigene Positionsgrößen und vorberechnete Signale. Der MT5-Referenzlauf enthält Swap und keine gebuchte Kommission. Die im EA hinterlegten Gebühren beeinflussen die Filter und Risikorechnung. Die Ergebnisse sind keine Prognose.
