# Ultima · Bot-Labor

Die Oberfläche startet per Doppelklick auf START_ULTIMA.bat oder in PowerShell mit `py -3.13 .\ultima_gui.pyw`. Eine neue Installation benötigt zusätzlich `py -3.13 -m pip install -r requirements.txt`. Die App liest zuerst den letzten abgeschlossenen lokalen Lauf oder die Referenz. „Alle testen“ berechnet alle sechs Ansichten mit dem gewählten Startbetrag. Die App hat keine Verbindung zum Broker. „MT5-Ticks“ und „Archiv“ zeigen separate, fest gespeicherte Ergebnisse.

## 100 EUR pro Modell

| Modell | Basis | Stress | Abschlüsse Basis | Max. Rückgang nach Abschlüssen |
|---|---:|---:|---:|---:|
| SNOW5 mit Puffer, Näherung | 117,89 € | 104,19 € | 50 | 4,27 % |
| SNOW5 R2, Signal-Replay | 100,00 € | 100,00 € | 0 | – |
| V16 | 108,75 € | 109,06 € | 3 | 0,00 % |
| V20 Hybrid | 109,76 € | 116,99 € | 27 | 6,44 % |
| V20 Turbo | 35,30 € | 46,69 € | 52 | 83,79 % |
| GoldWF | 68,33 € | 70,26 € | 546 | 32,17 % |

Die Konten sind getrennt. Rückgänge zwischen Abschlüssen können deutlich größer sein. Die drei V16-Gewinner reichen für eine belastbare Bewertung nicht aus. Bei Turbo fiel der Kontostand von 197,39 € Ende Januar auf 93,17 € Ende Februar. Höhere Kosten ändern die Auswahl ausführbarer Trades und die Positionsgrößen. Deshalb können einzelne Stressläufe besser ausfallen.

## Was bedeutet die Archivzahl 458,79 %?

Der historische Bericht nennt 6.000 USD Start, 33.527,65 USD Ende, 336 Trades, 11,77 % maximalen Drawdown und vier Risikoüberschreitungen vom 26.06.2025 bis 20.11.2026. Die Datei history_buffer.csv und der ausführbare damalige Algorithmus lagen nicht vor. Die neue Rechnung verwendet die ersten fünf Module des vorhandenen R2-Bots als Annäherung. Der historische Gewinn ist nicht bestätigt.

Die Eingabedatei signals.csv enthält vor der Portfolioprüfung zugelassene Signale. September bis November 2025 stammen aus dem archivierten R2All-Test. Ab Dezember 2025 stammen sie aus dem neuen MT5-Ticktest mit allen 13 Modulen. Die Goldmodule 0 bis 4 wurden mit dem separaten Durchlauf der Maske 31 abgeglichen. Alle 286 stimmten nach Minute, Modul und Richtung überein. Das bestätigt keine Ausführung. Die Berechnung verwendet die ursprünglichen Stop- und Zielabstände ab einem neuen Einstieg und vereinfacht das Positionsmanagement. Sie bildet die R2-Logik für Trailing, Priorität und gestaffelte Risikoreduktion nicht vollständig ab.

Mit je 100 € und 0,25 % Risikogrenze im nativen Fünf-Modul-Test scheiterten alle 286 Kandidaten am Mindestlot. Der Python-Näherungstest verwendet bis zu 1 % pro Position. Die Ausführung erfolgt am nächsten Minuten-Open. Bei zwei Minuten Verzögerung bleiben 111,46 €, bei fünf Minuten 110,22 € unter sonst unveränderten Monatsentscheidungen. Die ersten und letzten Testmonate lieferten gemeinsam rund 17,13 € des Gewinns von 17,89 €. Das ist eine starke Konzentration.

## Verfahren und Annahmen

Elf separate Testmonate von Dezember 2025 bis Oktober 2026. Für V16, Hybrid, Turbo und die beiden Replays werden jeweils die unmittelbar vorherigen drei Monate mit dem ursprünglichen Kapital ausgewertet. Das Kriterium ist Rendite in Prozent abzüglich der Hälfte des prozentualen Drawdowns. Optionen ohne Trades rangieren zuletzt. Bei Gleichstand gilt die erste Option. Das Kapital wird von Testmonat zu Testmonat weitergetragen, Positionen am Monatsende geschlossen und interne Zustände zurückgesetzt. Die Stressrechnung nutzt dieselben Monatsentscheidungen. Die vorhandene [GoldWF-Methode](../GoldWF/README.md) nutzt vier Monate Training und 30 Mindesttrades. Alle Daten wurden bereits in der Entwicklung verwendet. Die Walk-Forward-Trennung ist zeitlich, keine unabhängige Bestätigung auf unbekannten Daten.

- V16 verwendet das Demo-Modulset und Filter 0, 1 oder 3. Hybrid verwendet die V20-Engine mit Legacy-Risikofaktor 1 oder 2. Die Modellkosten sind Spread mit Untergrenze, Slippage und Tagesfinanzierung der jeweiligen Engine mit Faktor 1,5 bzw. 2,25. Keine zusätzliche separate Orderprovision. Die Modelle begrenzen Nominalwert und rechnen mit 25 % Risikopuffer.
- Turbo testet die vorhandenen Modi 6 und 0 mit 20-facher Brokergrenze und maximal 95 % Marginauslastung beim Einstieg. M5-Spread mindestens 1,50 USD je Unze, Slippage 0,12 USD, Finanzierung 0,50 USD pro Tag und Unze. Stress erhöht diese drei Positionen um 50 %. Die Provision bleibt bei 0,01 % je Seite. Ein möglicher Reservebetrag wird zum nächsten Monatsstart wieder mit dem Kontostand zusammengeführt.
- Gold-Replay mit höchstens zwei gleichgerichteten Positionen, 10 % Stop-Risikopuffer, 7,5-fachem Nominalwert und 2 % maximalem geplantem Gesamtrisiko. SNOW5 verwendet 0,75 oder 1 % je Einstieg und Kostenfaktor 2 bzw. 3. R2-Replay verwendet 0,125 oder 0,25 % und Faktor 1 bzw. 1,5. Basis bei Gold sind mindestens 0,20 USD Spread, 0,10 USD Slippage pro Seite und 8 € je Lot für beide Seiten. Für Nasdaq gelten 0,9 Punkte Mindestspread, 1 Punkt Slippage je Seite und 2 € je Lot. Tagesfinanzierung pauschal 0,025 %. Umrechnung über den letzten abgeschlossenen EURUSD-Minutenkurs. Bei unklarer Reihenfolge von Stop und Ziel zählt der Stop zuerst.
- Minutenkurse ersetzen keine Ausführungsbestätigungen. Aktuelle Kontogebühren, Tickreihenfolge und mögliche Preisabweichungen sind in diesen Python-Läufen nicht unabhängig gemessen. Die verschiedenen Risikobudgets und Kostenmodelle erlauben keinen direkten Leistungsvergleich bei identischem Risiko.

## Reproduktion

Vom Repository-Stamm aus ausführen.

```powershell
py -3.13 BotLab/run.py --capital 100
py -3.13 BotLab/verify.py BotLab/local
py -3.13 BotLab/delay.py
```

[Übersicht](reference/summary.csv) · [Monate](reference/folds.csv) · [Training](reference/training.csv) · [Trades](reference/trades.csv) · [Verzögerungen](reference/delay.csv). Die GoldWF-Referenzen stehen im eigenen GoldWF-Ordner. Der Prüfer kontrolliert Monatsgrenzen, Auswahl, Salden, Trade-Zahl und Treffer. Die Verzögerungsanalyse verwendet die 100-€-Referenz.

Die optionale Datei tester.ps1 führt auf Windows bei geschlossenem OANDA-TMS-MT5 einen separaten Strategietest aus. Sie kompiliert die Repository-Version in einem neuen Expertenordner und startet den lokalen Tester mit abgeschaltetem Chart-Handel. Maske 31 umfasst fünf Goldmodule, 8191 alle 13 Module. Die Berichte stehen unter MetaQuotes/Terminal/Common/Files. Diese Prüfung nutzt einen fortlaufenden Zeitraum mit festen Einstellungen und ist vom monatlichen Python-Walk-Forward getrennt. Für die verwendete Tester-Konfiguration gelten 1:20 Hebel, 0,25 % Einzelrisiko, 0,5 % Gesamtrisiko, 1 % Tagesgrenze, RiskScale 1, AdaptiveRisk aus und ResearchCostGate an. Die Einstellungen weichen von den Quellcode-Vorgaben ab. Die Kostenparameter des EA fließen in die Zulassungs- und Risikoprüfung ein.

### Native MT5-Prüfung mit 100 EUR

Beide Läufe von Dezember 2025 bis einschließlich Oktober 2026 verarbeiteten 323.097 beobachtete Minuten. Bei Maske 31 blieben nach den Kostenfiltern 286 von 314 Signalen. Bei Maske 8191 blieben 1.668 von 1.971 Signalen. Alle scheiterten am Mindestlot. Kontoendstand in beiden Läufen 100 EUR ohne Trades. Das Journal meldete 21.297 nicht verarbeitete Gold-Minuten und beim vollständigen Lauf 22.470 nicht verarbeitete Nasdaq-Minuten. Eine vollständige Signalabdeckung ist daher nicht belegt. [Monatszahlen für 13 Module](mt5_months.csv).
