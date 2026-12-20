# Ultima · Risikoprüfung und Trade-Journal

Über **Risikoanalyse** lassen sich Vergleich und Schutzvariante mit einem Doppelklick je Zeile im Journal öffnen. **Trade-Chart** zeigt den letzten Abschluss im geladenen V203-MT5-Archiv. Unter **Trades** öffnet ein Doppelklick eine einzelne Position. Mit den Pfeiltasten wechselt man die Position, mit dem Mausrad den sichtbaren Zeitraum.

Die Markierungen stammen aus MT5-Ausführungen und können aufgrund des Spreads außerhalb einer M5-Kerze liegen. Das Journal zeigt ursprüngliche Stopps und Ziele. Die beiden einfachen gleitenden Durchschnitte verwenden 20 und 50 M5-Schlusskurse. Widerstand und Unterstützung entsprechen Hoch und Tief der 24 abgeschlossenen M5-Kerzen vor dem Einstieg. Diese Linien dienen der nachträglichen Analyse. Sie beschreiben keine zusätzliche Einstiegsregel. Der Chart kann spätere Kurse zeigen. Die Strategie steht am oberen Rand.

Die M5-Kurse in `Kurse` stammen aus dem lokalen MT5-Export über `V203/Bars.mq5` für GOLD.pro und US100.pro. Die CSV-Spalten enthalten Brokerzeit in Sekunden, Open, High, Low und Close. Der Archivstand endet am 18.12.2026. Am 29.08.2025 fehlt bei der letzten Ausführung die passende Schlusskerze. Das Journal zeigt den Exit separat. Ohne Einstiegskerze bleibt die Kursansicht leer.

Gewinn- und Verlustserien zählen geschlossene Positionen nach Nettoergebnis. Null unterbricht beide Serien. Das Journal verwendet die Reihenfolge der MT5-Abschlüsse. Der maximale Equity-Rückgang bezieht sich auf den ganzen Lauf einschließlich offener Positionen. Der Saldo-DD in der Monatsliste berücksichtigt nur geschlossene Trades.

## Schutzvariante

Die beiden Entwicklungsfenster von 2025 überschneiden sich. K4 und K5 waren in beiden negativ. Die Variante kombiniert Confirm9 ohne diese Module mit dem Faktor 0,35 für das Risiko. Es gibt keine datumsabhängige Ausnahme und kein neues KI-Training. K9 hat erst ab Januar 2026 Modelle. Der Anteil der beiden gleichzeitig geänderten Faktoren am Ergebnis wurde nicht getrennt gemessen.

| Zeitraum | Vergleich | Schutz | Max. Equity-DD Schutz | Trades | Längste Gewinn- / Verlustserie |
|---|---:|---:|---:|---:|---:|
| 02.01.–29.08.2025 | −3,32 % | +3,06 % | 14,58 % | 463 | 8 / 11 |
| 02.06.–29.08.2025 | −18,86 % | −3,85 % | 8,63 % | 152 | 6 / 11 |
| 01.09.2025–11.12.2026 | +6.578,76 % | +337,57 % | 9,17 % | 1.397 | 11 / 10 |
| Gold 01.10.–30.12.2024 | −19,66 % | −5,34 % | 7,35 % | 163 | 7 / 8 |

Jeder Lauf startet bei 5.000 und 1:100. MT5 meldete 100 % echte Ticks. Vergleich 2025 mit Fade, im Referenzfenster mit Confirm9. Der zusätzliche Goldvergleich nutzt USD und lässt K0, K1, K2 und K12 auf beiden Seiten weg. Für EUR/USD und US100.pro beginnen echte Ticks erst 2025. Die numerische Kostenreserve für Gold beträgt im USD-Versuch 8 USD je Lot. Es gibt keinen Währungswechsel im Goldtest. Die Goldkontrolle belegt weder die Übertragbarkeit auf das EUR-Portfolio noch eine unabhängige KI-Prognose.

Mit geschlossenem MT5 startet `python -m SnowLab.shield Winter Sommer Referenz Kontrolle GoldBasis` neue lokale Tests. Die mitgelieferten Berichte bleiben erhalten. Die fünf Ergebnisse liegen unter [Schutz](Schutz/).

## Sparplan

**Sparplan** unterstützt Dynamik, Selektiv, Adaptiv, Schutz, Confirm9, Fade und Close10. Startgeld, monatliche Rate und Daten im Format JJJJ-MM-TT können geändert werden. **Laden / testen** lädt passende lokale Ergebnisse oder startet mit geschlossenem MT5 einen neuen Einzeltest. Eine Rate von 0 deaktiviert Einzahlungen. Neue Kontosimulationen verwenden 1:100 und Brokerdaten ab 02.01.2025. Der erste Monat enthält nur den Startbetrag. Ab dem Folgemonat wird am ersten verfügbaren Testtag virtuell eingezahlt. Positionsgrößen basieren auf dem aktualisierten Konto und unterliegen den Lot- und Marginregeln. Der Zinseszinseffekt entsteht durch die Wiederanlage. Es gibt keinen festen Zinssatz.

Im [100-€-Test](Kleinkonto/L100/Schutz/) wurden 1.600 € eingezahlt. Der Endsaldo von 3.294,35 € enthält 1.694,35 € Handelsgewinn. Die 1.150 Positionen hatten maximal 11 Gewinner und 10 Verlierer in Folge. Maximaler Equity-DD 5,87 %. Einzahlungen sind von Handelsgewinnen getrennt. Es wurden keine echten Buchungen oder Orders veranlasst.
