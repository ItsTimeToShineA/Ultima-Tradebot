# Ultima · Wochen- und Kostenprüfung

## Ergebnis mit 1.500 € Startkapital

MT5 mit echten OANDA-TMS-Ticks, Testhebel 1:100 für Dynamik und Balance, keine Einzahlungen in der folgenden Tabelle. Die Vergleichsregeln wurden vor den Kontrollläufen festgelegt. Die 1.500-€-Läufe verwenden dieselben Regeln und daher bereits bekannte Daten.

| Zeitraum | Dynamik | Balance | Ø Woche Dynamik | Ø Woche Balance |
|---|---:|---:|---:|---:|
| 02.01.–29.08.2025 | +4,56 % | +2,76 % | +0,20 % | +0,11 % |
| 02.01.–31.03.2025 | +5,28 % | +6,92 % | +0,65 % | +0,73 % |
| 01.04.–30.06.2025 | −5,88 % | −5,23 % | −0,65 % | −0,56 % |
| 02.06.–29.08.2025 | −5,51 % | −6,71 % | −0,42 % | −0,52 % |
| 14.–18.12.2026 | −3,11 % | −1,37 % | −3,11 % | −1,37 % |
| 16.–18.12.2026 | −4,31 % | −2,06 % | – | – |

Im Lauf ab Januar hatte Dynamik 21 negative von 34 vollständigen Wochen. Der Median betrug −0,14 %. Die beste Woche erreichte +11,85 %. Bei Balance waren 18 Wochen negativ und der Median lag bei −0,13 %. Die höchsten Equity-Rückgänge lagen bei 14,86 % und 15,97 %. Das Ziel von 100 % pro Woche wurde weder im Durchschnitt noch in einer einzelnen dieser Wochen erreicht.

**Sparplan** mit 1.500 € Start und sieben zusätzlichen Einzahlungen zu 250 € von Februar bis August 2025. Dynamik erzielte 2,62 € Handelsgewinn bei 3.252,62 € Endsaldo und 14,01 % maximalem Equity-Rückgang. Balance erzielte −32,49 € bei 3.217,51 € Endsaldo und 10,41 % Rückgang. Die Positionen wurden durch MT5 nach jeder Zahlung neu bemessen.

## Vergleich der 54 MT5-Profile

In der Woche vom 14. bis 18. Dezember 2026 waren 2 von 54 Profilen positiv. Early erzielte +7,78 € (+0,52 %, 28 Trades, Hebel 1:100) und K7 +1,00 € (+0,07 %, 31 Trades, Hebel 1:20). Die übrigen 52 Profile verloren Geld. Alle beginnen bei 1.500 €. Der [Katalog](../Start1500/Katalog.csv) nennt den jeweiligen Testhebel. Viele Varianten teilen sich Signale. Fünf Tage reichen für eine Auswahl unter so vielen ähnlichen Varianten nicht aus.

## Methode und Grenzen

Balance übernimmt Dynamik mit halbem Risikobudget, deaktiviert K4 und K5 durchgehend und verwendet die Wiedereinstiegsregel von Aufbau. Es gab kein neues Modelltraining. Die frühesten K9-Modelle stammen aus 2026. In den verglichenen Dynamik- und Balance-Läufen gab es keine K9-Ausführung. Sie prüfen daher die übrigen Regeln und den Umgang mit Risiko.

[Wochen.csv](Wochen.csv) zeigt die gebuchten Nettoergebnisse im Verhältnis zum Saldo zum Wochenbeginn. Wochen zählen von Montag bis Freitag nach Brokerzeit einschließlich inaktiver Wochen. Teilwochen gehen nur in die Gesamtrendite ein. Offene Gewinne oder Verluste sind nicht im Wochensaldo enthalten. Der maximale Equity-Rückgang stammt hingegen direkt aus MT5. Die Zeitfenster überschneiden sich und dürfen nicht als unabhängige Stichproben addiert werden.

Die Goldtests 2023 und Januar bis September 2024 waren zuvor nicht im lokalen V203-Testarchiv. Sie liefen separat mit 5.000 USD, weil echte EUR/USD- und Nasdaq-Ticks erst ab 2025 vorliegen. K0, K1, K2 und K12 blieben dort aus. Beide Profile verloren Geld. Weitere archivierte Läufe über 100 € und 5.000 € dienen der Dokumentation der früheren Teststände. Der vollständige Portfoliotest auf den neu hinzugekommenen Ticks vom 16. bis 18. Dezember 2026 umfasst nur drei Tage. Die Katalogwoche enthält zusätzlich zwei bereits bekannte Tage. Komplette Unabhängigkeit von früheren Forschungsdaten lässt sich nicht belegen.

## Was die Forschung für Ultima hergibt

1. **Die Behauptung über 68.000 % ist unbelegt.** [Yogesh Malhotra, SSRN 3306817](https://papers.ssrn.com/sol3/papers.cfm?abstract_id=3306817) beschreibt einen Beratungsauftrag im Umfeld eines früheren Goldman-Sachs-Mitarbeiters. Der [achtseitige Volltext](https://www.researchgate.net/profile/Yogesh-Malhotra-2/publication/330264026_Guidance_to_a_Goldman_Sachs_alumnus_Hedge_Fund_with_400_Billion-500_Billion_AUM_Alpha_Trading_Strategies_Analysis_Maximizing_Alpha_for_Hedge_Funds_and_High_Frequency_Econometrics_for_Analyzing_Price_I/links/60a581eba6fdcc3f30ef195e/Guidance-to-a-Goldman-Sachs-alumnus-Hedge-Fund-with-400-Billion-500-Billion-AUM-Alpha-Trading-Strategies-Analysis-Maximizing-Alpha-for-Hedge-Funds-and-High-Frequency-Econometrics-for-Analyzing-Pric.pdf) enthält weder diese Rendite noch handelbare Regeln, die sie reproduzieren würden. Die Zahl von 400 bezieht sich auf untersuchte Strategien. Relevant sind die Kritik an der Auswahl der Strategien auf Seite 2 und die Diskussion über Liquidität, Spreads und Markteinfluss auf den Seiten 3 bis 7.
2. **Kosten statt idealer Ausführung messen.** [Frazzini, Israel und Moskowitz](https://www.aqr.com/insights/research/working-paper/trading-costs-of-asset-pricing-anomalies) messen Ausführungskosten mit institutionellen Aktientransaktionen. Deren Kostenwerte sind nicht auf diese CFDs übertragbar. Wir prüfen deshalb in [Kosten.csv](Kosten.csv) eigene Ausführungen. Die Szenarien ziehen je Trade zusätzlich 1 %, 2 % oder 5 % des geplanten Geldrisikos R ab. Bei 10 € Risiko sind 2 % R genau 0,20 €. Das ist eine statische Nachrechnung ohne neue Positionsgrößen und kein geschätzter tatsächlicher Brokeraufschlag.
3. **Auswahlfehler vermeiden.** [Bailey et al.](https://www.davidhbailey.com/dhbpapers/backtest-prob.pdf) untersuchen die Gefahr der Überanpassung durch Auswahl aus vielen Varianten. Die 54 MT5-Profile der Katalogwoche verwenden dieselben Markttage. Den Wochensieger als neuen Standard zu wählen würde die Auswahl verzerren. Es wurde keine statistische Überanpassungswahrscheinlichkeit berechnet.
4. **Positionsgröße und Tageszeit getrennt prüfen.** [Moreira und Muir](https://www.nber.org/papers/w22208) untersuchen eine Anpassung des Risikos an die Volatilität. [Wei](https://papers.ssrn.com/sol3/papers.cfm?abstract_id=7257240) untersucht Gold und Silber nach Handelssitzung und zeigt, wie Kosten die Resultate verändern. Die Märkte und Daten überschneiden sich zum Teil mit unseren Beobachtungen. Die Arbeiten liefern Hypothesen und keine Bestätigung der Ultima-Renditen.

## Entscheidung

Bei Dynamik reichen im Januar–August-Lauf zusätzliche Kosten von 3,02 % R pro Position, um den Gewinn aufzuzehren. Bei Balance sind es 1,32 % R. Bei 2 % R bleiben +23,13 € und −21,44 €. Der bereits in der Strategie verwendete Schwellenwert 0,05 für das Verhältnis von Ausführungskosten zu Risiko liefert kein durchgängig positives Auswahlkriterium. Im ersten Quartal 2025 brachten die günstiger eingestuften Dynamik-Trades zusammen −36,80 €, im zweiten +129,95 €. Die Trennung ist eine Diagnose, kein neuer gefilterter Backtest.

Für den nächsten unabhängigen Vergleich bleiben die beiden Regeln eingefroren. Zuerst über ein neues, vollständiges Quartal Ausführungen, Slippage und Gebühren erfassen. Danach Nettoergebnis, Equity-Rückgang und Median der Wochen vergleichen. Bis dahin bleibt Dynamik die Vergleichsbasis, Balance ein Testprofil. Keine Echtgeldfreigabe.
