ULTIMATE SNOWBALL V16 — Offline-Forschung und historischer Demo-Replay
KEINE Brokerverbindung, keine Live-Orders, kein MT5-EA.

1. ZIP entpacken. Folgende Originaldateien in den entpackten Ordner kopieren:
 EURUSD.pro_M1_20250.csv
 GOLD.pro_M1_20250.csv
 US500.pro_M1_20250.csv
 US100.pro_M1_20250.csv
 USDJPY.pro_M1_20250.csv
 GOLD.pro_M5_2023.csv
 US500.pro_M5_2023.csv
 Snowball_Broker_Specs.csv
 Andere Märkte sind für diese festgelegte Studie nicht notwendig.
2. INSTALL_V16.bat ausführen (Python 3.13 empfohlen; im Test 3.13.5).
3. START_DEMO_V16.bat startet den eingefrorenen historischen Demo-Replay mit 1.500 EUR.
4. START_RESEARCH_V16.bat wiederholt die 27 Portfolio-Modelle und spätere Tests.
5. START_INTELLIGENCE_V16.bat wiederholt das experimentelle ML-Modell.
6. START_RISK_V16.bat wiederholt die Sensitivitätsanalyse des Risikopuffers.

Ergebnisse: V16_Results.csv, V16_Intelligence.csv, V16_RiskCheck.csv,
Demo_1500 und Demo_10000. Standard-Replay 01.09.2025 bis einschließlich 20.11.2026.
Der Kandidat ist ohne Nasdaq-Predator und mit 25% Positionsrisikopuffer festgelegt.
Bei neuen Daten: ursprüngliche CSV-Historien vollständig behalten und um frische M1/M5-Bars ergänzen.
Beispiel für einen neuen, getrennten Replay (Start inkl., Ende exkl.):
python V16_DemoReplay.py --data . --out Forward --start 2026-11-27 --end 2027-01-01 --capital 1500 --cost 1.5
Nur ausführen, wenn alle Daten bis zum gewählten Ende vorliegen. Replay beendet alle Positionen am letzten verfügbaren Bar je Markt; keine Live-Zustandsverwaltung. Zeitraum nicht nach Ergebnissen ändern.

Ergebnis 1.500 EUR: 2.719,13 EUR, 729 Trades, 6,07% M1-Schlusskurs-DD, 1,44 PF.
Ergebnis 10.000 EUR: 17.833,36 EUR inkl. 1.566,67 EUR virtuelle Reserve.
Kostenfaktor 1.5 (erhöhte modellierte Kosten); extreme 2.5: 2.029,16 EUR bei 1.500 EUR.

Grenzen: OHLC-basierte Modellierung, keine tatsächlichen Bid/Ask-Ticks, Slippage, Swap, Spread-Markup und historische Margin sind Annahmen, nicht vollständig aus Brokerdaten verifiziert. Kontraktwechsel nicht separat rekonstruiert. Gleichzeitige Positionen werden auf einem Konto mit Gruppenbegrenzung simuliert, DD auf Minutenschlusskursen; tatsächlicher Intrabar-DD kann höher sein. Stop-Gaps können das Risikobudget überschreiten. Historische Daten und Zeitabschnitte wurden bereits vielfach für Entwicklung/Modellwahl verwendet; keine unabhängige Bestätigung. Neue Modelle nur auf 4 Märkten aus 12 vorhandenen getestet; keine exakte Apex-Replik. 10% Monatsrendite nicht erreicht, kein Nachweis dauerhafter Profitabilität. ML nicht aktiviert.
