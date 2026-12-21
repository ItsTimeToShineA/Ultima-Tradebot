# Ultima-Tradebot

## Strategien und Wochencheck

Der **Jahrescheck** vergleicht Radar mit Dynamik in zwölf überlappenden Jahresfenstern bei 1:20. Direktstart über `& ".\START_ULTIMA.bat" Jahrescheck`. Die Katalogrendite von Radar bezieht sich wie bei den übrigen MT5-Profilen nur auf die Dezemberwoche. [Jahresergebnisse und Regeln](SnowLab/Marktphasen/README.md) · [Jahresläufe](SnowLab/Marktphasen/Jahre.csv) · [Signalprüfung](SnowLab/Marktphasen/Phasen.csv)

Unter **Einstiege** zeigt Ultima die Entscheidungen von Kompass und Impuls neben Dynamik. Ein Doppelklick auf ein Signal mit Dynamik-Ergebnis öffnet den Vergleichstrade. Direktstart aus dem Projektordner über `& ".\START_ULTIMA.bat" Einstiege`. [Filterregeln und Testergebnisse](SnowLab/Kompass/README.md)

Alle 71 Katalogeinträge starten mit **1.500 €**. Die 63 MT5-Profile zeigen den 14.–18. Dezember 2026. Die acht älteren Simulationen verwenden Dezember 2025 bis Oktober 2026 und sind getrennt zu beurteilen. Im **Sparplan** sind ab Februar 2025 monatlich 250 € voreingestellt. Der **Kostentest** zeigt die Folgen zusätzlicher Ausführungskosten. Das Risikoarchiv behält die ursprünglichen Beträge und Zeiträume.

`& ".\START_ULTIMA.bat"` öffnet 71 archivierte Strategien und Varianten in Entwicklungsreihenfolge. Mit **Neueste** gelangst du ans Ende. **Wochencheck** zeigt die Vergleichstests von Dynamik und Balance, auch direkt über `& ".\START_ULTIMA.bat" Wochencheck`.

[Strategiekatalog](SnowLab/Start1500/Katalog.csv) · [Vergleich außerhalb des Referenzzeitraums](SnowLab/Robustheit/README.md) · [Einzelne Wochen](SnowLab/Robustheit/Wochen.csv)

## Archiv der adaptiven Risikoanalyse

`& ".\START_ULTIMA.bat" Dynamik` öffnet die frühere Risikoansicht über dem Confirm9-Dashboard. Unter **Durchlauf** bleibt die Handelshistorie erhalten. **Fenster** vergleicht gleich lange Ausschnitte, **Quartale** startet pro Quartal mit frischem Konto und **Kapital** vergleicht 100 €, 500 € und 5.000 € ohne Einzahlungen.

Dynamik erreichte +6.578,76 % nur im bekannten Referenzlauf mit Neustart. Im durchgehenden Test ab Januar 2025 waren es +4.579,01 %. Die neun überlappenden Fenster erreichten jeweils weniger als 6.000 %. [Regeln, Ergebnisse und Grenzen](SnowLab/Adaptiv.md)

## Trade-Journal, Sparplan und Risikoprüfung

Im Projektordner öffnet `& ".\START_ULTIMA.bat" Schutz` die Verlustphasen und `& ".\START_ULTIMA.bat" Sparplan` die Monatsplanung. Ein Doppelklick auf einen V203-MT5-Trade öffnet den Chart. [Anleitung und Grenzen der Tests](SnowLab/Schutz.md)

## Ultima mit SNOW5 V203

**START_ULTIMA.bat** öffnet den Strategiekatalog. Das Hauptfenster bietet 56 Ansichten mit R12, 47 V203-Tickprofilen, C++ V202/V203 sowie den sechs bisherigen Simulationen. Beim Start läuft kein neuer Test.

[V203-Tickvergleich zum lokalen Öffnen](SnowLab/Forschung.html) · [Bedienung, Installation und Prüfungen](SnowLab/README.md) · [Interaktiver Bericht zum lokalen Öffnen](SnowLab/SNOW5-Bericht.html) · [C++-Gegenproben](SnowData/Sensitivitaet/Vergleich.csv)

## Zeitvergleich der V203

`& ".\START_ULTIMA.bat" Zeitraeume` öffnet die [zehn zusätzlichen MT5-Tests](SnowLab/README.md#zeitprüfung) neben den beiden Referenzläufen. Beim gleich langen Test ab Januar 2025 endeten Fade und Confirm9 mit −3,32 %. Beim Neustart im Juni 2025 verlor Fade 18,86 %. Die rund 6.500 % aus der Referenz haben sich nicht bestätigt.

## 100 EUR mit und ohne monatliche Einzahlung

`& ".\START_ULTIMA.bat" Konto100` öffnet die vier historischen Close10-Szenarien sowie die Monatspläne für Fade und Confirm9. [Kontocheck, Monatsplan und Demoanleitung](SnowLab/START_100_EUR.md) beschreiben die gemessene Gold-Margin und die Grenzen des separaten Chart-Kandidaten. Der Chart-Code kann bei manueller Freigabe echte Orders senden. Er ist standardmäßig deaktiviert und noch nicht im laufenden Markt validiert. Die Desktop-App simuliert ausschließlich.

## Andere Zeiträume

`& ".\START_ULTIMA.bat" Zeitraeume` öffnet die gesonderten MT5-Läufe von Fade und Confirm9 mit jeweils 5.000 EUR Startkapital. Ein Doppelklick lädt den jeweiligen Lauf. Die unabhängigen Kontostarts verwenden teilweise dieselben Kurse. Die Daten außerhalb des Entwicklungszeitraums reichen für eine Bestätigung der hohen Rendite mit K9 nicht aus.

## Desktop-App starten

Direkt zum archivierten Profil **V203 MT5 · KI K9 Bestätigung** mit +6.578,76 % im historischen MT5-Test führt im Projektordner der PowerShell-Befehl `& ".\START_ULTIMA.bat" Confirm9`. Die früheren Profile sind mit `Fade`, `Close10`, `Clock`, `Pro` und `Second` verfügbar. Ohne Profil startet weiterhin K9. Der [Vergleich der Einstiege](SnowLab/README.md) beschreibt die Versuche und die Grenzen des Tests.

Doppelklick auf **START_ULTIMA.bat** oder in PowerShell im Projektordner `py -3.13 .\ultima_gui.pyw`. Die [Anleitung und der 100-Euro-Vergleich](BotLab/README.md) erläutern die sechs Ansichten, die Unterschiede zwischen Signal-Replay und MT5-Test sowie die Grenzen des historischen SNOW5-Berichts. Die App simuliert ausschließlich.

## Aktueller Forschungsstand

* [V20](V20/README_V20.txt) enthält den Python-Backtester für Hybrid und Turbo mit den historischen Brokerdaten im Stammordner. Die V16-Dateien bleiben für Vergleiche erhalten.
* [SNOW5 R2](SNOW5_R2/README_DE.md) ist eine separate MT5-Version auf Basis von V203. Den Ordner nach MQL5/Experts kopieren, SNOW5_R2.mq5 in MetaEditor kompilieren und nur im Strategietester verwenden. Symbolnamen mit dem Broker abgleichen. Ein vollständiger R2-Ticktest steht aus.
* [Scalping](research/scalping/Bericht_DE.md) enthält die separate SPY- und Aktienstudie mit 1 bis 15 Minuten Haltedauer. Die untersuchten Regeln waren im Mittel nach Kosten negativ. Die Rohdaten der Studie sind separat erforderlich.

## Python unter Windows

Im Stammordner in PowerShell ausführen.

```powershell
py -3.13 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe V20\V20_Test.py --data . --out V20\Results
.\.venv\Scripts\python.exe V20\V20_Turbo_Test.py --data . --out V20\Results
```

Die V20-Skripte vereinheitlichen Zeitstempel vor der Umrechnung in Minuten und Sekunden auf Nanosekunden. Die V18-Referenzprüfung mit den enthaltenen Daten erwartet 3.598,07 EUR. Dieser Wert dient dem Softwarevergleich. Die historischen Parameter wurden bereits anhand dieser Daten entwickelt. Es gibt keine Freigabe für Echtgeld.

## Regressionstest

Mit den unveränderten CSV-Dateien aus diesem Repository prüft `python check_regression.py` das archivierte V16-Replay, 50 Hybrid- und 60 Turbo-Szenarien in einem temporären Verzeichnis. V16 wird mit den gespeicherten Trades, der Equity und der Zusammenfassung verglichen. V20 prüft die Referenz, die Szenarien und die Kontorechnung. Der Test ersetzt keine Auswertung auf neuen Marktdaten.

Für eigene V16-Läufe einen separaten Ausgabeordner verwenden. Die Referenzdateien in Demo_Lokal bleiben so erhalten. Für die separate Scalping-Studie werden zusätzlich pyarrow und externe Kursdateien benötigt.

## Gold mit 100 EUR simulieren

[GoldWF mit Walk-Forward, Kostenvergleich und Testbericht](GoldWF/README.md) startet mit `py -3.13 GoldWF/run.py --capital 100`. Die Simulation arbeitet nur mit den CSV-Dateien im Repository.
