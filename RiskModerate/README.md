# R12 Moderate im Bot-Labor

In der Modellauswahl „SNOW5 R12 · Moderate (MT5)“ wählen. „Archiv 5.000 €“ zeigt die Originalbuchungen vom 1. September 2025 bis zum 11. Dezember 2026. Ohne Haken zeigt die App den letzten vollständigen lokalen Test. Die Schaltfläche „MT5 testen“ startet mit dem eingegebenen Eurobetrag einen eigenen lokalen Ticktest von Dezember 2025 bis einschließlich Oktober 2026. Die bisherigen Werte bleiben bis zum Abschluss sichtbar.

Das Profil stammt aus RiskModLong.set. Der Expert Advisor führt die moderate Regel für die Goldmodule aus, wenn der Richtungsfaktor 0,5 ist, mindestens 16 abgeschlossene Paare vorliegen und die Equity über 95 % ihres bisherigen Maximums liegt. Bei positivem Ergebnis in Signalrichtung oder positivem Vorsprung gegenüber der Gegenrichtung steigt der Faktor auf 0,75. Weitere Grenzen und Lotrundung greifen danach. Die Zahl der Anhebungen im Reiter „R12-Regel“ wird vor der endgültigen Ordergröße ermittelt.

## Voraussetzungen

Das installierte OANDA TMS MT5 mit lokal verfügbaren Symbolen GOLD.pro, US100.pro und EURUSD muss vor dem Start geschlossen sein. Der Launcher kompiliert den unveränderten Expert Advisor in einem eigenen MT5-Unterordner. Die Umgebung kann alternativ über die Variable ULTIMA_MT5 auf den Installationsordner gesetzt werden. Der Test läuft auf dem lokalen Tester-Agenten mit Modell 4, Hebel 1:20 und fester Konfiguration. Das Programm prüft, dass es im Strategietester läuft. Es platziert keine Kontoorders.

Die monatlichen Werte beruhen auf abgeschlossenen Positionen. Gebühren, Provisionen und Swap folgen dem MT5-Buchungsprotokoll. Die im Expert Advisor geschätzte Slippage und Gebührenreserve beeinflussen die Risikorechnung. Die im MT5-Ergebnis verbuchten Beträge können davon abweichen. Den Equity-Drawdown liefert MT5 separat. Dieser feste Ticktest ist kein monatlich neu trainierter Walk-Forward.

Die Schaltfläche „6 Bots testen“ bei den anderen Modellen startet weiterhin den Python-Vergleich. Der native R12-Test läuft separat. „Dateien“ öffnet den zur Ansicht passenden Ergebnisordner.
