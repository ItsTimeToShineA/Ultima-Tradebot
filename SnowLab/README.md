# Ultima · Backtest-Labor

Das Hauptprogramm liegt im Projektstamm. Unter Windows mit Python 3.13 und Tk über **START_ULTIMA.bat** starten. In der Bot-Auswahl bleiben auch die bisherigen Ansichten und R12 verfügbar.

## Strategiekatalog

Der **Jahrescheck** vergleicht Radar mit Dynamik in zwölf überlappenden Jahresfenstern bei 1:20. Direktstart über `& ".\START_ULTIMA.bat" Jahrescheck`. Die Katalogrendite von Radar bezieht sich wie bei den übrigen MT5-Profilen nur auf die Dezemberwoche. [Jahresergebnisse und Regeln](Marktphasen/README.md) · [Jahresläufe](Marktphasen/Jahre.csv) · [Signalprüfung](Marktphasen/Phasen.csv)

Unter **Einstiege** zeigt Ultima die Entscheidungen von Kompass und Impuls neben Dynamik. Ein Doppelklick auf ein Signal mit Dynamik-Ergebnis öffnet den Vergleichstrade. Direktstart aus dem Projektordner über `& ".\START_ULTIMA.bat" Einstiege`. [Filterregeln und Testergebnisse](Kompass/README.md)

Alle 71 Katalogeinträge starten mit **1.500 €**. Die 63 MT5-Profile zeigen den 14.–18. Dezember 2026. Die acht älteren Simulationen verwenden Dezember 2025 bis Oktober 2026 und sind getrennt zu beurteilen. Im **Sparplan** sind ab Februar 2025 monatlich 250 € voreingestellt. Der **Kostentest** zeigt die Folgen zusätzlicher Ausführungskosten. Das Risikoarchiv behält die ursprünglichen Beträge und Zeiträume.

**Strategien** zeigt 71 Einträge von alt nach neu mit Rendite, Startkapital, Zeitraum und Quelle. Die Reihenfolge folgt den Entwicklungsstufen im Git-Verlauf und innerhalb der MT5-Stufen der archivierten Testfolge. Die älteren Simulationen stehen als eigene Gruppe am Anfang. Die letzten 15 Testerprofile öffnen ihr Journal. Die 56 Profile in der Hauptauswahl zeigen ihre Archivwerte unabhängig von der aktuell gewählten Datumsansicht. Die Suche findet auch interne Namen wie Confirm9. [Wochencheck und Methodik](Robustheit/README.md)

## Zeitraum automatisch laden

Neben **Von** und **Bis inkl.** öffnet der Pfeil einen Kalender. Die Pfeiltaste nach unten im Datumsfeld öffnet ihn ebenfalls. Ein Datum lässt sich als TT.MM.JJJJ oder JJJJ-MM-TT eingeben. **Ganzer Monat** wählt einen Kalendermonat, **Gesamt** stellt den V203-Referenzzeitraum wieder her.

Ultima lädt einen passenden gespeicherten Test automatisch. Liegt der Zeitraum innerhalb eines vorhandenen Laufs mit gleichem Profil und Startkapital, zeigt Ultima die im Zeitraum abgeschlossenen Trades mit fortgeschriebenem Anfangssaldo. Beide Grenztage zählen mit. Ein vor dem Start eröffneter Trade zählt, wenn er im Zeitraum geschlossen wird. Für Ausschnitte zeigt die App den Saldo-Drawdown nach Abschlüssen. Equity-Drawdown, vollständige Diagnose und MT5-Bericht gehören zum kompletten Lauf.

Für einen eigenständigen Test mit neuem Startsaldo **Neu testen** wählen. Wenn kein Archiv den Zeitraum abdeckt, kann **Laden / testen** einen neuen Lauf mit den lokal verfügbaren Daten starten. Die Datumsauswahl allein startet kein Terminal. Die sechs BotLab-Ansichten behalten ihre festen Zeitfenster.

## Arbeiten mit dem Archiv

- **Laden / testen** öffnet den passenden Lauf oder einen abgedeckten Ausschnitt. Fehlt beides, startet ein Test. **Neu testen** erstellt immer einen eigenen Lauf. Nach Änderungen an den Eingaben den Anzeigenamen, das Kapital und den Zeitraum im Diagramm prüfen.
- **Läufe vergleichen** zeigt gespeicherte MT5- und C++-Tests für den gewählten Zeitraum mit Kapital, Profil, Rendite, Equity-Drawdown und Profitfaktor. Doppelklick öffnet den gewählten Lauf.
- **Diagnose** öffnet durchsuchbare Tabellen zu Modulen, K9, Ablehnungen, Einstiegen und Handelspaaren. Beim archivierten K7-Test liegt auch die isolierte Gegenüberstellung vor. **MT5-Bericht** zeigt die zum Lauf gehörende HTML-Datei. **V203-Bericht** ist die feste Studie der vier Referenzläufe. Bei C++ öffnet **V203-Gegenproben** die zwölf historischen Szenarien.
- Monats-, Wochen- und Tageswerte beruhen auf abgeschlossenen Trades in Brokerzeit. Monats-DD bezieht sich auf den Saldo. Der gesamte Equity-Drawdown stammt aus dem Tester. Rohdaten liegen unter **Dateien**.
- Neue Tests werden unter Backtests/run-* gespeichert und bleiben lokal. Nur vollständig abgerechnete Tests mit Metadaten werden in den Verlauf aufgenommen. Ältere Programmstände können über die Liste geöffnet werden.

## V203-Forschung

**V203-Forschung** vergleicht 47 archivierte MT5-Läufe mit dem C++-Ergebnis. Doppelklick öffnet das jeweilige Profil. **Versuchsbericht** öffnet den [lokalen HTML-Vergleich](Forschung.html). In der **Diagnose** zeigt Wachstum die Beiträge der Module zum logarithmischen Kontowachstum. Der Bericht lässt sich mit `python -m SnowLab.research` aus den Archiven erzeugen.

Startkapital und Zeitraum sind für alle Varianten gleich. Die C++-Referenz auf Minutenbasis erreicht 517.949,70 EUR (+10.258,99 %). Die MT5-Berichte weisen 100 % echte Ticks aus. Modell 4 mit ExecutionMode 0 simuliert keine zusätzliche Netzwerklatenz. Die Varianten wurden auf denselben historischen Daten entwickelt und verglichen. Ein unabhängiger Test auf neuen Daten steht noch aus.

| Profil | Hebel | Endkapital EUR | Rendite | Max. Equity-DD | Trades | Goldpaare |
|---|---:|---:|---:|---:|---:|---:|
| F100 | 1:20 | 21.166,56 | +323,33 % | 14,48 % | 1.080 | 729 |
| Priority | 1:20 | 17.996,16 | +259,92 % | 16,06 % | 1.063 | 767 |
| Aligned | 1:20 | 24.501,04 | +390,02 % | 13,56 % | 1.191 | 904 |
| Broker | 1:100 | 84.157,16 | +1.583,14 % | 16,58 % | 1.240 | 928 |
| Wick | 1:100 | 83.405,28 | +1.568,11 % | 16,89 % | 1.320 | 1.025 |
| Pattern | 1:100 | 90.710,35 | +1.714,21 % | 16,76 % | 1.273 | 947 |
| Both | 1:100 | 90.914,01 | +1.718,28 % | 16,92 % | 1.350 | 1.044 |
| Session | 1:100 | 124.050,02 | +2.381,00 % | 14,61 % | 1.371 | 1.064 |

### K9 mit der K11-Trendprüfung aus Fade

Die vorhandenen K9-Entscheidungsbäume und Merkmale bleiben unverändert. Jeder Test verwendet dieselben Brokerkurse, ein separates Konto mit 5.000 EUR, den simulierten Kontohebel 1:100 und Risikofaktor 1,00. Der Score ist keine kalibrierte Gewinnwahrscheinlichkeit.

| Profil | K9-Freigaben | K9-Trades | K9-Gewinner | Gewinner gesamt | Rendite | Equity-DD |
|---|---:|---:|---:|---:|---:|---:|
| Fade | 135 | 44 | 29 | 716 | +6.515,48 % | 13,45 % |
| Wide9 | 182 | 64 | 34 | 720 | +5.788,47 % | 13,45 % |
| Blend9 | 129 | 44 | 29 | 716 | +6.543,71 % | 13,45 % |
| Confirm9 | 143 | 46 | 30 | 717 | +6.578,76 % | 13,45 % |
| Long9 | 161 | 55 | 33 | 719 | +6.521,30 % | 13,45 % |

- **Wide9** senkt die monatliche Schwelle um 0,05 Scorepunkte. **Long9** tut das nur bei Käufen. Die Auswahl von Long9 erfolgte nach Sichtung der Ergebnisse von Wide9.
- **Blend9** gewichtet Score und Schwelle zu 75 % aus dem aktuellen Modell und 25 % aus dem vorherigen Monatsmodell. **Confirm9** senkt die Schwelle um 0,05 nur bei Zustimmung des vorherigen Modells. Beide verwenden für die zwei Bewertungen dieselben zum Signalzeitpunkt vorliegenden Merkmale. Fehlt das frühere Modell, gilt die normale Schwelle.
- **Diagnose → KI-Signale** zeigt bewertete Kandidaten vor den Portfolio- und Risikoregeln und die tatsächlichen Ausführungen. Der Monatsvergleich und der Gewinnvergleich der vier neuen Profile beziehen sich auf Fade.

Ohne März 2026 liegt der rechnerische Endsaldo von Confirm9 um 0,46 % unter Fade. Die anderen Module reagieren auf veränderte K9-Positionen. Der Nettoertrag von K9 allein ist bei Confirm9 niedriger als bei Fade. Die neue Regel ist nicht unabhängig validiert. Der separate Chart-Kandidat bleibt bei Close10.

### Zeitprüfung

Unter **V203-Forschung → Zeiträume** stehen die Läufe mit neuem Konto und dem unveränderten Regelwerk. Die Zeitfenster sind in `periods.py` hinterlegt. `python -m SnowLab.periods Verschoben --model Confirm9` startet einen neuen lokalen Test, wenn MT5 geschlossen ist.

| Profil | Fenster | Beobachtet | Saldo € | Rendite | Max. Equity-DD | Trades | Gewinner | K9 | Sperren |
|---|---|---|---:|---:|---:|---:|---:|---:|---:|
| Fade | Referenz | 2025-09-01 – 2026-12-11 | 330.773,98 | 6.515,48 % | 13,45 % | 1334 | 716 | 44 | 0 |
| Fade | Vorperiode | 2025-01-02 – 2025-08-29 | 4.833,84 | -3,32 % | 20,06 % | 288 | 115 | 0 | 1 |
| Fade | Sommer2025 | 2025-06-02 – 2025-08-29 | 4.057,09 | -18,86 % | 20,08 % | 83 | 26 | 0 | 1 |
| Fade | Verschoben | 2025-01-02 – 2026-04-13 | 4.833,84 | -3,32 % | 20,06 % | 288 | 115 | 0 | 1 |
| Fade | Halbjahr1 | 2026-01-02 – 2026-06-30 | 14.821,44 | 196,43 % | 12,39 % | 555 | 291 | 21 | 0 |
| Fade | Halbjahr2 | 2026-07-01 – 2026-12-11 | 39.960,86 | 699,22 % | 10,80 % | 501 | 286 | 23 | 0 |
| Fade | Nachperiode | 2026-12-14 – 2026-12-15 | 5.062,81 | 1,26 % | 3,71 % | 9 | 4 | 0 | 0 |
| Confirm9 | Referenz | 2025-09-01 – 2026-12-11 | 333.938,04 | 6.578,76 % | 13,45 % | 1336 | 717 | 46 | 0 |
| Confirm9 | Verschoben | 2025-01-02 – 2026-04-13 | 4.833,84 | -3,32 % | 20,06 % | 288 | 115 | 0 | 1 |
| Confirm9 | Halbjahr1 | 2026-01-02 – 2026-06-30 | 15.136,64 | 202,73 % | 12,39 % | 555 | 292 | 22 | 0 |
| Confirm9 | Halbjahr2 | 2026-07-01 – 2026-12-11 | 39.490,54 | 689,81 % | 10,80 % | 502 | 286 | 24 | 0 |
| Confirm9 | Nachperiode | 2026-12-14 – 2026-12-15 | 5.062,81 | 1,26 % | 3,71 % | 9 | 4 | 0 | 0 |

Die 6.500 % haben sich bei einem gleich langen Test mit früherem Start nicht wiederholt. Jeder Lauf startet bei 5.000 € mit Hebel 1:100 ohne Einzahlungen. Die Rendite gilt jeweils für den gesamten Zeitraum. MT5 meldet für alle Läufe 100 % echte Ticks.

- Am 22.05.2025 verhinderte die 20-%-Sperre weitere Einstiege. Die Vorperiode und beide verschobenen Tests enthalten dieselben 288 Trades. Der nachträglich gewählte Sommerstart liegt in der Vorperiode und löste erneut die Sperre aus.
- K9 hat erst ab Januar 2026 Modelle. Vorperiode und Sommer wurden daher nur für Fade gerechnet. Beide Abschnitte aus 2026 bis zum 11.12. liegen innerhalb des Entwicklungszeitraums. Confirm9 lag im ersten Abschnitt vor Fade und im zweiten dahinter.
- In den zwei späteren Handelstagen gab es keinen K9-Trade. Ein unabhängiger Nachweis für die KI-Änderung fehlt.

### Varianten von K10 Minutenschluss (Close10)

Bei identischem Startkapital von 5.000 EUR, Risikofaktor 1,00 und simuliertem Hebel 1:100 zählt jeder Abschluss mit positivem Nettoergebnis als Gewinntrade. Der Vergleich umfasst den 01.09.2025 bis einschließlich 11.12.2026.

| Profil | Endsaldo EUR | Rendite | Max. Equity-DD | Trades | Gewinner | Quote |
|---|---:|---:|---:|---:|---:|---:|
| Close10 | 328.742,34 | +6.474,85 % | 13,45 % | 1336 | 712 | 53,29 % |
| Swing | 285.735,43 | +5.614,71 % | 12,54 % | 1347 | 724 | 53,75 % |
| Mirror | 297.296,76 | +5.845,94 % | 13,38 % | 1335 | 712 | 53,33 % |
| Half | 306.435,11 | +6.028,70 % | 13,76 % | 1338 | 725 | 54,19 % |
| Turn | 328.742,34 | +6.474,85 % | 13,45 % | 1336 | 712 | 53,29 % |
| Stretch | 123.242,31 | +2.364,85 % | 15,26 % | 1387 | 722 | 52,05 % |
| Step | 301.236,66 | +5.924,73 % | 13,46 % | 1344 | 714 | 53,12 % |
| Fade | 330.773,98 | +6.515,48 % | 13,45 % | 1334 | 716 | 53,67 % |

R ist der anfängliche Stoppabstand. Änderungen gelten nur bei ausführbaren Kursen. Die ursprünglichen Risikogrenzen bleiben bestehen.

- **Swing** setzt den Stopp bei K4 und K5 nach einem Minutenschluss ab 1,5 R auf 0,25 R Gewinn.
- **Mirror** überträgt die bisherige K10-Sicherung ab 1 R von Verkäufen auf Käufe.
- **Half** zieht bei K7, K10 und K11 ab der halben regulären Haltedauer und 0,5 R am Minutenschluss auf 0,1 R Gewinn plus Kostenpuffer nach.
- **Turn** sichert bei K4 und K5 nach einer Bewegung von 1,5 R bei negativer Trendbewertung und mindestens 0,5 R Restgewinn am Minutenschluss 0,25 R ab.
- **Stretch** verlängert das Gold-Kursziel einmalig auf 125 % des ursprünglichen Wegs bei starker Trendbestätigung und mindestens 80 % des Zielwegs am Minutenschluss. Gleichzeitig rückt der Stopp auf 60 % des ursprünglichen Zielwegs vor.
- **Step** ergänzt K7 um eine zweite Stufe ab 1,5 R am Minutenschluss mit Stopp auf 0,75 R Gewinn.
- **Fade** verwendet die zusätzliche Sicherung von Half nur bei K11 und neutraler oder negativer Trendbewertung. Diese Variante entstand nach Sichtung der Ergebnisse von Half.

Unter **V203-Forschung** stehen Gewinner und Gewinnquote neben der Rendite. **Diagnose → Gewinnvergleich** zeigt, welche Gewinne gegenüber Close10 hinzukamen oder wegfielen. Gleiche Einstiege stimmen in Minute, Modul, Handelsrichtung und Symbol überein. Leere Euro-Felder kennzeichnen fehlende Einstiege. **Monatsvergleich** zeigt die relative Entwicklung gegenüber Close10. Die letzte Spalte rechnet jeweils einen Monat heraus, ohne die Positionsgrößen neu zu simulieren. Die Varianten wurden auf denselben Daten entwickelt und verglichen.

Fade bringt drei zuvor negative K11-Abschlüsse ins Plus. Hinzu kommt ein zusätzlicher K9-Gewinn. Ohne Juni 2026 liegt der rechnerische Endsaldo 2,85 % unter Close10. Die Verbesserung ist empfindlich gegenüber der Monatsauswahl.

Die [100-EUR-Szenarien](START_100_EUR.md) laufen getrennt vom 5.000-EUR-Vergleich. Der Chart-Kandidat verwendet Close10.

### Varianten von Minutenwechsel (Clock)

Die Versuche übernehmen die Risikogrenzen, den simulierten Hebel 1:100 und das Startkapital von 5.000 EUR aus Clock. Alle Profile decken den Zeitraum vom 01.09.2025 bis einschließlich 11.12.2026 ab.

| Profil | Endsaldo EUR | Rendite | Max. Equity-DD | Trades |
|---|---:|---:|---:|---:|
| Clock | 322.934,85 | +6.358,70 % | 13,40 % | 1335 |
| Guard | 173.280,99 | +3.365,62 % | 14,27 % | 1226 |
| Close10 | 328.742,34 | +6.474,85 % | 13,45 % | 1336 |
| Close7 | 249.537,47 | +4.890,75 % | 13,41 % | 1321 |
| Reversal | 294.969,60 | +5.799,39 % | 14,73 % | 1274 |
| Dawn | 297.237,57 | +5.844,75 % | 15,62 % | 1187 |
| Swift | 212.637,41 | +4.152,75 % | 15,60 % | 1416 |

- **Close10** wartet bei K10 Short mit dem Nachziehen des Stopps auf 0,25 R Gewinn, bis der letzte gültige Briefkurs einer abgeschlossenen Minute mindestens 1 R Gewinn bestätigt. R ist der Abstand zwischen Einstieg und anfänglichem Stopp.
- **Close7** verlangt die Bestätigung bei K7 Long und Short ab der bisherigen Schwelle von 0,75 oder 1 R.
- **Guard** lässt K7-Käufe bei negativer Trendbewertung aus M15 und H1 aus. **Reversal** überspringt Käufe bei positiver Bewertung. Die Filter betreffen auch Wiedereinstiege.
- **Dawn** lässt K7-Käufe einschließlich Wiedereinstiegen nur vor 08 Uhr Brokerzeit zu. Die Grenze entspricht dem Beginn der bisherigen Risikoreduktion. Die Auswahl erfolgte nach Sichtung der Daten.
- **Swift** zieht bei K7 mit einer Kostenquote bis 5,5 % den Stopp nach einer günstigen Bewegung von 0,5 R auf 0,25 R Gewinn nach, sofern der Kurs es erlaubt.

Close10 liegt in 8 von 16 Monaten vor Clock. Ohne Juni 2026 liegt der rechnerische Endsaldo 0,90 % unter Clock. Bei 1.334 gemeinsamen Einstiegen hat Close10 neun andere Ausstiegsminuten, alle bei K10.
Unter **Diagnose → Handelszeiten** sind die Beiträge von K7 und K10 zum logarithmischen Kontowachstum nach Richtung und Einstiegszeit aufgeteilt. **Monatsvergleich** vergleicht die Varianten mit Clock. Die letzte Spalte lässt jeweils einen Monat rechnerisch weg. Der Verlauf und die Positionsgrößen werden dabei nicht neu simuliert. Diese Auswertung ersetzt keinen Test auf unabhängigen Daten.

### Varianten von Pro

Alle sechs Versuche verwenden 5.000 EUR Startkapital, simulierten Hebel 1:100 und Risikofaktor 1,00. Der Test läuft vom 01.09.2025 bis einschließlich 11.12.2026. **Diagnose → Monatsvergleich** zeigt für diese sechs Profile die Differenzen zu Pro.

| Profil | Endsaldo EUR | Rendite | Max. Equity-DD | Trades |
|---|---:|---:|---:|---:|
| Pro | 314.531,75 | +6.190,64 % | 13,41 % | 1335 |
| Anchor | 312.832,21 | +6.156,64 % | 13,75 % | 1336 |
| Clock | 322.934,85 | +6.358,70 % | 13,40 % | 1335 |
| Cycle | 320.961,44 | +6.319,23 % | 13,42 % | 1335 |
| Window | 238.710,94 | +4.674,22 % | 14,14 % | 1361 |
| OpenRisk | 313.682,84 | +6.173,66 % | 13,41 % | 1336 |
| Early | 290.181,51 | +5.703,63 % | 14,45 % | 1343 |

- **Anchor** verwendet bei Gold für Ausstiegsschwellen den Signalkurs und den geplanten Stoppabstand. Die Risikoprüfung berücksichtigt den Ausführungskurs.
- **Clock** zählt bei Gold ab der Einstiegsminute. Die Gewinnsicherung ab 1,25 R verwendet bei K7, K10 und K11 den letzten ausführbaren Kurs der abgeschlossenen Minute.
- **Cycle** kombiniert Anchor und Clock.
- **Window** wartet an Fünfminutengrenzen auf einen Goldspread wie das Minimum der Vorminute. Ab Sekunde fünf gilt der nächste verfügbare Kurs bis einschließlich Sekunde 15.
- **OpenRisk** kalkuliert beim Risiko vom aktuellen Kurs zum Stopp einer offenen Position nur noch einen Slippage-Puffer für die Schließung. Gebührenreserve und 10 % Zuschlag bleiben bestehen.
- **Early** ergänzt Clock nach Handelspausen um K6, K8, K9 und K11, sobald die benötigten kürzeren Zeitreihen aktuell sind, auch wenn M30 oder H4 fehlen.

Der Versuchsbericht vergleicht auch die Ausstiegsminuten bei gleichen Einstiegen. Clock weicht bei 27 von 1.334 gemeinsamen Einstiegen von Pro ab, davon 14 bei K7 und drei bei K10.

### Varianten von Wiedereinstieg

Die sieben Vergleiche verwenden wie Second 5.000 EUR und einen simulierten Kontohebel von 1:100. Der reale Handel bleibt im Expert gesperrt. Die C++-Handelslisten werden erst zur Auswertung geladen.

| Profil bei 1:100 | Endsaldo EUR | Rendite | Max. Equity-DD | Trades |
|---|---:|---:|---:|---:|
| Second | 229.564,53 | +4.491,29 % | 14,95 % | 1360 |
| Levels | 249.426,48 | +4.888,53 % | 15,57 % | 1360 |
| Trend | 242.895,51 | +4.757,91 % | 13,70 % | 1346 |
| Quotes | 251.007,78 | +4.920,16 % | 13,70 % | 1343 |
| Fusion | 288.237,07 | +5.664,74 % | 13,77 % | 1341 |
| Precision | 294.414,29 | +5.788,29 % | 13,41 % | 1337 |
| Combined | 308.177,97 | +6.063,56 % | 13,77 % | 1338 |
| Pro | 314.531,75 | +6.190,64 % | 13,41 % | 1335 |

- **Levels** berechnet Stopps, Ziele und die Kostenquote zur Risikoeinstufung für Gold mit dem Spread der Vorminute und dem Slippage-Puffer. Die Risikoprüfung erfolgt weiterhin zum ausführbaren Brokerkurs.
- **Trend** ergänzt bei K7 Long einschließlich Wiedereinstiegen einen Filter für überdehnte Kursbewegungen. Liegt der M5-Schlusskurs mehr als 1,5 ATR über dem M15-EMA20, fällt das Signal weg. Die Berechnung verwendet die letzte abgeschlossene M15-Kerze und die ATR der Kerze davor. Sie nähert die historische Merkmalsberechnung der C++-Konfiguration 14 an.
- **Quotes** verwendet die Trend-Regeln und ermittelt für offene Goldpositionen die günstigste bisherige Preisbewegung aus den Ticks seit dem Einstieg. Bei Long zählt der Geldkurs, bei Short der Briefkurs. Die Auswertung erfolgt minutenweise.
- **Fusion** verbindet Levels und Trend.
- **Precision** ergänzt Fusion um die Rangfolge gleichzeitiger Signale K0 bis K7 nach dem Verhältnis von Kosten zu Stoppabstand. Bei K9 wird ab einer günstigen Bewegung von 1,5 R ein Stopp auf 0,25 R Gewinn angestrebt. Beide Änderungen wurden gemeinsam getestet.
- **Combined** ergänzt Fusion um den Tickverlauf aus Quotes.
- **Pro** verwendet die Regeln aus Precision und wertet zusätzlich den Tickverlauf wie Quotes aus.

Unter **Diagnose → Monatsvergleich** zeigt jede Variante ihren Abstand zu Second. Die letzte Spalte vergleicht die Endsalden anhand der übrigen 15 Monatsfaktoren. Die Positionsgrößen und der Kontoverlauf wurden dafür nicht neu berechnet. Die Ergebnisse sind nachträgliche Vergleiche auf denselben historischen Daten.

### Abweichende Einstiege

Zum direkten Öffnen im Projektordner `.\START_ULTIMA.bat Second` verwenden. Der Lauf **V203 MT5 · Wiedereinstieg** ist unter V203-Forschung zu finden. Diagnose → Abweichungen zeigt Einstiege ohne Gegenstück. Die Gesamtzahlen berücksichtigen die unterschiedlichen Modulnummern für US100 (0 in C++, 12 in MT5). Die bisherigen Goldpaare und die ursprünglichen Detailtabellen mit unveränderten Modulnummern bleiben zum Vergleich erhalten.

| Profil bei 1:100 | Endsaldo EUR | Rendite | Max. Equity-DD | Paare inkl. US100 | Nur C++ | Nur MT5 |
|---|---:|---:|---:|---:|---:|---:|
| Session | 124.050,02 | +2.381,00 % | 14,61 % | 1.075 | 252 | 296 |
| Slot | 148.064,10 | +2.861,28 % | 15,06 % | 1.070 | 257 | 228 |
| Spread | 160.458,76 | +3.109,18 % | 15,08 % | 1.100 | 227 | 299 |
| Entry | 202.230,78 | +3.944,62 % | 15,08 % | 1.095 | 232 | 221 |
| Second | 229.564,53 | +4.491,29 % | 14,95 % | 1.128 | 199 | 232 |
| Fresh | 206.939,55 | +4.038,79 % | 16,67 % | 1.131 | 196 | 225 |

Slot begrenzt zusätzliche Positionen außerhalb von K0 nach dem Vorbild von C++-Szenario 21. Bei belegtem Platz dürfen nur K10 oder K7 mit höchstens 5 % Kostenquote und höchstens 1 % offenem Risiko hinzukommen. Spread verwendet bei K8, K9 und K11 den Spread der Vorminute auch für den Kostenfilter und bei K9 für die Signalbewertung. Entry kombiniert beide Änderungen.

Second ergänzt einen zweiten Einstieg bei K0 bis K7 nach Verlust am Stop. Er benötigt eine Bestätigung in gleicher Richtung auf M5 und M15, je nach Modul mindestens 10, 15 oder 25 Minuten Abstand und verfällt nach 180 Minuten oder bei Tageswechsel. Maximal die Hälfte des ursprünglichen Budgets und nur das nach realisiertem Nettoverlust verbliebene Risiko dürfen neu verplant werden. Das ist eine Obergrenze für das geplante Risiko. Tatsächliche Verluste können darüber liegen. Diagnose → Wiedereinstiege zeigt die einzelnen Budgets und Treffer. 34 der 50 Wiedereinstiege stimmen mit zweiten Einstiegen der Referenz überein. Second lag in 13 von 16 Monaten vor Session. Fresh prüft zusätzlich bei K10 das Alter der für das Signal verwendeten H1-Kerzen. Die höhere Zahl an Paaren ging hier mit geringerem Ertrag einher.

### K7 und K10

Der Expert unter V203/WickPattern rekonstruiert den kleinsten positiven Spread der vorherigen abgeschlossenen Minute aus Ticks. Wick verwendet ihn für K7, Pattern für K10 und Both für beide. Die geschätzte Kostenquote orientiert sich am C++-Modell und beeinflusst den Filter, die K10-Risikostufe und die Gewinnsicherung bei K7. Die zusätzliche Obergrenze von 15 % für die geschätzte aktuelle Kostenquote ist eine Testannahme. Die Orderausführung und die Prüfung der Positionsgröße verwenden aktuelle Kurse.

Session kombiniert beide Änderungen mit zwei Sitzungsregeln. Sind M1, M5, M15 und H1 aktuell, dürfen K7 und K10 auch ohne aktuelle M30- oder H4-Kerze nach fünf Sekunden Signale prüfen. Außerdem halbiert Session das K7-Long-Budget zusätzlich zwischen 8 und vor 19 Uhr Brokerzeit gemäß C++-Konfiguration 14 anstelle des bisherigen Abschlags bei schwachem Trend. Die Einzelwirkungen dieser zwei Änderungen wurden nicht getrennt gemessen.

Session lag in 12 von 16 Monaten vor Broker. Bei K7 stieg die Zahl gleicher Einstiege von 407 auf 519 und bei K10 von 196 auf 218. Rund 78 % des verbleibenden Abstands im logarithmischen Wachstum entfallen auf Trades ohne Gegenstück. Die Auswertung nutzt die Referenz erst nach dem Test.

Bei Aligned betrug die Goldmargin im Mittel 24,78 %. In 957 von 1.454 Messungen begrenzte das Marginbudget die rechnerische Positionsgröße. Bei Broker waren es 4,96 % und 0 von 1.449 Messungen. Der für C++ hinterlegte Satz liegt bei rund 5,06 %. Das reale Konto wurde nicht geändert.

Bei Broker stimmen 928 Einstiege und davon 775 Ausstiegsminuten mit der Referenz überein. 399 C++-Trades und 312 MT5-Trades haben kein Gegenstück. Diese Gruppe erklärt rechnerisch rund 70 % der Differenz beim logarithmischen Wachstum. Besonders groß ist die Differenz über alle Einstiege bei K7 (−42,75 Log-Prozentpunkten) und K10 (−29,09).

F100 erhöht den Risikofaktor der K9-Version von 0,25 auf 1,00. Priority priorisiert Goldsignale und kann untergeordnete Positionen schließen. Aligned ergänzt unter anderem zeitbasierte Ausstiege, die K7-Gewinnsicherung, angepasste Kostenfilter und eine Risikoberechnung vom aktuellen Kurs bis zum Stop. Broker nutzt denselben Expert Advisor wie Aligned mit einem simulierten Kontohebel von 1:100. Beide verwenden die gemeinsamen Header und die Basisparameter aus V203/R1. K9 bleibt das Startprofil.

Die Goldmargin wird vor der Volumenrundung als Verhältnis der berechneten Margin zum Nominalwert gemessen. Die Messungen umfassen auch Signale, die später verworfen wurden. Gleiche Einstiege erfordern dieselbe Minute, dasselbe Symbol, Modul und dieselbe Richtung. Sie bedeuten keine identische Ausführung.

## Frühere Referenzen

01.09.2025 bis einschließlich 11.12.2026, 5.000 EUR, MT5 Modell 4, Hebel 1:20 und Risikofaktor 0,25. Standard ist die korrigierte K9-Version mit K7-Grenze 5 %. Die 7-%-Variante veränderte nur K7 Short. Mit der erweiterten Grenze stimmten 827 statt 783 Einstiege mit der C++-Referenz überein. Das Endkapital lag um 9,87 EUR niedriger.

| Profil | Endkapital EUR | Max. Equity-DD | Trades |
|---|---:|---:|---:|
| R1 Diagnose | 5.517,76 | 3,80 % | 139 |
| Schließung korrigiert | 9.155,79 | 9,78 % | 1.246 |
| K9 korrigiert | 9.985,79 | 6,27 % | 1.320 |
| K9 und K7 Short 7 % | 9.975,92 | 6,35 % | 1.351 |

R1 sperrt nach einem fehlgeschlagenen Schließversuch bei geschlossenem Markt weitere Einstiege. Retry merkt sich betroffene Positionen und versucht den Ausstieg erneut. K9 ergänzt bei fehlendem Balkenspread den aktuellen Tick-Spread. K7 verwendet denselben Quellstand mit ResearchCostGate=true. Die EA-Quellen liegen unter V203/Basis, V203/Retry und V203/R1. Die Vergleichsdateien werden erst nach dem Test ausgewertet. Für individuelle Zeiträume wird der entsprechende Ausschnitt der festen C++-Referenz verwendet. Außerhalb ihres Zeitraums ist kein Abgleich möglich.

## Neue Tests

- MT5 benötigt einen lokalen OANDA-TMS-Terminal mit EUR-Hedging und Historie für GOLD.pro, US100.pro und EURUSD. Vor dem Test die laufende Instanz schließen. Optional ULTIMA_MT5 auf den Installationsordner setzen. Eigene Kennung, separater Expert-Ordner und lokale Agents je Lauf. V203 akzeptiert nur den Einzel-Strategietest. Die Prüfung erwartet 100 % echte Ticks im deutschen oder englischen Bericht.
- C++ bietet V202 und V203 für 01.09.2025 bis 11.12.2026, vier Kostenprofile und sieben Regeln. Die 176 vorab gespeicherten Läufe sind ohne Compiler abrufbar. Für neue Berechnungen g++ mit C++17 oder Zig verwenden. Getestet mit Zig 0.13.0. Alternativ unter Windows mit „py -3.13 -m pip install ziglang==0.13.0“ bereitstellen. Beim ersten Lauf dauert die Kompilierung länger. 26 Eingaben werden anhand von SnowData/manifest.txt geprüft. Das Programm speichert die kompilierte Datei im lokalen Backtests-Ordner.
- Für die zwölf zusätzlichen C++-Gegenproben im Ordner SnowData mit „zig c++ -std=c++17 -O2 varianten.cpp -o varianten.exe“ kompilieren und in einer Arbeitskopie szenarien.py sowie pruefe_szenarien.py ausführen. Die Skripte aktualisieren Sensitivitaet. „Nur Vorrang“ sperrt K9-Trades und erhält die Signalpriorität, „aus“ entfernt beides.
- Tests aus dem Stammordner mit „py -3.13 -m unittest SnowLab.test_lab SnowLab.test_integration“ ausführen. Sie lösen keine Terminalaufträge aus.

Alle Ergebnisse sind historische Simulationen. C++ verwendet eigene Positionsgrößen und vorberechnete Signale. Der MT5-Referenzlauf enthält Swap und keine gebuchte Kommission. Die im EA hinterlegten Gebühren beeinflussen die Filter und Risikorechnung. Die Ergebnisse sind keine Prognose.
