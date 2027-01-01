# Perfect Entry V1

Lokaler Einstiegspilot auf Basis von Ultima V205 und Dynamik. Im Projektordner startet `py -3.13 -m SnowLab.PerfectEntry.engine` die Tests. Anschließend erzeugt `py -3.13 -m SnowLab.PerfectEntry.report` den kompakten Vergleich. In Ultima unter Forschung → Perfect Entry V1 oder direkt mit `START_ULTIMA.bat PerfectEntry` öffnen.

## Versuchsaufbau

Dynamik auf dem unveränderten WickPattern-EA. Jede Variante erhält 1.500 Kontoeinheiten und Hebel 1:20. Die M1-Filter bestätigen native Einstiege von K0–K12 mit abgeschlossenen Kerzen des jeweiligen Symbols. Sweep, Ausbruch mit ATR-abhängigem Mindestkörper oder Retest müssen auf der letzten M1-Kerze erkennbar sein. Die Parameter 4 und 8 legen die Länge des Strukturfensters fest. Der neue K10-Einstieg verwendet einen M1-Retest über sechs Vorperioden, den M15-Trend und die bestehenden K10-Stop-, Ziel-, Abstands-, Zeit- und Abkühlregeln. Der EA berücksichtigt keine künftigen Kerzen. Für spätere Forschungsrunden bleibt zu prüfen, wie viele Signalverluste der M1-Filter bereits vor der Portfolio-Priorisierung verhindern könnte.

Auswahl anhand März 2022 (reduziertes Goldprofil USD) und März 2025 (EUR-Portfolio). Die beste ausreichend aktive Variante nach summierter Rendite unter Kostenstress tritt einmal gegen Dynamik im zuvor ungenutzten Goldfenster 19.–30.09.2022 an. Im historischen dritten Quartal 2022 endete der jüngste vorherige Goldvergleich am 16.09.2022. Die MT5-Archive und der zuvor durchgeführte lokale Kalenderabgleich bilden die Grundlage für diese Einordnung. Das Validierungsfenster gilt nach diesem Piloten als verbraucht. Im Anschluss Parameter nur auf Entwicklungsdaten ändern und einen neuen unabhängigen Zeitraum vorab festlegen.

## Reproduzierbarkeit

Backtests/PerfectEntryV1 speichert INI, SET, Buildlog, MT5-HTML, Positionen, Ausführungen und Signaljournal unter einem Fingerabdruck der generierten Quellen, Konfiguration und Laufzeit. Der nächste Aufruf übernimmt abgeschlossene Läufe. Ein unterbrochener Versuch behält seinen eigenen Unterordner. progress.json dokumentiert jeden abgeschlossenen Lauf. Modell 4, Echttickqualität, tatsächliche Kontowährung, Zeitabdeckung, Anfangskapital und Abrechnung werden anhand der MT5-Berichte und Journale geprüft.

## Forschungsziele

Trefferquote mindestens 75 %, ideal 80 %, realisiertes CRV mindestens 3, fünf bis zehn Trades je Werktag, maximaler Equity-Rückgang unter 10 %, ideal unter 5 %. Jahresrendite ab 1.200 %, Wunschziel 5.000 %. Die jährlichen Ziele verlangen einen entsprechend langen, unabhängigen Portfoliolauf. Im Pilot bleiben alle Ergebnisse auf die tatsächliche Testdauer bezogen. Nach Kostenstress und kleinem Validierungsfenster bleibt auch ein positives Ergebnis vorläufig.

## Fortsetzen

Zuerst die in progress.json protokollierten Modulzahlen und die R-Verteilung prüfen. Danach neue Regeln für bisher schwach vertretene Module einzeln testen. K12 benötigt unabhängige NASDAQ-Ticks. Mehrere Währungskonten werden getrennt berichtet. Ein neuer Versuch erhält eigene Fenster und Versionsbezeichnung.

## Pilot abgeschlossen

Zehn geprüfte MT5-Läufe. Der ausgewählte M1-8 erreichte im September 35,29 % Treffer, ein auf Anfangsrisiko normiertes realisiertes CRV von 0,86, 1,70 Trades pro Werktag und 5,42 % maximalen Equity-Rückgang. Ergebnis −42,05 USD gegenüber −39,47 USD mit Dynamik. Für die nächste Forschung bleibt Dynamik die Referenz. Alle Varianten sind im Forschungsbericht einsehbar.

Runde 2 verwendet die gleichen Entwicklungsfenster und den separaten Zeitraum 08.–17.08.2022 für die Validierung. Reproduktion mit python -m SnowLab.PerfectEntry.round2 und python -m SnowLab.PerfectEntry.report. Die Engine archiviert die Ergebnisse in Backtests/PerfectEntryV2. Beide Validierungsfenster sind jetzt für weitere Entwicklung als bekannt zu behandeln.

Retest nach Sweep/Ausbruch: python -m SnowLab.PerfectEntry.waiting und python -m SnowLab.PerfectEntry.wait_report. Sechs Minuten vorab festgelegt. Die Goldfenster 1.–4. und 6. Juli 2022 sind jetzt ausgewertet.

K10 getrennt auswerten mit python -m SnowLab.PerfectEntry.split und python -m SnowLab.PerfectEntry.split_report. 21 Läufe, März und April 2022 sowie der vorher freie Teil des 18. August bis 15:59 Uhr. Der eine neue Retest wurde zum Testende abgerechnet.

Retest-Qualität: python -m SnowLab.PerfectEntry.quality und python -m SnowLab.PerfectEntry.quality_report. Zehn MT5-Läufe auf bekannten Mai- und Junidaten 2025. Der gemeinsame Filter verschlechterte in allen vier Paaren das Kontoergebnis gegenüber der jeweiligen Retest-Variante. Forschungsstand, Dynamik bleibt Referenz.

Einzelmerkmale und Kombinationen: Module SnowLab.PerfectEntry.factors, confirm, factor_report und report in dieser Reihenfolge mit python -m starten. 40 ausgeführte Trades zur Vorprüfung, sechs Finalisten plus Kontrollen. Am 7. Juli 2022 bis 12:59 Uhr fehlten Sweep-Ausführungen. Der Juli 2025 gehört zu den bekannten Daten.

Liquidität und Strukturbruch: Module SnowLab.PerfectEntry.liquidity, extended, liquidity_report und report mit python -m in dieser Reihenfolge ausführen. Die Dezemberwiederholung umfasst 21.12.2026 04:05 bis 22:58:58 Brokerzeit. Nur die vollständige Wiederholung zählt. Dynamik bleibt Referenz.

K10-Kursverlauf und Retesttiefe über python -m SnowLab.PerfectEntry.depth, dann depth_report und report im selben Paket. 25 MT5-Läufe in Backtests/PerfectDepth. Der Ordner blind ist bekanntes Dezembermaterial aus V206. Nur der 05.07.2022 war bei Prüfung von 1619 archivierten Beobachtungsfenstern frei und ist jetzt verbraucht. Keine zusätzlichen Ausführungen dort. Dynamik bleibt unverändert. Späterer Retest in vier bekannten Fenstern mit sechs zusätzlichen Trades und −12,37 EUR direkt. Nächste Validierung mit neuen Brokerdaten.

## Perfect Entry V2 · Impuls
Nacheinander mit python -m SnowLab.PerfectEntry.impulse, dann den Modulen impulse_check, impulse_report und report im selben Paket reproduzieren. Lokale Rohdaten in Backtests/PerfectImpulse. 34 Mai-Läufe 2025, 11 Gold-Läufe Oktober 2024 und drei Kontrollen vom 21.12.2026 04:02 bis 04:04:59 Brokerzeit. Oktober war projektweit bekannt. Die Lücke zwischen archivierten Beobachtungen ist jetzt verbraucht. Keine Freigabe. Für künftige unabhängige Tests neue Tickdaten verwenden und die im Testgenerator fest eingebaute Zeitsperre ab 21.12.2026 04:05 auf den Lückentest beschränken. Die Strategie selbst bleibt im Tester.

## Perfect Entry V3

[Ergebnisse und Wiederaufnahme](V3-Stand.md) · 44 MT5-Läufe, reine Einstiegsforschung.
