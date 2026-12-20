# Ultima · Dynamik, Selektiv und Adaptiv

## Bedienung

`& ".\START_ULTIMA.bat" Dynamik` öffnet die Risikoanalyse über dem Confirm9-Dashboard. Die Vergleichstabelle zeigt das Profil jeder Zeile. Der Doppelklick öffnet das Journal. Dort steht für jeden Trade, ob das Risikobudget beim Einstieg reduziert war. Die Farben der Linien entsprechen den jeweiligen Zeilen. Bei identischen Ergebnissen liegen sie übereinander.

- **Durchlauf** zeigt einen Start am 02.01.2025 mit durchgehender Kontohistorie bis 11.12.2026.
- **Fenster** schneidet aus diesem Durchlauf neun Abschnitte mit gleicher Kalenderdauer wie beim Referenztest aus. Dabei zählen gebuchte Abschlüsse. Die Abschnitte überlappen sich und übernehmen laufende Risikophasen. Die Werte sind keine neuen Tests mit frischem Konto.
- **Quartale** startet pro Quartal mit eigenem Konto bei 5.000 € und ohne offene Positionen. Mit dem Profilknopf wechselt man zwischen Dynamik und Selektiv.
- **Kapital** zeigt den Vergleich von drei Startbeträgen ohne weitere Zahlungen. Doppelklick auf eine Quartalszahl öffnet die zugehörigen Trades. Die sieben Quartale haben bei der Berechnung des Durchschnitts das gleiche Gewicht.
- **Sparplan** rechnet im MT5-Tester mit monatlichen Einzahlungen und führt die Beträge separat vom Handelsgewinn. Für neue Simulationen MT5 vor dem Start des Tests schließen. Das Lesen der Archive funktioniert offline.

## Was die Regeln messen

Alle drei Varianten verwenden die K9-Entscheidungen von Confirm9. Vor 2026 fehlen K9-Modelle. Die Regeln verwenden nur bereits beobachtete Kontowerte, keine zukünftigen Kurse. Die Schwellen wurden anhand der bekannten Verläufe gewählt. Es gab kein neues Modelltraining.

Die Bremse reagiert auf einen Rückgang der Equity um mindestens 14 % vom Höchststand. Weitere Auslöser stehen in der Tabelle. Jeder einzelne Auslöser genügt.

| Profil | Saldo unter eingezahltem Kapital | Weitere Auslöser seit letztem Saldohoch | Module in Bremsphase |
|---|---:|---|---|
| Adaptiv | ab 3 % Verlust | ab 28 Tagen und mindestens 6 % unter dem Saldohoch | alle |
| Selektiv | ab 6 % Verlust | ab 21 Tagen und mindestens 10 % unter dem Saldohoch | ohne K4 und K5 |
| Dynamik | ab 6 % Verlust | keine Zeitschwelle | ohne K4 und K5 |

In der Bremsphase sinkt das normale Risikobudget für neue Positionen auf ein Fünftel. Die tatsächliche Lotgröße hängt auch von Margin, Mindestlot, Portfolio und Kosten ab. Bestehende Positionen behalten ihr bisheriges Management. Die Bremse löst sich, wenn der Saldo wieder das eingezahlte Kapital und mindestens 96 % seines Hochs erreicht und die Equity mindestens 90 % ihres Hochs beträgt. Einzahlungen erhöhen Kapitalbasis und beide Höchststände um denselben Betrag. Die Sperre bei 20 % Equity-Rückgang bleibt bestehen. Sie verhindert neue Einstiege, garantiert aber keine Verlustobergrenze.

## Ergebnisse auf OANDA-TMS-Brokerticks

Alle archivierten Einzeltests verwenden MT5-Modell 4 mit gemeldeten 100 % echten Ticks. Testhebel 1:100. Die ersten vier EUR-Vergleiche beginnen jeweils mit 5.000 €. Die letzte Zeile ist ein gesonderter USD-Test auf Gold. K0, K1, K2 und K12 sind dort wegen fehlender Vergleichsmärkte deaktiviert.

| Zeitraum | Adaptiv | Selektiv | Dynamik | Max. Equity-DD Dynamik |
|---|---:|---:|---:|---:|
| 02.01.–29.08.2025 | −5,25 % | +4,60 % | +4,60 % | 15,16 % |
| 02.06.–29.08.2025 | −5,87 % | −5,23 % | −5,23 % | 9,66 % |
| 01.09.2025–11.12.2026 | +6.056,07 % | +4.762,56 % | +6.578,76 % | 13,45 % |
| 02.01.2025–11.12.2026 | nicht getestet | +3.295,94 % | +4.579,01 % | 15,16 % |
| Gold 01.10.–30.12.2024 | −8,49 % | −7,87 % | −7,87 % | 8,77 % |

Im Referenztest löste die Dynamik-Bremse kein einziges Mal aus. Alle 1.336 Positionen stimmen mit Confirm9 überein. Das ist eine Reproduktion des bekannten Ergebnisses. Die neun überlappenden Abschnitte des durchgehenden Dynamik-Laufs lagen zwischen +253,90 % und +4.387,09 %. Keiner erreichte 6.000 %. Der Zeitraum ab Juni 2025 bleibt negativ. Die Quartalsprüfung ergibt sechs positive Quartale und einen Verlust von 6,52 % im zweiten Quartal 2025. Selektiv begrenzte diesen Quartalsverlust auf 4,09 %.

Die Testdaten einschließlich des Goldzeitraums waren bei der Entwicklung bekannt. Es gibt keinen unabhängigen Nachweis für künftige Performance. Der Chart-Kandidat bleibt bei Close10 mit deaktivierter Risikoautomatik. Die neuen Profile sind Testerprofile.

## Reproduktion

`python -m SnowLab.shield --depth Winter Sommer Referenz Kontrolle Durchlauf` wiederholt Dynamik. Mit `--selective` oder `--adaptive` lassen sich die anderen Regeln wählen. Für Quartale die entsprechenden Bezeichnungen von `2025-Q1` bis `2026-Q3` verwenden. Bereits archivierte Berichte bleiben erhalten und neue Tests liegen unter Backtests. `python -m SnowLab.research` erzeugt den Bericht aus dem mitgelieferten Archiv. Die Ergebnisse enthalten MT5-Berichte, Einstellungen, Orderprotokolle und getrennte Ereignisse BRAKE_ON und BRAKE_OFF.

## Startkapital und Mindestlot

| Start | Ø Netto je Quartal | Median | Schwächstes Quartal | Verlustquartale | Max. Equity-DD |
|---|---:|---:|---:|---:|---:|
| 100 € | +23,91 € | +12,92 € | −6,89 € | 2 von 7 | 11,72 % |
| 500 € | +276,59 € | +230,46 € | −24,56 € | 1 von 7 | 14,99 % |
| 5.000 € | +3.051,29 € | +2.510,01 € | −326,00 € | 1 von 7 | 17,28 % |

Alle drei Beträge wurden mit Dynamik ohne Nachzahlungen getestet. Bereits beim kleinsten getesteten Betrag war der Durchschnitt positiv. Es gibt keine belegte Mindestanlage für künftige Gewinne. Die Ergebnisse enthalten starke Einzelquartale. Bei 100 € entfielen 92,99 € der Summe von 167,35 € aus den sieben getrennten Läufen allein auf das dritte Quartal 2026. Gleiche Prozentwerte lassen sich wegen Mindestlot, Margin und Risikogrenzen nicht auf andere Konten übertragen.

Der MT5-Testhebel 1:100 ist eine Einstellung des Strategietesters. Im 100-€-Test für das dritte Quartal 2025 betrug die gemessene Gold-Margin rund 4,98 % und das Mindestlot 0,001. Vor einer Übertragung auf ein anderes Konto müssen die Kontraktdaten übereinstimmen.

## Aufbau als Versuch für kleine Konten

Im zweiten und dritten Quartal 2025 kam bei 100 € nach der Aktivierung der Bremse kein Trade mehr zustande. Das reduzierte Budget reichte nicht für die Mindestmenge. Selektiv und Dynamik waren in allen sieben 100-€-Tests ergebnisgleich.

Für den zusätzlichen Versuch Aufbau gelten die Dynamik-Regeln. Wenn die Bremse sieben Kalendertage aktiv ist und die Equity über 90 % der Einzahlungen liegt, darf das Risikobudget für einen neuen Einstieg 50 % statt 20 % des normalen Werts betragen. Der Einstieg setzt ein leeres Portfolio voraus. K4 und K5 bleiben gesperrt. Lotgrößen werden weiterhin abgerundet. Bei Unterschreiten der Equity-Schwelle gilt wieder die normale Bremsphase. Dieser Versuch nimmt während der Erholung mehr Risiko als Dynamik.

| Quartal 2025 | Dynamik | Aufbau | Trades Dynamik / Aufbau | Equity-DD Dynamik / Aufbau |
|---|---:|---:|---:|---:|
| April bis Juni | −6,89 € | −5,19 € | 25 / 32 | 7,78 % / 8,65 % |
| Juli bis September | −6,07 € | −2,60 € | 13 / 64 | 6,78 % / 7,63 % |

Die anderen fünf Quartale blieben gleich. Beide Verlustphasen waren vor der Entwicklung bekannt und sind deshalb keine unabhängige Bestätigung. In Ultima zeigt **Kapital** die drei Varianten nebeneinander. **Aufbau** lässt sich auch im Sparplan wählen. Für einen künftigen Vergleich sollten alle Parameter vor neuen Daten eingefroren und die Ergebnisse für dieselben neuen Quartale einschließlich Gebühren, Ausfällen und Mindestlot überprüft werden.

## Sparplan mit 100 € oder 250 € monatlich

Dynamik, 01.09.2025 bis 11.12.2026, 100 € zum Start. Je 15 virtuelle Einzahlungen ab Oktober 2025 vor der weiteren Positionsberechnung. Beide Referenzläufe blieben ohne Bremsphase.

| Rate | Kapital gesamt | Handelsgewinn | Endsaldo | Max. Equity-DD | Trades |
|---|---:|---:|---:|---:|---:|
| 100 € | 1.600 € | 25.012,52 € | 26.612,52 € | 13,40 % | 1.301 |
| 250 € | 3.850 € | 58.480,33 € | 62.330,33 € | 12,33 % | 1.325 |

Mit der 250-€-Rate stammen allein 24.366,38 € aus November 2026. Das entspricht rund 42 % des Handelsgewinns. Die Ergebnisse eignen sich nicht zur Hochrechnung einer garantierten Monatsrendite. Beide Pläne sind in der Sparplanansicht über die Schaltflächen unten direkt aus dem Archiv verfügbar.
