# SNOW5 R2 – Forschungsstand

Ausgangspunkt ist SNOW5 V203 Validation R1 aus dem früheren TradingBots-Projekt vom 15.12. Die Originaldateien bleiben unverändert. R2 ist ausschließlich für einzelne MT5-Strategietester-Läufe vorgesehen. Konto- und Chartbetrieb sowie automatische Parameteroptimierung bleiben gesperrt.

## Änderungen
- MaxTradeRisk begrenzt das geplante Risiko je Einstieg standardmäßig auf 0,25 % der Equity.
- MaxOpenRisk begrenzt die Summe der geplanten Stop-Risiken auf 0,5 %.
- DailyLossLimit sperrt neue Einstiege nach 1 % Verlust gegenüber der beim ersten Tick des Brokertages beobachteten Equity. Offene Positionen werden weiter verwaltet. Neustarts können die Tagesreferenz zurücksetzen. Kurslücken und Slippage können Grenzen überschreiten.
- AdaptiveRisk ist standardmäßig aktiv und verwendet die bereits vorhandenen Vergangenheitsfilter für ATR und Trend. Die bisherigen Kostenfilter und Signalregeln bleiben bestehen.
- Ursprüngliche Module bleiben für getrennte Tests verfügbar. Die Modulauswahl ist noch nicht durch neue unabhängige Testergebnisse bestätigt.

## Prüfung
MetaEditor hat SNOW5_R2.mq5 mit 0 Fehlern und 0 Warnungen kompiliert. Die EX5 kann lokal kompiliert werden. Ein vollständiger MT5-Tick-Backtest dieser Version wurde noch nicht ausgeführt. Eine Verbesserung der Rendite ist unbewiesen.

Die K7-Diagnose verwendet archivierte Kandidaten und misst keine R2-Gewinne.

## Nächster Test im Strategietester
R1 und R2 mit identischen echten Ticks, Symbolen, Gebühren und Kontoeinstellungen vergleichen. R2 zunächst mit TestModule=-1 und danach Module einzeln testen. Einen neuen AuditTag pro Lauf verwenden. Besonders Kosten, Mindestlot-Ausfälle, tatsächlichen Drawdown, Nettoertrag und abgewiesene Signale vergleichen. Die bereits verwendete Forschungshistorie ist keine unabhängige Bestätigung. Neue Zeiträume getrennt auswerten. Kein Echtgeld-Einsatz vorgesehen.

## Version 2.002

Der Tester prüft das Einzelrisiko nach der Lotrundung, bei der Orderprüfung und anhand des tatsächlichen simulierten Einstiegskurses, Volumens und Stops. Bei einem Verstoß nach Ausführung oder unklarem Risiko sperrt er weitere Einstiege. Die Verwaltung offener Positionen bleibt aktiv. Das ist keine Garantie für einen maximalen realisierten Verlust. MetaEditor hat die Version ohne Fehler oder Warnungen kompiliert. Das Verhalten bei abweichenden Ausführungskursen muss noch im Ticktest geprüft werden.
