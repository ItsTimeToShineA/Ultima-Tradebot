# Gold-Walk-Forward für ein simuliertes EUR-Konto

Im Repository-Stamm mit Python 3.13 und den Paketen aus requirements.txt ausführen.

```powershell
py -3.13 -m unittest discover -s GoldWF
py -3.13 GoldWF/run.py --capital 100
```

Die Ergebnisse stehen in GoldWF/local. Die mitgelieferten Referenzdateien in reference bleiben erhalten. Nur Offline-Simulation, keine Brokerverbindung. Eigenständige Python-Strategie, kein Port der SNOW5-Signale.

## Befund für 100 EUR

Alle 96 festen Varianten verloren nach Kosten. Die monatliche Auswahl ohne Mindestwert endete bei 68,33 EUR nach 546 Ausführungen in drei aktiven Monaten. 17.377 Signalprüfungen scheiterten an der Mindestgröße. Der mittlere Endwert der besten festen Variante bei monatlich neu gestarteten 100 EUR lag bei 87,97 EUR. Die Auswahl mit positivem Mindestwert blieb durchgehend inaktiv. Keines dieser Ergebnisse rechtfertigt einen Live-Einsatz.

Im Stresslauf führten höhere Kosten früher zur Unterschreitung der Mindestgröße. 366 Ausführungen ergaben 70,26 EUR. Die Spalte same_trades_extra_50pct zeigt als separaten Rechenvergleich einen zusätzlichen Abzug von 50 % der jeweiligen geschätzten Kosten bei unveränderten Ausführungen. Im Basislauf ergibt das 54,10 EUR. Diese Schätzung enthält halbe Spreads beider Seiten, Slippage und Gebühren. Im eigentlichen Test sind Bid und Ask bereits im Ausführungspreis berücksichtigt.

## Versuch

GOLD.pro und EURUSD.pro aus dem Repository. Vier volle Monate Training ab August 2025, danach jeweils ein Testmonat von Dezember 2025 bis Oktober 2026. November ist unvollständig. Jeder Trainingslauf beginnt mit dem Startkapital. Testkapital wird fortgeschrieben. Die Zeiträume wurden schon früher untersucht. Die Trennung ist chronologisch, keine unabhängige Bestätigung auf neuen Daten.

- Einstieg bei Schluss über oder unter den vorherigen zehn Minuten. Ausführung am Open zwei Balken nach Beginn des Signalbalkens. Mindestens 60 Minuten lückenlose Historie. Brokerzeit 08:00 bis vor 19:30. Long und Short.
- Höchstdauer 1, 3, 5, 10, 15 oder 30 Minuten. Feste Stop- und Zielabstände 2 und 3 USD je Unze. Dynamisch 1,25 mal mittlere True Range der letzten 14 Minuten und Ziel 1,6 mal Stopabstand. Bei gleichzeitiger Berührung hat der Stop Vorrang. Kurslücken zum schlechteren Open. Bei Zeitablauf Ausstieg am Open.
- Optional ein zweiter Einstieg ab zwei Minuten bei erneutem Signal und mindestens einer halben ATR im Gewinn anhand des Signal-Schlusses. Gemeinsames Zeitlimit, getrennte Stops. Bei einer Minute ist der Zusatzeinstieg unmöglich. Die 96 Konfigurationen enthalten daher funktionale Überschneidungen.
- Marktphasenfilter ab einem EMA20/50-Abstand über 0,8 ATR nur Ausbrüche in Trendrichtung. Sonst Rückkehr nach Fehlausbruch mit passender Kerzenrichtung. Pause bei ATR über doppeltem vorherigen 60-Minuten-Median.
- Nachrichtenfilter sperrt ganze Brokertage mit CPI, US-Arbeitsmarktbericht oder regulärem FOMC-Entscheid. Hinterlegte Termine nur für den Testzeitraum. Quellen sind die [BLS-Termine 2025](https://www.bls.gov/schedule/2025/home.htm), [2026](https://www.bls.gov/schedule/2026/home.htm) und der [Fed-Kalender](https://www.federalreserve.gov/monetarypolicy/fomccalendars.htm). Historisch korrigierte Termine können von damals bekannten Plänen abweichen.

## Kosten und Risiko

M1-Bid-Kurse angenommen. Gemeldeter Balkenspread mit Untergrenze 0,20 USD je Unze, je Seite 0,10 USD Slippage, 8 EUR je Lot für beide Seiten. Stress multipliziert alle drei mit 1,5. Annahmen aus V17 und R2, keine bestätigte Gebührenabrechnung. Minuten-Spreads sind Näherungen für Ausführungszeitpunkte. Keine Tickreihenfolge, Teilfüllungen oder Finanzierungskosten. EUR-Umrechnung mit letztem abgeschlossenen EURUSD-Schluss, maximal fünf Minuten alt.

Mindestlot und Schritt 0,001 bei 100 Unzen pro Lot laut Brokerdatei. Margin 5 % des Nominals, Nutzung maximal 50 % der Equity. Geplantes Risiko je Einstieg 0,25 %, zusammen 0,5 %. Ab 1 % Tagesverlust keine weiteren Einstiege am Brokertag. Lücken können Grenzen überschreiten. Drawdown auf Minuten-Schlussbasis. Die Ausführungszählung zählt jeden geschlossenen Teiltrade separat.

## Dateien

- comparison.csv vergleicht alle Kombinationen gegen ID 0. Einzeländerungen sind 1 Nachrichten, 2 Marktphase, 4 Zusatzeinstieg, 8 dynamische Ausstiege und 16/32/48/64/80 kürzere Haltedauern. Alle Schalter aktiv bei 15/31/47/63/79/95.
- variants.csv und monthly.csv enthalten die fortlaufenden Konten pro Variante und Kostenstufe. reset.csv startet jede Variante jeden Monat neu.
- training.csv enthält die 96 Trainingsläufe je Auswahlmonat. Auswahl ab 30 Trades nach Nettorendite in Prozent minus halbem maximalen Drawdown in Prozentpunkten. Bei Gleichstand kleinere ID. Die Stressrechnung nutzt dieselbe Auswahl. guarded verlangt zusätzlich einen positiven Wert.
- folds.csv enthält Monatswerte und Auswahl, ID −1 bedeutet Pause. summary.csv fasst die Auswahl zusammen. trades.csv protokolliert die ausgewählten Trades. Ausstiegsgrund 1 Stop, 2 Ziel, 3 Zeitgrenze oder Datenlücke.
