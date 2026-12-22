# Ultima V205 – Lernlabor

Der Forschungszweig ergänzt V203 Dynamik um eine automatische chronologische Auswertung. Der Expert Advisor und die Risikoregeln bleiben unverändert.

## Bedienung

- In Ultima unter **Forschung → V205 Lernlabor** öffnen. Alternativ `START_ULTIMA.bat V205`.
- **Bericht öffnen** lädt die letzte lokale Auswertung oder den mitgelieferten Bericht.
- **Neu lernen und auswerten** liest die vorhandenen MT5-Archive erneut, erstellt die Erfahrungsdatenbank und öffnet den aktualisierten Bericht.
- Ohne Oberfläche funktioniert `python -m SnowLab.V205.research`. Mit `--interval 3600` wiederholt der laufende Prozess die Archiv-Auswertung stündlich, bis er beendet wird. Er startet keine neuen MT5-Tests und sammelt keine Live-Kurse. Ein neues Training mit neu eingehenden Kandidaten erfordert eine entsprechende Datenquelle und einen erweiterten Import.
- Ausgabe standardmäßig in `Backtests/V205` mit `experience.sqlite`, `decisions.json`, `results.json` und `report.html`.
- Tests mit `python -m unittest SnowLab.V205.test_learning SnowLab.V205.test_research -v`.

Python 3.10+ genügt für den Offline-Code. Die Ultima-Oberfläche nutzt weiterhin ihre bestehenden Abhängigkeiten.

## Daten und Grenzen

Die Auswertung prüft Positionen, geplantes Geldrisiko, gebuchte Nettoergebnisse, Hebel und Kontostart gegen die MT5-Zusammenfassung. Aus dem Januar-2025-Fenster stammen 732 Trades. Aus dem Dezember-2025-Fenster werden nur die 996 Trades mit Einstieg ab Januar 2026 verwendet. Die beiden Konten haben unterschiedliche Vorhistorien. Wir simulieren keine durchgehende Kontokurve.

Die vier festen Filter lernen aus den bereits abgeschlossenen Kandidaten. Das Modulmodell unterscheidet Symbol und Modul, das Richtungsmodell zusätzlich Long und Short. Kontext verwendet außerdem die Brokerstunde, das geplante Chance-Risiko-Verhältnis und den Kostenindikator aus dem Fill. Marktposition lernt zusätzlich getrennt aus M15- und H1-Spannenposition und M15-Bewegungseffizienz, rekonstruiert aus vollständig abgeschlossenen M5-BID-Bars. M15 verlangt 20 aufeinanderfolgende vollständige Bars. H1 nutzt die letzten 20 vollständigen Bars innerhalb von 72 Stunden, die jüngste muss weniger als drei Stunden alt sein. So werden tägliche Handelspausen berücksichtigt. 1.352 Trades haben beide Merkmale. Fehlende Werte führen bei diesem Filter zu keiner Sperre. Das sind Informationen am Ausführungszeitpunkt. Für die spätere Verwendung vor Orderfreigabe müssen sie aus den vorab verfügbaren Signaldaten rekonstruiert werden. Verwendet werden mindestens 30 bekannte Ergebnisse für eine Sperre und eine Glättung von 30 Beobachtungen. Die Modelle sehen auch die späteren Ergebnisse ihrer abgelehnten Kandidaten. Die Regelvarianten werden getrennt ausgewertet. Das 2026-Ergebnis ist eine chronologische Prüfung auf bereits bekannten Entwicklungsdaten. Die eingefrorene 2027-Prüfung bleibt unangetastet.

Die historische Analyse ergibt Ende November 2026 für Dynamik +161,3708 R, für Kontext +156,4633 R. Kontext hat einen kleineren additiven Rückgang abgeschlossener R-Ergebnisse (9,4176 statt 11,5405 R). Bei einem zusätzlichen Abzug von 0,02 R pro Trade beträgt die Summe 142,1833 statt 141,4508 R. Marktposition erreicht 2026 +164,6631 R mit 911 Trades und 10,5984 R Rückgang gegenüber 996 Trades und 11,5405 R bei Dynamik. 2025 liegt Marktposition mit +22,3658 R unter den +24,4777 R der Referenz. Die Varianten sind noch keine neuen Portfoliotests. Insbesondere fehlen veränderte Positionsgrößen, verdrängte Signale und Margin-Wechselwirkungen.

Das Paarjournal bildet Originalrichtung und Gegenrichtung mit getrennten simulierten Ausstiegen ab. In einer zweiten, getrennten Auswertung lernt ein fester Filter aus den vergangenen Paarergebnissen, ob er Originalrichtung, Gegenrichtung oder Pause wählt. Die beiden Pfade müssen vollständig abgeschlossen sein. Ein Paar ohne passende Fill-Signalminute, Modul und Richtung ist ein möglicher verpasster Kandidat. Dies kann auch durch legitime Limits oder die Signalzuordnung bedingt sein. Paar-R und gebuchtes Netto-R haben unterschiedliche Berechnungen und werden nicht zusammengerechnet.

In der Paar-Simulation erreicht die Lernvariante 2025 +7,3405 R (Original −56,2936 R) und 2026 +227,4781 R (Original +154,3523 R). Die simultane Ausführbarkeit und Netto-Handelsprofitabilität sind noch nicht nachgewiesen. Die Software hat keine Regel für automatische Live-Freigabe.

Die Fehleranalyse zeigt Beobachtungen über verlorene Trades nach günstiger Bewegung und über Gewinnabgaben. Die MFE/MAE-Angaben sind die vorhandenen BID-Kerzen-Näherungen. Unbekannte Pfade bleiben leer. Ein Verlust oder eine Abgabe beweist keinen Fehler. Die Erfahrungsdatenbank speichert die ausgeführten Trades; die Paar-Simulation wird separat im Bericht ausgewertet.

## Nächste empirische Prüfung

Die ursprüngliche Richtung und den lernenden Paarfilter mit identischen Kosten und Portfoliogrenzen als getrennte MT5-Tester-Profile prüfen. Vorher die Ausführungssignale inklusive Ablehnungen sowie die Marktposition auf abgeschlossenen M15/H1/H4-Kerzen protokollieren. Erst dann darf ein Vergleich von Rendite, Equity-Drawdown und Tradeanzahl als Ergebnis einer neuen Handelsstrategie betrachtet werden. Die lokale Oberfläche wurde im Code ergänzt; der Windows-Start und neue Ticktests sind in der Linux-Umgebung nicht ausführbar.

## V205 im MT5-Strategietester

Das neue Tester-Lernmodul nutzt die vorhandene tickbasierte Paar-Simulation direkt im Expert Advisor. Jeder zulässige ursprüngliche Goldkandidat startet weiterhin die simulierten Original- und Gegenrichtungspfade. Sobald beide Pfade beendet sind, wird ihr R-Ergebnis gespeichert. Erst ab der nächsten beobachteten Sekunde darf es einen späteren Einstieg beeinflussen. Der Lernstand startet für jeden MT5-Lauf leer. Nächste Entscheidungen werden nach Modul und ursprünglicher Richtung aus den Mittelwerten der letzten vollständig bekannten Paarergebnisse abgeleitet (alle bisherigen Beobachtungen, mindestens 30). Gleichstände bevorzugen die Originalrichtung.

Siebzehn Profile bleiben separat:

| Profil | Verhalten |
|---|---|
| Dynamik | Unveränderter ursprünglicher EA |
| Beobachten | Lernt und protokolliert Entscheidungen; führt stets die ursprüngliche Regel aus |
| Pause | Pausiert auch dort, wo die Gegenrichtung historisch besser war |
| Richtung | Prüft Originalrichtung, Gegenrichtung oder Pause; ein Richtungswechsel wird erneut durch alle ursprünglichen Orderprüfungen geführt |
| MarktPause | Pause unter Berücksichtigung der aktuellen M15/H1-Marktposition |
| MarktRichtung | Original, Gegenrichtung oder Pause unter Berücksichtigung der Marktposition |
| AktuellPause | Pause anhand der letzten 60 abgeschlossenen Paarergebnisse |
| AktuellRichtung | Original, Gegenrichtung oder Pause anhand der letzten 60 abgeschlossenen Paarergebnisse |
| 120Pause | Pause anhand der letzten 120 abgeschlossenen Paarergebnisse |
| 120Richtung | Original, Gegenrichtung oder Pause anhand der letzten 120 abgeschlossenen Paarergebnisse |
| NetPause | Original oder Pause anhand des erwarteten Originalpfad-R nach 0,05 R Zusatzkosten |
| Beobachten1Gold | Kontrolllauf mit maximal einer offenen Goldposition und ohne Lernfilter |
| NetPause1Gold | Wie NetPause, zusätzlich maximal eine offene Goldposition |
| HierarchieNetPause | NetPause mit gemeinsamem Modulwissen bis 30 bekannte Ergebnisse der konkreten Richtung vorliegen |
| HierarchieNetPause1Gold | Wie HierarchieNetPause, zusätzlich maximal eine offene Goldposition |
| Selektiv3Gold | Hierarchischer Kostenfilter; zweite/dritte Goldposition nur bei zusätzlichem Richtungsnachweis |
| Hierarchie2Gold | Hierarchischer Kostenfilter mit maximal zwei Goldpositionen |

Die Marktmodelle bilden acht Kontexte aus M15- und H1-Spannenposition (unter/über der Mitte) und M15-Bewegungseffizienz (unter/ab 0,35). Nur vollständig abgeschlossene M5-Gruppen werden herangezogen. Das Kontextmodell benötigt mindestens 15 abgeschlossene Beobachtungen in demselben Kontext und 30 auf Modulebene. Die Kontextsummen werden mit 30 Beobachtungen des übergeordneten Modul-Richtungs-Mittelwerts geglättet. Wenn die Historie oder abgeschlossene Kerzen fehlen, bleibt die Entscheidung beim allgemeinen Modell.

Die Aktuell- und 120-Varianten begrenzen ihr Gedächtnis auf die jüngsten 60 bzw. 120 vollständig bekannten Paarergebnisse **je Modul und ursprünglicher Richtung**. Damit können sich ältere Ergebnisse aus dem Lernstand entfernen. Die ersten 29 Beobachtungen bleiben eine Lernphase. Ergebnisse einer laufenden Sekunde werden auch bei der Ringstruktur erst in einer späteren Sekunde verfügbar. Die Prüfgrenzen wurden für diesen Vergleich festgelegt; weitere Fenster bleiben zur Überprüfung erforderlich.

Der Richtungswechsel verwendet den Abstand und das Zielverhältnis des ursprünglichen Paares als Ausgangspunkt. Die Broker-Rundung, Spread- und Kostenprüfungen, die Richtungsregeln, Konflikte, Positionsgrößen und Margin-Limits können die neue Order ablehnen oder verändern. Es gibt keine automatische zweite Richtungsumkehr. Bei begrenzten Wiedereinstiegen nach einem Verluststopp bleibt die ursprüngliche Richtung bestehen. US100/K12 bleibt unverändert. Damit kann eine lernende Richtungsentscheidung nicht unmittelbar mit der theoretischen Paar-Rendite gleichgesetzt werden.

**Bedienung:** In Ultima im V205 Lernlabor das Fenster wählen und **MT5-Vergleich starten** klicken. Standardmäßig laufen Dynamik, Beobachten, Pause, NetPause1Gold, Beobachten1Gold, HierarchieNetPause1Gold, Hierarchie2Gold und Selektiv3Gold. Die Option **Alle 17 Profile** ergänzt die übrigen Varianten. Unter **Paarvergleich** ist die historische Vorprüfung abrufbar. Alternativ im Projektordner unter Windows bei geschlossenem MT5:

```powershell
py -3.13 -m SnowLab.V205.mt5 --window 01
py -3.13 -m SnowLab.V205.mt5 --window 12
```

Die Fenster 01–12 reichen rollierend von Januar–Dezember 2025 bis Dezember 2025–November 2026. Fenster L prüft Januar 2025 bis November 2026 ohne Neustart des Lernstands zum Jahreswechsel. Sein Bericht weist zusätzlich die gebuchte Rendite 2026 bezogen auf den Anfangssaldo 2026 aus (kein Equity-Ergebnis). Jedes Profil startet mit 1.500 EUR, 1:20, ohne Einzahlungen und mit echten Ticks im bisherigen OANDA-MT5-Setup. Beobachten dient als Kontrolle, um festzustellen, ob das reine Protokollieren Dynamik verändert. Die Testergebnisse werden mit Quellenfingerabdruck archiviert. Bei unveränderten Quellen werden bereits verifizierte Ergebnisse wiederverwendet. Auswertbare neue Tests erscheinen unter `Backtests/V205/MT5/<Fenster>`. Ein Misslingen der Kontrolle wird im Bericht ausgewiesen. Einzelne fertiggestellte Tests bleiben gespeichert.

Die Python-Auditprüfung rekonstruiert aus den Zeitstempeln der Lernereignisse jede Entscheidung und gleicht alle gültigen Lernpaare mit dem Paarjournal ab. Kein Ergebnis aus derselben Sekunde darf in den Lernstand gelangen. Der EA wird in einer temporären Kopie verändert; die ursprünglichen V203-Dateien und die eingefrorene 2027-Prüfung bleiben unverändert. Der vorhandene EA verweigert Betrieb außerhalb des Strategietesters, einschließlich Chart- und Echtgeldbetrieb.

### Vorprüfung mit archivierten Paaren

[Interaktiver Paarvergleich](pair_benchmark.html) · [Ergebnisse der Paar-Vorprüfung](pair_benchmark.json) · `python -m SnowLab.V205.pair_benchmark`

Bei neu gestartetem Lernstand und vollständigen Paaren (ohne zensierte Pfade) ergibt sich:

| Profil | Jan.–Dez. 2025 (1.380 Paare) | Dez. 2025–Nov. 2026 (2.211 Paare) |
|---|---:|---:|
| Original | −56,2936 R | +159,2421 R |
| Pause | +31,7566 R | +185,7751 R |
| Richtung | +7,3405 R | +183,1998 R |
| MarktPause | +12,7592 R | +173,8579 R |
| MarktRichtung | −23,5025 R | +172,6166 R |
| AktuellPause | +23,6429 R | +186,6099 R |
| AktuellRichtung | +22,7073 R | +250,1857 R |

Die einfache Pause übertraf die MarktPause in beiden Fenstern. Auch MarktRichtung blieb unter Richtung. Der Kontext war bei 1.168 bzw. 1.800 Paaren verfügbar und wurde nach Erreichen der Stichprobengrenze bei 537 bzw. 924 Paaren genutzt. AktuellRichtung verbesserte die Paar-Summe gegenüber Richtung in beiden Fenstern, während die einfache Pause im ersten Fenster weiterhin vorn lag. Die priorisierte Testreihe verwendet daher zusätzlich AktuellRichtung. Diese Vorauswahl beruht auf bekannten Entwicklungsdaten und beweist keine Übertragbarkeit. Dies ist eine neue, separate Vorprüfung und keine neue MT5-Ausführung. Die Paar-R-Ergebnisse benutzen die bereits im EA berechneten simulierten Pfade mit Kostenmodell. Der spezielle Schutz für Wiedereinstiege lässt sich aus dem Paarjournal allein nicht rekonstruieren. Eine neue Simulation mit Broker-Lots, belegten Slots, Risikobudget und Positionsmanagement steht aus.

Bislang wurden alle siebzehn Quellkopien erzeugt, die Python-Tests und die historische Paar-Vorprüfung ausgeführt. MetaEditor und Windows-MT5 stehen in der Entwicklungsumgebung nicht zur Verfügung. Die MQL5-Kompilierung und neuen Tickläufe sind deshalb noch offen. Es liegen keine neuen Portfolio-Renditen für diese Profile vor.

`python -m unittest SnowLab.V205.test_learning SnowLab.V205.test_research SnowLab.V205.test_mt5 SnowLab.V205.test_meta SnowLab.V205.test_guard SnowLab.V205.test_diagnostics SnowLab.V205.test_capacity SnowLab.V205.test_campaign SnowLab.V205.test_resilience -v` prüft die Software. `python -m SnowLab.V205.mt5 --prepare --output Backtests/V205/MT5Preparation` erstellt die acht priorisierten isolierten Quellkopien ohne MT5. Für alle siebzehn `--profiles Dynamik Beobachten Pause Richtung MarktPause MarktRichtung AktuellPause AktuellRichtung 120Pause 120Richtung NetPause Beobachten1Gold NetPause1Gold HierarchieNetPause HierarchieNetPause1Gold Selektiv3Gold Hierarchie2Gold` ergänzen.

### Kosten- und Rückgangsvergleich der Paar-Vorprüfung

Der Paarbericht enthält zusätzlich Profit Factor, additive Rückgänge nach Pfadausstiegszeit, Monatssummen sowie den festen Kostenstress von zusätzlich 0,02 R je ausgewähltem Pfad. Zeitgleiche Pfadausstiege werden verrechnet. Die Rückgangszahlen sind keine Equity-Drawdowns und enthalten keine offenen Positionen.

| Profil | Stress-R 2025 | Stress-R 2025/26 | Rückgang in R 2025 | Rückgang in R 2025/26 |
|---|---:|---:|---:|---:|
| Original | −83,8936 | +115,0221 | 109,9271 | 57,7542 |
| Pause | +18,9766 | +164,6151 | 39,4302 | 35,3937 |
| AktuellPause | +9,3229 | +161,0499 | 41,6884 | 31,5617 |
| AktuellRichtung | +0,2273 | +213,1857 | 51,1948 | 39,9271 |

Der Richtungswechsel mit jüngeren Erfahrungen hat im zweiten Fenster das höchste Ergebnis nach dem modellierten Kostenstress, im ersten Fenster bleibt ihm nur ein kleiner positiver Betrag. Der einfachere Pausenfilter fällt im ersten Fenster deutlich robuster aus. Beide bleiben getrennte Tester-Kandidaten. Der Bericht weist alle sieben Paar-Varianten und ihre Monatswerte aus.

### Rollierende Robustheit und Strategiewahl

[Zwölf-Fenster-Bericht](meta_report.html) · [Maschinenlesbare Ergebnisse](meta_results.json) · `python -m SnowLab.V205.meta`

Die Offline-Prüfung umfasst 21.403 vollständige simulierte Signalpaare in zwölf überlappenden Jahresfenstern, **keine unabhängigen Stichproben**. Sie vergleicht feste Lernvarianten mit einer automatischen Auswahl aus sieben Experten. Die Auswahl wird ausschließlich anhand zuvor abgeschlossener Paarpfade bewertet. MetaGlobal nutzt 120 jüngste abgeschlossene Empfehlungen, MetaModul nutzt bis zu 60 je Modul/Richtung mit globalem Rückfall. Die Auswahlmodelle bleiben Offline-Forschung.

| Profil | Positive Fenster bei +0,02 R Kosten | Schlechtestes Fenster | Median |
|---|---:|---:|---:|
| Original | 5/12 | −113,69 R | −53,25 R |
| Pause | 12/12 | +9,20 R | +42,62 R |
| 120Pause | 12/12 | +2,45 R | +49,77 R |
| AktuellRichtung | 10/12 | −22,79 R | +82,77 R |
| MetaGlobal | 8/12 | −41,25 R | +40,14 R |
| MetaModul | 9/12 | −11,85 R | +66,19 R |

Bei zusätzlichen 0,05 R bzw. 0,10 R Kosten sind für Pause nur noch 9 bzw. 3 Fenster positiv, für 120Pause 6 bzw. 5. Der Bericht enthält auch eine getrennte chronologische Fortführung über den Jahreswechsel (2025 aus Fenster 01, 2026 aus Fenster 12, ohne doppelte Signale im Überlappungsmonat). Sie ist ebenfalls Entwicklungsforschung und keine neue unabhängige Validierung. Die einfache Pause bleibt ein priorisierter MT5-Testkandidat, weil sie bei 0,02 R das beste schlechteste Fenster erreicht. Die automatische Expertenauswahl wird derzeit nicht in den EA portiert. Keine Live-Freigabe und keine neue Portfolio-Rendite.

### Neue Kosten- und Slotprüfung

[Kosten- und Slotbericht](guard_report.html) · [Maschinenlesbare Daten](guard_results.json) · `python -m SnowLab.V205.guard`

Neun Varianten wurden auf denselben vollständigen Paaren mit drei Zusatzkostenstufen (0,02 / 0,05 / 0,10 R) und drei Kapazitätsannahmen (unbegrenzt / 1 / 3 gleichzeitig offene Goldpfade) verglichen. Eine ausgelassene Order bleibt eine beobachtete Simulation. Die Kapazität wird erst nach dem Pfadausstieg freigegeben, spätere Ergebnisse werden nicht vorzeitig genutzt. 12 zensierte Paare der Archive bleiben mangels vollständiger Pfade unberücksichtigt. Keine Positionsgrößen- oder Portfolio-Simulation.

| Variante | Ohne Grenze: positive Fenster bei 0,05 R | 1 Pfad: bei 0,10 R | 3 Pfade: bei 0,05 R |
|---|---:|---:|---:|
| Original | 3/12 | 1/12 | 3/12 |
| Pause | 9/12 | 10/12 | 12/12 |
| NetPause | 11/12 | 12/12 | 12/12 |
| VorsichtRichtung120 | 10/12 | 9/12 | 11/12 |

NetPause lässt nach 30 bekannten Paaren den Originalpfad zu, sofern dessen mittleres R mindestens 0,05 R beträgt. Die Gegenrichtung ist kein Auswahlkriterium. Die Regel nutzt die vollständige bekannte Historie je Modul und Richtung. Die Kostenannahme ist ein fixer Zusatzpuffer, keine neu geschätzte reale Brokergebühr. VorsichtRichtung120 testet einen heuristischen Abschlag von einem empirischen Standardfehler, nicht einen statistisch belegten Konfidenzbereich. Bei unbegrenzten Slots erzielt es bei 0,10 R sieben positive Fenster und +25,44 R Median, bleibt aber Offline-Forschung.

Für NetPause werden zwei getrennte native Tester-Profile erstellt: mit unverändertem Portfoliolimit sowie maximal einer Goldposition. Beobachten1Gold dient als Vergleich ohne Lernfilter bei derselben Goldgrenze. NASDAQ und alle ursprünglichen Risikoprüfungen bleiben erhalten. Die Goldgrenze greift vor Orderausführung und wird nach dem Fill erneut überprüft. Wiederholte Einstiege behalten den ursprünglichen Schutz; ihre Ergebnisse können von der Paar-Simulation abweichen. Der unabhängige Python-Audit rekonstruiert den Kostenfilter und prüft die deklarierte Goldgrenze und rekonstruiert die gleichzeitig offenen Goldpositionen unabhängig aus dem Dealjournal. Eine MQL5-Kompilierung sowie neue echte Tick-Portfoliotests bleiben offen. Die drei neuen Profile sind ausschließlich für den Strategietester vorgesehen. Diese drei Profile werden im folgenden Hierarchie-Vergleich weiterhin berücksichtigt.

### Fehlerzuordnung und Lernen mit gemeinsamem Modulwissen

[Monats- und Modulbericht](diagnostics_report.html) · [Maschinenlesbare Daten](diagnostics_results.json) · `python -m SnowLab.V205.diagnostics`

Die fortgeführte Paar-Simulation umfasst 1.380 vollständige Kandidaten aus 2025 und 2.055 aus Januar–November 2026 ohne doppelte Kalenderzeiträume. Bei 0,05 R Zusatzkosten und einem offenen Goldpfad erreicht der Originalpfad in 2026 +80,3602 R bei 29,0411 R geschlossenem Pfad-DD; NetPause +80,1823 R bei 14,0248 R DD und 298 statt 806 ausgeführten Pfaden. Neun von elf Einstiegskohorten-Monaten 2026 sind positiv. NetPause pausiert 1.519 Kandidaten mit zusammen −119,3016 R hypothetischem Originalpfadertrag; weitere 238 werden wegen Kapazität blockiert und hätten zusammen +90,7216 R erzielt. Die Kapazitätsgrenze kostet also potenziellen Ertrag, auch wenn sie in den rollierenden Tests stabilisierend wirkt. K7 Daily wick stellt 939 Kandidaten mit insgesamt −124,1677 R innerhalb der pausierten Gruppe. Dieser Befund ergibt keine Regel, K7 unabhängig vom späteren Markt permanent auszuschalten.

| Kostenfilter | Schlechtestes von 12 Fenstern ohne Slotgrenze | Schlechtestes mit 1 Pfad | 2026 mit 1 Pfad |
|---|---:|---:|---:|
| NetPause | −6,3791 R | +19,2051 R | +80,1823 R |
| HierarchieNetPause | +12,6791 R | +25,5482 R | +73,4490 R |
| ModulNetPause | −0,7739 R | +16,4912 R | +67,7957 R |

HierarchieNetPause lernt bei weniger als 30 bekannten Paaren der konkreten Richtung aus beiden Richtungen desselben Moduls, anschließend wie NetPause aus dem richtungsspezifischen Lernstand. Auch der gemeinsame Stand muss mindestens 30 bekannte Paare enthalten, bevor eine Pause zulässig ist. Der Kostenpuffer bleibt 0,05 R. Die Regel erreicht in allen zwölf überlappenden Fenstern ohne Slotgrenze ein positives Ergebnis, mit einer Slotgrenze verbessert sie das schlechteste Fenster, bei niedrigerem fortgeführten 2026-Ertrag. Zwei zusätzliche native Tester-Kandidaten (mit und ohne Goldgrenze) sind deshalb vorbereitet; der unabhängige Audit prüft die rekonstruierten Modulwerte und den Rückfall auf den Modulstand. Die ursprüngliche Richtung bleibt bei Wiedereinstiegen wie bisher geschützt. ShadowStart30/60 (reine Beobachtung in der Startphase) und ModulNetPause bleiben Offline-Forschung. Die aktuelle Standardreihe priorisiert die acht Profile für den Kostenfilter- und Slotvergleich, die anderen bleiben auswählbar. Kein neuer nativer MT5-Ticktest, keine MQL5-Kompilierung, keine Live-Freigabe.

### Selektive Kapazitätsfreigabe und Reaktivierung

[Kapazitätsbericht](capacity_report.html) · [Maschinenlesbare Daten](capacity_results.json) · `python -m SnowLab.V205.capacity`

Die zusätzliche Offline-Prüfung untersucht zehn Varianten mit unveränderten Originalpfaden und 0,02 / 0,05 / 0,10 R Zusatzkosten. Die Selektiv-Regeln verlangen für eine zweite Position mindestens 0,15 R historischen mittleren Originalpfadertrag, für eine dritte mindestens 0,25 R. Beide Grenzwerte müssen im richtungsspezifischen Gesamtstand und im Gedächtnis der jüngsten maximal 60 vollständig bekannten Paare erreicht werden (jeweils mindestens 30 Ergebnisse). Der erste Slot folgt dem unveränderten Hierarchie-Kostenfilter. Diese festen Forschungshypothesen sind keine aus einem Parameter-Raster ausgewählten Optima. Alle Kandidaten bleiben beobachtbar, auch wenn sie nicht ausgeführt werden. Eine vorzeitige Verdrängung offener Positionen findet nicht statt.

| Profil | Minimum 12 Fenster (0,05 R) | Median 12 Fenster (0,05 R) | Max. Pfad-DD (0,05 R) | Fortgeführt Jan.–Nov. 2026 R |
|---|---:|---:|---:|---:|
| NetPause1 | +19,2051 | +29,9878 | 44,7129 | +80,1823 |
| Hierarchie1 | +25,5482 | +44,8966 | 39,9149 | +73,4490 |
| Hierarchie2 | +12,6905 | +39,9165 | 63,0757 | +117,8544 |
| Selektiv3 | +34,6246 | +63,6349 | 35,5547 | +100,4153 |

Selektiv3 erreicht bei 0,10 R Zusatzkosten zwölf positive überlappende Fenster. Die 80 zusätzlich ausgeführten Pfade in der fortgeführten 2026-Kohorte erzielen +15,556 R bei 0,05 R, jedoch sind diese Ergebnisse keine isolierte kausale Differenz zur Einzelposition. Die einfache Reaktivierung pausierter Richtungen anhand der letzten 60 Paare (Mittelwert mindestens 0,15 R) führte 2026 bei Reaktiv1 zu −2,9476 R auf den wiederzugelassenen Pfaden. Die Reaktivierungsvarianten bleiben deshalb Offline-Forschung.

Selektiv3Gold und Hierarchie2Gold sind als zusätzliche native Tester-Kandidaten vorbereitet. Selektiv3Gold prüft die tatsächliche Goldbelegung vor Lernentscheidung und erneut vor Orderausführung. Bei einer zusätzlichen Goldposition gilt die Qualitätsprüfung auch für Wiedereinstiege. Die normale Richtungsfreigabe bei Wiedereinstiegen bleibt wie zuvor geschützt. Hierarchie2Gold begrenzt die tatsächlichen Goldpositionen auf zwei, auch nach dem Fill. Beide behalten das bestehende Gesamtlimit von drei Positionen einschließlich NASDAQ und sämtliche ursprünglichen Cash-Risiko-, Margin-, Konflikt- und Kostenkontrollen bei. Der unabhängige Audit prüft die kausal verfügbaren 60 jüngsten Beobachtungen sowie Modul- und Richtungswerte, die Slotfreigabe und rekonstruiert die Goldbelegung bei gebuchten Fills. Bei Selektiv3Gold darf die tatsächliche Belegung die zuvor protokollierte Freigabebelegung nicht überschreiten. Die neue acht Profile umfassende Standardreihe priorisiert den direkten Vergleich der Slotvarianten. Keine Änderung der Risikoparameter. Alle Ergebnisse sind Entwicklungsforschung; die native Kompilierung und echte MT5-Portfoliotests stehen aus.

### Operative Stresstests

[Stressbericht](resilience_report.html) · [Maschinenlesbare Daten](resilience_results.json) · `python -m SnowLab.V205.resilience`

Zusätzlich zur Referenz werden 13 festgelegte Störungen auf allen zwölf bekannten, überlappenden Jahresfenstern angewandt: umgekehrte Reihenfolge bei gleichen Sekunden, 60 und 300 Sekunden Verzögerung von Pfadabschlüssen, 0,10 R dauerhafte Mehrkosten (zusätzlich zum bestehenden Abzug 0,05 R), zufällig ausgelassene 10 % der Signale, zufällige Brokertage mit 0,15 R Kostenstoß sowie kombinierte Ausfälle, Kostenstöße und Verzögerung. Die drei Zufallsvarianten jeder Gruppe sind reproduzierbar. Gestörte Ergebnisse werden erst zu den tatsächlichen simulierten Bekanntheitszeiten gelernt; es werden keine zukünftigen Gewinner oder Verlierer zur Wahl der Ausfälle verwendet. Die Szenarien verändern keine tatsächlichen Kursverläufe und sind keine empirischen Schätzungen von Brokerkosten oder Ausfallraten.

| Profil | Positive Stressfälle (156) | Schlechtestes Fenster R | Höchster geschlossener Pfad-DD R | Kombinierte Störung: Minimum R |
|---|---:|---:|---:|---:|
| Original1 | 45 | −129,7658 | 135,9955 | −87,4766 |
| NetPause1 | 149 | −16,9039 | 57,7876 | −9,5409 |
| Hierarchie1 | 152 | −5,8173 | 48,2110 | −1,9439 |
| Hierarchie2 | 149 | −35,5068 | 67,8262 | −10,5767 |
| Selektiv2 | 155 | −8,2560 | 43,0867 | +10,8399 |
| Selektiv3 | 155 | −0,6800 | 43,8765 | +19,8558 |

Selektiv3 liefert auch im schlechtesten fortgeführten 2026-Störszenario +59,8287 R. Ein negatives Fenster entsteht bei dauerhaft um 0,10 R erhöhten Pfadkosten. Selektiv2 und Selektiv3 haben gleich viele positive Fälle, die schlechteren Einzelresultate und der höchste Pfad-DD unterscheiden sich. Der Vorteil von Selektiv3 gegenüber Hierarchie2 ist unter diesen Stressannahmen breiter verteilt. Die 156 Fälle sind keine unabhängigen Marktbeobachtungen und nicht als Erfolgswahrscheinlichkeit zu interpretieren. Die Ergebnisspannen dienen der Priorisierung im echten Strategietester.

### Automatisierter nativer Serientest (Windows)

Im V205 Lernlabor **Serientest 2025 + 2026** wählen. Die acht priorisierten Profile werden jeweils im Fenster 01 (Jan.–Dez. 2025) und N (Jan.–Nov. 2026) mit separatem Startkonto von 1.500 EUR und frischem Lernstand getestet. Standardmäßig sind das 16 Läufe. Der optionale Langlauf L beginnt 2025 und endet Nov. 2026 und überschneidet die beiden separaten Testzeiträume bewusst. Er dient der Prüfung eines fortgeführten Lernstandes. CLI-Alternativen bei geschlossenem Windows-MT5:

```powershell
py -3.13 -m SnowLab.V205.campaign
py -3.13 -m SnowLab.V205.campaign --continuous
```

Der Serientest beginnt pro Fenster mit Dynamik und Beobachten. Der Kontrolllauf prüft nicht nur Nettoertrag, Tradeanzahl, Profit Factor und Equity-Drawdown, sondern auch monatlich gebuchte Cashflows und einen Hash der tatsächlichen Deal-/Positionsinhalte ohne positionsspezifische IDs. Weichen die Kontrollläufe ab, wird die Serie mit einem Fehlerstatus abgebrochen, bevor weitere Kandidaten getestet werden. Bereits verifizierte Archive bleiben erhalten. Ein Neustart überprüft vorhandene Archive bei identischem Quell- und Konfigurationsfingerabdruck vollständig erneut, einschließlich MT5-HTML, echter Tickqualität, Konto- und Risikoeinstellungen, Deal-/Lernaudits sowie der aus Rohdaten neu berechneten Kennzahlen. Alte Berichtsdateien allein gelten nicht als Testerfolg. Fortschritt und Fehlerstatus werden nach jedem abgeschlossenen Lauf atomar im Serienbericht `Backtests/V205/MT5/campaign/comparison.html` und in der JSON-Datei dokumentiert. Die einzelnen Roharchive werden getrennt gespeichert. Kein Echtgeldhandel, keine automatische Live-Freigabe. Die früheren Linux-Tests prüften ausschließlich Software und Testdaten. Die native Prüfung setzt Windows, MetaEditor und das lokale MT5-Terminal voraus.

### Kosten und Modulbeiträge im MT5-Serientest

Nach erfolgreichem Abschluss öffnet **Kosten & Module** im V205-Lernlabor die Auswertung unter `Backtests/V205/MT5/campaign/review.html`. Eine Datei `review.json` enthält dieselben aggregierten Daten. Die beiden Kontrollprofile müssen im jeweiligen Zeitraum identische Buchungen und Risikokennzahlen liefern. Fehlende Archive, abweichende Lernprotokolle, unbekannte Symbole, unplausible Volumina und nicht zuordenbare Kosten verhindern die Veröffentlichung. Nach einer unterbrochenen Serie wird der letzte Kostenbericht in der Oberfläche ausgeblendet, bis alle Läufe wieder geprüft sind.

Die Spalten für Nettoergebnis, Rendite, maximalen relativen Equity-Drawdown, Profitfaktor und Trades stammen aus dem MT5-Test. Die übrigen Ergebnisse sind nachgelagerte Rechnungen auf denselben Ausführungen. Der einfache Ansatz verwendet die Gebühren je gehandeltem Lot aus der Tester-Zusammenfassung, aktuell 8 EUR für GOLD.pro und 2 EUR für US100.pro pro vollständiger Position. Für die Stressrechnung wird der jeweilige Ansatz verdoppelt. Kommission und Gebühr aller Deals derselben Position werden vor dem Abzug angerechnet. Bereits gebuchte höhere Beträge werden nicht erstattet. Die Differenz wird dem Ausstiegsmonat zugeordnet. Swaps bleiben in den Buchungen enthalten.

Beide Restbeträge zeigen, wie stark das Ergebnis vom besten Monat bzw. vom stärksten Modul abhängt. Sie sind reine Subtraktionen. Ob sich das Konto ohne diesen Monat oder mit einem deaktivierten Modul genauso verhalten hätte, lässt sich daraus nicht ableiten. Die Kostenszenarien simulieren weder geänderte Positionsgrößen noch einen neuen Equity-Verlauf. Die Gebührenannahmen sind keine Aussage über einen tatsächlichen Broker-Tarif. Der Bericht weist zusätzlich fehlende Referenzkurse und die K9-Prüfungen ohne verfügbares Modell aus. K9 hat erst ab Januar 2026 Monatsmodelle und ist vom V205-Paarlernen unabhängig.

Für die vollständigen Softwaretests in PowerShell im Projektordner:

```powershell
$tests = Get-ChildItem SnowLab/V205/test_*.py | ForEach-Object { "SnowLab.V205." + $_.BaseName }
py -3.13 -m unittest @tests
```

### TrendWick und Tradejournal

„Trend & Dochte“ öffnet die chronologische Auswertung der archivierten Dynamik-Trades. Die Datenbank `Backtests/V205/entries.sqlite` enthält jede Position einmal und speichert auch Verluste und die vor dem Einstieg bekannten Fallzahlen. Ein kompletter Durchlauf baut die Lerngeschichte neu auf. Das Archiv lernt auch aus hypothetisch verworfenen Trades.

„TrendWick testen“ oder `py -3.13 -m SnowLab.V205.trend_mt5` benötigt die geprüfte Serie. Der separate Tester-Kandidat lernt mit leerem Startzustand pro Zeitraum ausschließlich aus zuvor geschlossenen eigenen Testpositionen. Die Trendrichtung beruht auf der normierten Bewegung von fünf abgeschlossenen M15- und H1-Schlusskursen aus M5-Bars. M5-Kerzen werden nach Körper, Dochten und Rückkehr über frühere Extrempunkte eingeordnet. Ab je 30 Beobachtungen in Modul/Richtung und Trend/Kerzenform kann das Modell bei zwei nicht positiven Schätzungen pausieren. Wiedereinstiege bleiben geschützt. Nach vier Pausen je Modul und Richtung ist die nächste sonst zulässige Gelegenheit offen. Alle ursprünglichen Risikoprüfungen bleiben aktiv. Es gibt keine automatische Liveübernahme.

Die unabhängige Prüfung rekonstruiert die Entscheidungen aus historischen Kerzen und Dealjournalen. Die Berichte und das interaktive Tradejournal stehen nach erfolgreichem Abschluss unter `Backtests/V205/MT5/TrendWick`. Das Journal trennt die bis zum Einstieg bekannten Kerzen vom nachträglich einblendbaren Verlauf. Die einzelnen Testerarchive enthalten separate Lernjournale, damit überlappende Tests keine Trades mehrfach in ein gemeinsames Modell einspeisen.

### Zusatzprüfung der Einstiegspausen

„Lernfilter prüfen“ öffnet den Vergleich über zwölf überlappende historische Jahresfenster. „Neu lernen und auswerten“ oder `py -3.13 -m SnowLab.V205.confirmation` berechnet die Varianten neu. Die Prüfung der letzten 30 Trades und die Beschränkung auf uneinheitliche Trends bleiben Vergleichsvarianten im Offline-Test. Die erste erzielte nur in einem Fenster einen höheren Ertrag als der bisherige Filter, die zweite in fünf Fenstern bei einem Gleichstand. Die ursprüngliche MT5-Regel bleibt aktiv. Die Überprüfung der bereits verfügbaren Abschlüsse verwendet eine chronologisch sortierte Liste und schließt Ergebnisse derselben Sekunde aus.

### Geprüfte native Ergebnisse vom 22.12.2026

Abgeschlossene MT5-Tests auf historischen Ticks mit je 1.500 EUR, Hebel 1:20 und leerem Lernstand. Beide Beobachtungskontrollen stimmten mit Dynamik überein.

| Zeitraum | Profil | MT5 netto | Rendite | Equity-DD | Profitfaktor | Trades | Rendite mit Gebührenansatz |
|---|---|---:|---:|---:|---:|---:|---:|
| 2025 | Dynamik | 643,90 € | 42,93 % | 15,84 % | 1,28 | 732 | 40,09 % |
| 2025 | TrendWick | 644,31 € | 42,95 % | 14,55 % | 1,29 | 585 | 40,39 % |
| Jan.–Nov. 2026 | Dynamik | 6.032,40 € | 402,16 % | 8,36 % | 1,77 | 991 | 393,80 % |
| Jan.–Nov. 2026 | TrendWick | 5.682,38 € | 378,83 % | 8,10 % | 1,72 | 985 | 370,59 % |

TrendWick lernte 2026 aus allen 985 abgeschlossenen Testpositionen und pausierte bei 30 von 1.015 Entscheidungen. Der geringere Rückgang ging mit 350,02 EUR weniger Gewinn einher. Der Filter bleibt eine Forschungsvariante. Die bekannten Zeiträume liefern keinen unabhängigen Nachweis für künftige Erträge. Roharchive bleiben lokal.

### Trendfortsetzungen und Ausstiege

Im Lernlabor „Trendfortsetzung testen“ oder `py -3.13 -m SnowLab.V205.continuation` aufrufen. Die geprüfte MT5-Serie stellt die Dynamik-Kontrollen bereit. „Ausstiege vergleichen“ öffnet `Backtests/V205/MT5/Continuation/report.html`. Alle Varianten verwenden Dynamik mit unveränderten Einstiegen, Positionslimits und Sitzungsschlüssen. Bei Gold müssen M15 und H1 mit der Handelsrichtung übereinstimmen. Trend125 aktiviert die vorhandene Zielverlängerung ab 80 % des ursprünglichen Wegs mit Stop bei rund 60 %. Trend150 verlängert weiter und zieht den Stop anhand des letzten abgeschlossenen Minutenkurses nach. TrendLate wurde nach Sichtung der ersten 2025-Ergebnisse ergänzt, nimmt Sniper aus und setzt die Schwellen auf 95 % und 90 %. Alle Tests nutzen bekannte Entwicklungsdaten.

| Profil | 2025 Rendite / Equity-DD | Jan.–Nov. 2026 Rendite / Equity-DD | 2026 über ursprünglichem Ziel / verlängert |
|---|---|---|---|
| Dynamik | 42,93 % / 15,84 % | 402,16 % / 8,36 % | – |
| Trend125 | 19,79 % / 16,58 % | 211,40 % / 11,05 % | 23 / 83 |
| Trend150 | 16,51 % / 16,28 % | 254,11 % / 9,60 % | 15 / 82 |
| TrendLate | 42,62 % / 16,08 % | 350,22 % / 8,50 % | 2 / 22 |

Keine der drei Varianten verbessert Rendite oder Rückgang gegenüber Dynamik in diesen Fenstern. Sie bleiben separate Testerprofile. Jede Neuberechnung prüft die Richtung der Stopänderungen, die einmalige Zielanhebung und die Anzahl der Verlängerungen anhand der Ereignisse. Veränderte Haltedauern beeinflussen Folgegeschäfte.

### Teilgewinne, Fortsetzungslernen und Einstiegsqualität

Im V205-Lernlabor öffnen die Schaltflächen „Teilgewinne testen“ und „Einstiege lernen und testen“ getrennte Serien. Alternativ im Projektordner mit Python 3.13 ausführen.

```powershell
py -3.13 -m SnowLab.V205.scaleout
py -3.13 -m SnowLab.V205.scaleout --external
py -3.13 -m SnowLab.V205.entry_fit
```

Alle Versuche laufen als isolierte MT5-Einzeltests mit der vorhandenen Testersperre. Dynamik bleibt unverändert. Teil50 und TeilTrend schließen bei 90 % des Gold-Zielwegs mit bestätigtem M15/H1-Trend höchstens die Hälfte. Die Menge wird auf den Volumenschritt abgerundet. Beide Teile müssen die Mindestgröße erreichen. Der Rest behält das Ziel bzw. erhält 135 % der ursprünglichen Distanz. Ein vorhandener engerer Stop bleibt bestehen.

TeilLernen trennt die Situationen nach Richtung und M15-Kerzenrichtung. Eine Fortsetzung erfordert ab der nächsten Sekunde einen Tick bei 135 % vor einem Rücklauf auf 70 % innerhalb einer Stunde. Nach acht abgeschlossenen Beobachtungen je Gruppe darf bei einer geglätteten Quote (Treffer + 1) / (Beispiele + 2) von mindestens 60 % geteilt und verlängert werden. Dieses Kriterium ist eine Forschungshypothese. Unabhängig von der Freigabe bleiben die Kurse für die Auswertung beobachtbar. Die vier Zählerpaare starten bei jedem Test neu. Abrechnungen prüfen Volumina und Buchungen pro Positionskennung einschließlich Kosten, Teil- und Restabschluss.

| Profil | 2025 | Januar bis November 2026 | Gold 2024 USD |
|---|---:|---:|---:|
| Dynamik | +42,93 % | +402,16 % | −8,73 % |
| Teil50 | +35,26 % | +317,76 % | −9,03 % |
| TeilTrend | +24,53 % | +274,18 % | −8,24 % |
| TeilLernen | +42,93 % | +402,16 % | −8,73 % |

TeilLernen beobachtete 45, 58 und 16 Situationen, davon 8, 12 und 3 Fortsetzungen. Keine Freigaben. Der eingeschränkte Goldtest 2024 verwendet ein USD-Konto ohne Fremdsignale. 2024 war für andere Strategien bereits bekannt. Für den 21.12.2026 lagen bei der Zusatzprüfung nur 237 Minuten und keine Trades vor. Die gespeicherten Teststände sind keine unabhängigen Nachweise. Für einen späteren vollständigen Tageslauf einen eigenen Archivpfad verwenden.

Das Einstiegsmodell trainiert nur auf abgeschlossenen Goldpositionen der Referenz 2025. Beide Halbjahre müssen je mindestens zehn Trades derselben Trend- und Kerzenklasse enthalten. Der Test lässt nur Klassen mit zweimal negativer R-Summe aus. Positive Klassen erhalten kein zusätzliches Risiko. Die Ergebnisse von 2026 dienen dem Vergleich. Das Projekt kannte diesen Zeitraum bereits vor Entwicklung des Filters. Die Einstiegs- und Ausstiegsversuche werden nicht miteinander vermischt.

Einstieg2025 erreichte im MT5-Test von Januar bis November 2026 bei 991 Positionen +345,59 % und 8,43 % maximalen relativen Equity-Rückgang. Der Filter bewertete 104 Gold-Signale positiv, 882 neutral und pausierte 32. Die pausierte Klasse war in der Referenz 2026 wieder positiv. Geänderte Folgegeschäfte erklären, warum die Tradezahl trotz der Pausen gleich blieb. Die Referenz erzielte +402,16 % bei 8,36 % Rückgang. Keine Übernahme als Standard.

## Marktphasen und Verlustursachen

Im Lernlabor „StartSchutz testen“ und danach „Marktphasen & Verluste“ öffnen.
Alternativ startet `py -3.13 -m SnowLab.V205.regime` den Vergleich. Die Ergebnisse stehen unter
`Backtests/V205/MT5/Regime/` in report.html und results.json. Passende MT5-Archive werden erneut geprüft und wiederverwendet.

StartSchutz pausiert unter dem gebuchten Startsaldo schwache Goldsignale anhand abgeschlossener Schattenbeobachtungen.
Der Erfahrungsfilter sperrt dann zusätzlich Module mit weniger als 30 Beobachtungen. Beide bleiben Testvarianten.
Jeder Lauf startet neu mit 1.500 Kontoeinheiten und Hebel 1:20.

| Zeitraum und Profil | Dynamik | StartSchutz | Erfahrungsfilter |
|---|---:|---:|---:|
| 2023 Gold USD | −3,08 % | −1,74 % | −6,00 % |
| 2024 Gold USD | −8,73 % | −4,11 % | −5,43 % |
| 2025 Gold USD | −9,28 % | −5,58 % | −4,65 % |
| 2025 Portfolio EUR | +42,93 % | +44,57 % | +41,25 % |
| Jan–Nov 2026 Portfolio EUR | +402,16 % | +402,16 % | +254,85 % |

2024 fehlen Fremdmarktticks für das vollständige Portfolio. 2025 ergibt die eingeschränkte Modulauswahl
auch mit EUR-Abrechnung −10,24 %. Die Vergleichsprofile sind daher getrennt zu betrachten.
2024 sank der Verlust von K10 von 64,41 auf 16,60 USD mit StartSchutz. K5 verlor weiterhin 43,35 USD.
In Abwärtsphasen stieg der Verlust von 14,55 auf 21,79 USD. Im Goldtest 2025 stieg der maximale
Equity-Drawdown von 13,31 auf 13,93 %. Die Ergebnisse auf bekannten Entwicklungsdaten belegen
keine allgemeine Profitabilität. Änderungen der Handelsfolge beeinflussen auch spätere Positionsgrößen.
