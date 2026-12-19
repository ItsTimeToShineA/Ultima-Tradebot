# Ultima · Close10 mit 100 EUR

**Stand 19.12.2026 · Für Montag ist ein beaufsichtigter Demotest vorgesehen. Der Chart-Expert ist ein unvalidierter Kandidat.** Es wurden keine Echtgeldorders platziert und keine Überweisungen oder Daueraufträge angelegt.

## Ergebnisse und Monatsplan

Mit `& ".\START_ULTIMA.bat" Konto100` öffnet sich die 100-EUR-Ansicht. Im Projektordner öffnet `& ".\START_ULTIMA.bat" Close10` den historischen Vergleich mit 5.000 EUR. Für die eigenen Szenarien oben **100 € · Konto** auswählen. Für Close10 wechselt die Auswahl für Einzahlung und Hebel zwischen vier Tests. Die zusätzlichen Profile Fade und Confirm9 zeigen jeweils den Monatsplan bei MT5 1:100. Alle beginnen am 1. September 2025 mit 100 EUR und enden am 11. Dezember 2026. Monatlich bedeutet 15 weitere simulierte Einzahlungen zu je 100 EUR am ersten verfügbaren Goldtick des jeweiligen Folgemonats. Der Dezember 2026 ist ein Teilmonat. Der Höchststand für die interne Verlustgrenze steigt bei jeder simulierten Einzahlung um deren Betrag.

Der Kontostand schließt Einzahlungen ein. Handelsgewinn ist die Summe der gebuchten Gewinne, Verluste, Swaps, Gebühren und Kommissionen der Positionen. Die Gewinnquote bezieht sich auf geschlossene Positionen mit positivem Nettoergebnis. Der maximale Equity-Rückgang stammt aus MT5. Einzahlungen beeinflussen diese Kennzahl. Keine Hochrechnung auf künftige Monate.

| MT5-Hebel | Ø Gold-Margin | Eingezahlt | Handel netto | Endsaldo | Gewinner / Trades | Equity-DD |
|---|---:|---:|---:|---:|---:|---:|
| 1:100 | 4,96 % | 100,00 € | 1.301,43 € | 1.401,43 € | 543 / 1060 | 12,67 % |
| 1:100 | 4,96 % | 1.600,00 € | 25.566,05 € | 27.166,05 € | 700 / 1301 | 13,40 % |
| 1:20 | 24,79 % | 100,00 € | 0,00 € | 100,00 € | 0 / 0 | 0,00 % |
| 1:20 | 24,80 % | 1.600,00 € | 3.647,96 € | 5.247,96 € | 642 / 1206 | 8,19 % |

Der Direktstart lädt im Hauptfenster zusätzlich den archivierten Einmaltest mit 100 EUR bei MT5 1:100. Für diesen Zeitraum ist kein neuer Terminalstart nötig. Bei einem neuen Test wartet Ultima, solange MT5 geöffnet ist. **Warten abbrechen** verwirft den anstehenden Start. Keine laufenden Handelsprozesse für einen Backtest unterbrechen.

Rund 42 % des Handelsgewinns im Monatsplan mit 4,96 % Gold-Margin stammen allein aus November 2026. Im selben Monatsplan endeten Fade bei 25.375,33 EUR und Confirm9 bei 26.612,52 EUR. Der Chart-Kandidat verwendet weiterhin Close10. Die zusätzlichen Profile sind reine Testergebnisse.

Die Tests verwenden historische OANDA-Ticks, MT5-Modell 4 und ExecutionMode 0 ohne zusätzliche Netzwerklatenz. Die Entwicklung lief auf denselben Daten. Der Strategietester kann andere Kosten, Mindestmengen und Ausführungen als ein reales Konto anwenden. Insbesondere gibt es keine Bestätigung, dass der Spreadaufschlag für kleine Konten in den Ticks enthalten ist. Die Risikopuffer im Expert sind keine zusätzlich verbuchten realen Gebühren. Die beiden Kontohebel sind reine Testeinstellungen. Maßgeblich für den Vergleich ist die tatsächlich gemessene Gold-Margin.

## Vor dem ersten Demotest

1. Im OANDA-MT5-Terminal das richtige EUR-Hedging-Demokonto wählen. Im Fenster Marktübersicht GOLD.pro, US100.pro und EURUSD einblenden. Bei geöffnetem Markt Kurszeiten prüfen.
2. Unter Navigator → Skripte → **Ultima_Kontocheck** das lokal installierte Skript starten. Bei Bedarf Navigator aktualisieren. In Ultima unter **100 € · Konto → Kontocheck** die letzte Momentaufnahme lesen. Das Skript berechnet die Margin des Mindestlots für beide Richtungen. Es sendet keine Orders. Die Datei in Common/Files wird beim nächsten Aufruf überschrieben. Sie ist nicht an eine im Dashboard ausgewählte Kontonummer gebunden.
3. Kontomodus, Währung, Handelszeiten, Kontraktgröße, Mindestlot, Schritt, tatsächlichen Spread, Margin, Kommissionen und Swap mit dem Konto abgleichen. Der Kandidat erwartet OANDA, EUR-Hedging, GOLD.pro M1, Goldkontrakt 100, Punkt 0,01, Mindestlot und Schritt 0,001. Zusätzliche Einstiegssperre bei gemessener Gold-Kaufmargin außerhalb von 4,5 bis 5,5 % des Nominalwerts. Bei unklaren oder abweichenden Werten ausgesetzt lassen.
4. Eine isolierte Demoumgebung ohne Fremdpositionen und offene Orders verwenden. Nur eine Instanz auf einem Terminal verwenden. Die lokale Sperre schützt nicht vor parallelen Terminals oder VPS-Instanzen.
5. Für den beaufsichtigten Test den Ordner mit `Ultima_Close10.ex5` unter MT5 → Datei → Dateiordner öffnen → MQL5 → Experts in einen eigenen Unterordner kopieren. Im Navigator aktualisieren. An GOLD.pro M1 anhängen. Ohne passende Freigaben bricht die Initialisierung ab. Für Demo sind Mode=DemoAccount, die nur vor Ort eingetragene ExpectedLogin und der exakte ExpectedServer erforderlich. ConfirmRealMoney bleibt aus. ManageOnly=true verhindert neue Einstiege. ManageOnly kann bestehende Bot-Positionen ändern und schließen. Nur für einen aktiven Demotest mit leerem Konto ManageOnly deaktivieren und den Algo-Handel in der isolierten Demo zulassen.
6. Im Journal Initialisierung, Kurse, Signale, Ausführung, Schutzorders, Margin, Ausstieg und tatsächliche Kosten kontrollieren. Auch Verbindungsabbruch und Neustart im Demo prüfen. Bei offenen Positionen nach einem Neustart zuerst die Absicherung im Terminal kontrollieren. Der normale Start mit offenen Positionen wird abgelehnt. Die Nur-Verwaltung benötigt die gespeicherten Positionsdaten im selben Terminal. Signalzustand und Wiedereinstiegsbudget werden nicht vollständig wiederhergestellt.
7. Bei unbekannten Positionen, fehlendem Stopp, unerwarteten Kosten oder Sperren keine neuen Einstiege zulassen. Abschalten des Algo-Handels schließt bestehende Positionen nicht. Die 20-%-Sperre blockiert neue Einstiege und garantiert keine Verlustobergrenze. Gaps, Slippage und Ausfälle können größere Verluste verursachen. Die Kontodaten und Auftragsbestätigungen niemals in Git speichern.

## Grenzen des Kandidaten

Der MT5-Tester bleibt getrennt und verweigert außerhalb des Testers die Initialisierung. Der separat generierte Chart-Expert enthält eine Echtgeldfunktion, die standardmäßig ausgeschaltet ist. Kein automatischer Wechsel vom Demo- in den Echtgeldmodus. Die Chart-Version setzt weder Einzahlungen ab noch kann sie Kapital reservieren. Sie berücksichtigt das verfügbare Kontoeigenkapital einschließlich realer Einzahlungen. Sie hält kein separates 100-EUR-Unterkonto. Die Regeln verwenden den vollen Forschungsrisikofaktor von Close10. Die geplante Gesamtbelastung bis zu den Stopps ist auf 2 % des Eigenkapitals begrenzt, die Margin auf 50 % und der Nominalwert auf das 7,5-Fache. Zu kleine Positionen werden ausgelassen. Die Chart-Version hat keine unabhängige Ausführungsvalidierung. Der Vergleich mit den historischen Läufen ist kein Nachweis der Eignung für reales Kapital.

## Reproduktion

- `python -m SnowLab.small --leverage 100` startet den monatlichen MT5-Test. Für die einmalige Einzahlung zusätzlich `--einmalig` angeben. Für den zweiten Hebel `--leverage 20` verwenden. Nur bei geschlossenem Terminal ausführen.
- `python -m SnowLab.forward .\Backtests\ChartBuild` erzeugt die Chartquellen in einem neuen Ordner. Dort Ultima_Close10.mq5 im MetaEditor kompilieren. Der Generator prüft die Trennung von Tester und Chart. Er ändert keine MT5-Einstellungen.
- `python -m unittest SnowLab.test_lab SnowLab.test_integration` überprüft Archive, Zahlungsflüsse, Gewinnvergleich und die Oberfläche.

[OANDA TMS · Gold-Kontrakt und Privatkunden-Margin](https://www.oanda.com/eu-cz/document/50#page=10) · [MQL5 · Simulierte Einzahlungen](https://www.mql5.com/en/docs/common/testerdeposit)
