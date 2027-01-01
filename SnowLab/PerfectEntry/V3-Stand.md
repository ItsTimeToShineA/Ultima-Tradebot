# Perfect Entry V3 – Übergabe

Projekt Ultima-Perfect-Entry, Branch research/perfect-entry-v1. Nur Forschung. Dynamik, Risiko, Ausstiege und Haltedauer unverändert. Drei bekannte Monate Mai und Juli 2025 sowie September 2026, jeweils 1.500 EUR Startkapital. 44 geprüfte MT5-Läufe einschließlich Zusatztests und Märzvergleich. Keine Live-Freigabe.

| Filter | K10 Trades | Treffer % | CRV in R | K10 netto EUR | Gesamt netto EUR |
|---|---:|---:|---:|---:|---:|
|Dynamik|35|37.14|1.05|-41.75|-171.36|
|Trendfolge|10|30.00|0.35|-22.13|-157.63|
|Kontra|16|50.00|1.49|11.28|-145.53|
|Phase|24|33.33|1.22|-39.19|-177.25|
|Lage|27|44.44|1.06|-12.39|-139.63|
|Volatilitaet|31|35.48|1.13|-32.74|-194.99|
|Europa|10|30.00|1.65|-18.81|-157.92|
|USA|8|37.50|0.34|-15.63|-167.25|
|Adaptiv|5|40.00|1.07|-6.56|-158.94|

## Zusatztests und Fazit

Gegen beide EMA-Richtungen verbesserte sich das Konto in den drei Monaten um 25,83 EUR. Im separaten, projektweit bekannten Zeitraum 3.–28. März 2025 erreichte Kontra +56,37 EUR gegenüber +37,30 EUR mit Dynamik. Die vier K10-Trades ergaben direkt +4,30 EUR. Über alle vier Fenster insgesamt 20 K10-Trades, 50 % Treffer, +15,58 EUR direkt. Kein Nachweis der Zielwerte. Dynamik bleibt Referenz.

NurTrend und OhneSeitwaerts wurden nachträglich untersucht. Im März lagen sie 11,29 EUR über bzw. 1,23 EUR unter Dynamik. Lage verlor im März 11,89 EUR gegenüber Dynamik. Der adaptive Retest ließ in den drei Hauptmonaten einen zusätzlichen Trade zu, der 5,58 EUR verlor.

## Wiederaufnahme auf dem Test-Laptop

Im Projektverzeichnis nacheinander mit python -m SnowLab.PerfectEntry.phase, dann phase_extra, phase_follow, phase_check, phase_report und report mit demselben Modulpräfix aufrufen. Vorhandene geprüfte Läufe in Backtests/PerfectPhase werden wiederverwendet. Keine parallelen MT5-Starts. Phase_follow testet erst nach der Analyse festgelegte Regeln, phase_check den separaten, im Projekt bekannten März 2025. V3 unter Forschung → Perfect Entry V3 öffnen. Die Rohdaten bleiben lokal.
