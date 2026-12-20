# Ultima · Einstiege

**Impuls ist ein Forschungsprofil.** Dynamik bleibt die Vergleichsbasis. Beide Filter verwenden die bisherigen Strategiemodule. Es gab kein neues KI-Training. Alle Tests laufen im isolierten MT5-Strategietester mit 1.500 € Startkapital, ohne Einzahlungen und mit echten OANDA-TMS-Ticks.

[Alle Testläufe](Vergleich.csv) · [Vierwochenfenster](VierWochen.csv) · [Filtercode](../V203/Kompass.mqh)

## Ergebnisse

| Zeitraum und Testhebel | Dynamik | Kompass | Impuls |
|---|---:|---:|---:|
| Januar bis August 2025, 1:20 | +1,53 % | −9,62 % | +3,51 % |
| Januar bis August 2025, 1:100 | +4,56 % | −7,39 % | +14,57 % |
| 14.–18. Dezember 2026, 1:20 | −2,27 % | +2,08 % | −3,42 % |
| 14.–18. Dezember 2026, 1:100 | −3,11 % | +4,70 % | −2,93 % |

Impuls lag im längeren Lauf bei beiden Hebeln vorn. Bei 1:20 sank der maximale Equity-Rückgang gegenüber Dynamik von 15,84 % auf 10,08 %. Allerdings waren nur 15 von 31 Vierwochenfenstern positiv, bei Dynamik 17. Ohne die zwei größten Gewinne blieben bei Impuls −42,89 € bei 1:20 und +1,53 € bei 1:100. Im Dezember verlor Impuls bei 1:20 alle fünf Trades. Beim Test von Kompass führten ausschließlich die Abstandsregeln zu zusätzlichen Ablehnungen. Die beiden anderen Regeln verhinderten in diesen Läufen keinen Einstieg.

## Was der Filter beim Einstieg kennt

Die Strategie verwendet geschlossene Kerzen. Auf M15 und H1 zählt ein Trend in Signalrichtung jeweils +1, ein entgegengesetzter Trend −1. Die Einordnung prüft den bestehenden Trendindikator, die Lage zum EMA 20 und dessen Steigung. Der Abstand ist die Differenz zwischen letztem M5-Schluss und M15-EMA 20 in Signalrichtung geteilt durch den M15-ATR. Die Regeln gelten für Gold. Das Nasdaq-Modul K12 bleibt unverändert.

1. **Kompass** sperrt K0, K1, K2 und K8 bei negativem Trendwert. Bei anderen Goldmodulen verlangt er dann eine geschlossene M5-Kerze in Handelsrichtung, die auch gegenüber dem vorherigen Schluss stärker ist. Bei positivem Trendwert und mehr als 1,5 ATR Abstand verwirft er den Einstieg als zu spät.
2. **Impuls** lässt bei Gold genau die als zu spät eingestuften Signale zu. Die übrigen Risiko-, Kosten- und Portfolioregeln bleiben aktiv. Eine Freigabe ist keine Ausführung.

Die zweite Regel entstand nach Sichtung der Ergebnisse von Kompass. Bei Hebel 1:100 entfielen von Januar bis August 2025 auf 58 eindeutig zugeordnete, als zu spät abgelehnte Dynamik-Trades zusammen +127,42 €. Das ist keine direkte Gewinnprognose. Andere Einstiege verändern Kontostand, Positionsgrößen und belegte Strategieplätze. Deshalb wurde Impuls komplett neu in MT5 ausgeführt.

## Grenzen

Die Zeitfenster wurden bereits betrachtet und überschneiden sich. Quartale und Sommer starten jeweils neu mit 1.500 €. In den Vierwochenfenstern bleibt die Kontohistorie erhalten. Das Verhältnis aus gebuchten Gewinnen und Verlusten zu Beginnsaldo berücksichtigt auch inaktive Wochen. Die Fenster überlappen sich um drei Wochen. Maximaler Equity-Rückgang und längste Verlustserie werden für den jeweiligen Gesamtlauf separat ausgewiesen.

Die Spalte **Ohne Top 2** zieht die zwei größten positiven Trade-Ergebnisse vom Nettogewinn ab. **+2 % R** zieht je Trade zusätzlich 2 % des geplanten Geldrisikos ab. Beide Nachrechnungen lassen spätere Positionen unverändert. Die Testhebel sind Szenarien und belegen keine konkreten Kontokonditionen.

## Bedienung

Über **Strategien → Einstiege** oder direkt über `& ".\START_ULTIMA.bat" Einstiege`. Oben Zeitraum, Hebel und Filter wählen. Die obere Tabelle enthält die Gesamtergebnisse. Darunter stehen die Goldsignale nach den bisherigen Vorprüfungen, vor den Portfolioregeln. Die letzte Spalte zeigt das Nettoergebnis des Dynamik-Trades bei eindeutiger Übereinstimmung von Signalzeit, Ausführungssekunde, Modul und Richtung. Ein Doppelklick auf den Betrag öffnet diesen Chart. Die Schaltfläche **Filter-Trades** zeigt die tatsächlich ausgeführten Trades des gewählten Filters.

`python -m SnowLab.compass` erzeugt fehlende Läufe und erneuert die Tabellen. Bestehende Berichte werden nicht überschrieben. Die Erweiterung wird nur in der temporären Testkopie des Experten eingebaut.

## Nächster unabhängiger Test

Die Regeln bleiben für das erste vollständige Quartal 2027 unverändert. Geplanter Zeitraum vom 4. Januar bis 31. März mit jeweils 1.500 €, ohne Nachzahlungen. Primärvergleich bei 1:20 gegen Dynamik, 1:100 als Zusatzszenario. Für eine Weiterprüfung muss Impuls nach dem Kostenaufschlag positiv bleiben, Dynamik nach demselben Aufschlag übertreffen und höchstens denselben maximalen Equity-Rückgang haben. Zusätzlich schwere Verlustserien und Gewinnkonzentration ausweisen. Ein bestandenes Quartal allein wäre keine Echtgeldfreigabe.
