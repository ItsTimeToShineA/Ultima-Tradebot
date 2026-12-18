# Kurzfristige Einstiege und Haltedauern

## Ergebnis

Die getesteten SPY-Varianten liefern nach modellierten Kosten keinen positiven mittleren Nettoertrag. Im jährlichen Walk-Forward mit zweijährigem Trainingsfenster blieb die Auswahl 2021 bis März 2026 in jedem Jahr flat. Es gab damit keine ausgeführten Walk-Forward-Auswahltrades. Die festen Varianten sind separat in fixed_2021_2026.csv ausgewiesen.

Im festen Vergleich 2021 bis März 2026 erzielte das Volumen-gefilterte Band mit 15 Minuten Halt unter den 30 SPY-Varianten den höchsten mittleren Nettoertrag von −5,89 Basispunkten je Trade bei 8.340 Trades. Brutto waren es +0,36 bp, Kosten 6,24 bp. Das deskriptive 95%-Monatsbootstrap-Intervall beträgt −6,19 bis −5,60 bp. Bei 25.000 USD statt 5.000 USD Positionswert bleiben −2,49 bp. Die Auswahl des besten Werts erfolgte rückblickend und das Intervall korrigiert nicht für Mehrfachtests.

Die Aktienprüfung umfasst bestätigte Ausbrüche und Gegenpositionen nach dem ersten Ausbruch. Bei fünf Minuten Halt hatte die Gegenposition über den gesamten verfügbaren Zeitraum 4.641 Trades mit +1,72 bp brutto und −11,84 bp netto. Der frühere Filter auf mindestens 80 verfügbare Tagesbalken entfällt, da diese Information zum Einstieg noch unbekannt war. Die Stichprobe besteht aus 40 zuvor ausgewählten Titeln. Die Jahreswerte stehen in stocks_yearly.csv. Diese Prüfung ist explorativ.

## Verfahren

SPY-Minutenkurse von Januar 2018 bis März 2026, ausgewertete Trades ab 2019. Nur vollständige reguläre Sitzungen. Signale aus Fünf-Minuten-Momentum, volatilitätsnormalisiertem Band und VWAP-Reversal, jeweils mit und ohne relatives Minutenvolumen ab 1,5. Haltedauern 1, 3, 5, 10 und 15 Minuten. Signal am abgeschlossenen Minutenbalken, Einstieg zum Open zwei Minuten nach dessen Beginn, zeitgesteuerter Ausstieg zum Open. Je Variante höchstens eine Position gleichzeitig.

SPY-Kosten enthalten einen modellierten Mindestspread von einem Cent oder 0,3 bp, 0,5 bp Slippage je Seite, Mindestprovision 1 USD je Order und 1 bp Zusatzkosten bei Shorts. Aktienkosten verwenden liquiditätsabhängige Spreads und Slippage. Die Ausführung erfolgt zu Minuten-Open-Kursen zuzüglich modellierter Kosten. Historische Quotes, tatsächliche Fills und Leihverfügbarkeit fehlen. Keine Stop- oder Limit-Ausführung simuliert. Die Aktienprüfung verwendet den ersten Schlusskurs außerhalb der Eröffnungsspanne innerhalb der ersten Stunde und prüft sowohl Fortsetzung als auch Gegenrichtung.

Walk-Forward wählt jährlich die Variante mit dem höchsten mittleren Nettoertrag aus den zwei vorigen Jahren bei mindestens 100 Trades. Bei nicht positivem Mittel bleibt die Strategie flat. Die getesteten Zeiträume wurden im Projekt teilweise bereits untersucht und sind keine unberührte prospektive Validierung.

## Grenzen

Die Ergebnisse gelten für die getesteten ETF- und Aktienregeln. Für SNOW5 auf Gold fehlen hier passende historische Broker-Ticks und Quotes. Die Ergebnisse erlauben keine direkte Aussage über die Haltedauer der einzelnen SNOW5-Module. R2 wurde nicht geändert. Kosten sind Annahmen, und die Stichproben können Auswahl- und Überlebensverzerrungen enthalten. Es wurde keine Echtgeldorder ausgeführt.

## Reproduktion

Vom Projektstamm mit Python, pandas, NumPy und einem Parquet-Backend ausführen.

    python research/scalping/scalp.py
    python research/scalping/report.py
    python research/scalping/stocks.py
    python research/scalping/sides.py

Eingaben sind work/spy.parquet, work/sample1/*.parquet und outputs/Intraday/candidates.csv.gz. Die Skripte erzeugen die CSV-Ergebnisse im selben Verzeichnis.
