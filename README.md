# Ultima-Tradebot

## Ultima mit SNOW5 V203

**START_ULTIMA.bat** öffnet die korrigierte MT5-Variante aus dem Archiv. Die Oberfläche bietet 52 Ansichten mit R12, 43 V203-Tickprofilen, C++ V202/V203 sowie den sechs bisherigen Simulationen. Beim Start läuft kein neuer Test.

[V203-Tickvergleich zum lokalen Öffnen](SnowLab/Forschung.html) · [Bedienung, Installation und Prüfungen](SnowLab/README.md) · [Interaktiver Bericht zum lokalen Öffnen](SnowLab/SNOW5-Bericht.html) · [C++-Gegenproben](SnowData/Sensitivitaet/Vergleich.csv)

## 100 EUR mit und ohne monatliche Einzahlung

`& ".\START_ULTIMA.bat" Konto100` öffnet die vier historischen Close10-Szenarien. [Kontocheck, Monatsplan und Demoanleitung](SnowLab/START_100_EUR.md) beschreiben die gemessene Gold-Margin und die Grenzen des separaten Chart-Kandidaten. Der Chart-Code kann bei manueller Freigabe echte Orders senden. Er ist standardmäßig deaktiviert und noch nicht im laufenden Markt validiert. Die Desktop-App simuliert ausschließlich.

## Desktop-App starten

Direkt zum archivierten Profil **V203 MT5 · K11 Trendprüfung** mit +6.515,48 % im historischen MT5-Test führt im Projektordner der PowerShell-Befehl `& ".\START_ULTIMA.bat" Fade`. Die früheren Profile sind mit `Close10`, `Clock`, `Pro` und `Second` verfügbar. Ohne Profil startet weiterhin K9. Der [Vergleich der Einstiege](SnowLab/README.md) beschreibt die Versuche und die Grenzen des Tests.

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
