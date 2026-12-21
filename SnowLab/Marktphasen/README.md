# Radar · Marktphase und rollierende Jahresläufe

**Ergebnis der zwölf Radar-Fenster** · 12 positiv, 0 mit mindestens 1.200 %. Bei 1.500 € Startkapital entspricht das Ziel 19.500 € Endsaldo. Die Renditen reichen von +25,43 % bis +145,03 %, der Median der ungerundeten Renditen liegt bei +74,07 %. Der höchste Equity-Rückgang unter den zwölf Läufen liegt bei 15,62 %. Die längste Folge umfasste 25 Verlusttrades.

[Jahresläufe](Jahre.csv) · [Marktphasen](Phasen.csv) · [Modulvergleich](Bausteine.csv) · [Interaktiver Bericht zum lokalen Öffnen](Jahrescheck.html)

**Direktvergleich** · Dynamik erreichte in allen zwölf Fenstern eine höhere Rendite als Radar. Minimum +42,94 %, Median +172,03 %, Maximum +459,69 %. Auch Dynamik verfehlte das Ziel in allen Fenstern. Radar reduzierte den maximalen Equity-Rückgang nur in den ersten fünf Fenstern. Die längste Verlustserie von Dynamik betrug zehn Trades. Radar wird daher nicht zum Standard.

[Stabilität aller Module](Stabilitaet.csv) · In den zwölf Dynamik-Läufen lag der Durchschnitt von K0 zwischen +0,594 und +1,190 R pro Trade. Sowohl K0 allein als auch die Gruppe K0/K1/K2/K8 waren in allen Fenstern in Euro und in R positiv. Selbst ohne die zwei größten R-Gewinne je Fenster blieb die Summe in R positiv. Bei K7 war die Summe in R in allen zwölf Fenstern negativ, der Euro-Beitrag durch unterschiedlich große Positionen in neun positiv. Ein isoliertes Abschalten von K7 lässt sich daraus nicht ableiten. Alle Modulwerte beziehen sich auf die im jeweiligen Gesamtportfolio ausgeführten Positionen.

## Direktvergleich der zusätzlichen Regeln

Je Zelle stehen die Rendite und die Trefferquote in Prozent. Jedes Konto startet bei 1.500 € ohne Nachzahlungen. Die drei Spalten umfassen zwölf Monate ab dem angegebenen Monat.

| Variante | Januar 2025 | Juli 2025 | Dezember 2025 |
|---|---:|---:|---:|
| Dynamik | 42,94 / 44,54 | 182,66 / 50,61 | 459,69 / 54,15 |
| Momentum20 | 43,31 / 45,29 | 188,71 / 50,77 | 454,13 / 54,24 |
| Trail | 0,78 / 44,30 | 127,76 / 50,30 | 339,22 / 53,93 |
| Sichern | 45,50 / 51,38 | 157,10 / 56,75 | 304,07 / 58,67 |
| Ausbruch | 48,75 / 42,43 | 135,23 / 48,79 | 273,89 / 49,33 |

Momentum20 senkte den maximalen Equity-Rückgang in allen drei Fenstern leicht. Sichern lieferte mehr Trades und höhere Trefferquoten, gab aber im zweiten und dritten Lauf viel Rendite ab. Ausbruch erreichte mit 879, 1.033 und 1.192 Trades in diesen Fenstern jeweils mehr Abschlüsse als Dynamik. Seine 171, 152 und 150 zusätzlich ausgelösten K2-Trades erzielten zusammen pro Lauf +479,23 €, +696,56 € und +614,20 €. Die Gesamtwirkung umfasst aber auch verdrängte Signale, Änderungen der Lotgrößen und verlängerte Exits. Keine dieser Regeln ist als universelle Verbesserung belegt.

## Was in den Referenzläufen funktioniert hat

Vom 01.09.2025 bis zum 11.12.2026 starteten die Referenzläufe mit 5.000 €. Das C++-Minutenmodell erreichte +10.258,99 %, Dynamik im MT5-Tester bei 1:100 +6.578,76 %. Der Zeitraum umfasst mehr als zwölf Monate. 1.120 der 1.327 C++-Einstiege stimmen nach Minute, Symbol, Modul und Richtung mit MT5 überein. Ausführungspreis, Volumen und Exit können abweichen.

Wir vergleichen jeden abgeschlossenen Trade nach Abzug der gebuchten Kosten mit dem geplanten Geldrisiko bei Einstieg (R). So dominieren die großen Lots am Ende der Referenz den Vergleich weniger. Im MT5-Referenzlauf allein entfielen auf November 2026 rund 131.212 € von 328.938 € gebuchtem Gesamtgewinn. Die Kontogröße und die Reihenfolge der Gewinne sind für die kumulierte Rendite wesentlich.

| Ø Nettoergebnis in R pro Trade | K0 | K0, K1, K2, K8 | K7, K10, K11 |
|---|---:|---:|---:|
| C++ V203 Referenz | +0,969 | +0,638 | +0,089 |
| MT5 Dynamik Referenz | +1,018 | +0,618 | +0,073 |
| Dynamik Jan.–Aug. 2025, 1.500 €, 1:100 | +0,621 | +0,403 | −0,155 |
| Dynamik Kalenderjahr 2025, 1.500 €, 1:20 | +1,177 | +0,716 | −0,091 |

K0 steckt auch in der mittleren Gruppe. 109 von 145 C++-Einstiegen dieser Gruppe wurden auch im MT5-Referenzlauf gefunden. Die Gruppe erzielte in MT5 +84,618 R bei 137 Trades. Im Zeitraum vor September 2025 erreichten die 76 Trades +30,648 R, ohne die zwei größten R-Gewinner +23,69 R. Die Normierung in R ersetzt keinen Portfoliotest.

### Übernommene Regeln

Die [ursprünglichen Signale](../V203/R1/SNOW5_Signals.mqh) bleiben unverändert. Die Testvariante **Kern** schützt vier Module vor einer zusätzlichen Ablehnung durch den neuen Phasenfilter.

* **K0** verlangt einen bestätigten H1-Ausbruch über die vorherigen 20 Stundenkerzen, passende H1- und H4-Trends, Momentum und Bestätigung durch EUR/USD. Für Short gilt die entsprechende Gegenrichtung.
* **K1** sucht nach einem starken Gegenimpuls eine Erholung bei übereinstimmenden Trends auf M15, M30, H1 und H4 und prüft zusätzlich den US100.
* **K2** handelt den Ausbruch aus der Morgenspanne bei übereinstimmenden Trends und passender EUR/USD-Bewegung.
* **K8** prüft die Rückeroberung nach einem Impuls mit Bestätigung auf M15.

Frühere Prüfungen zu Kosten, Margin, Positionsgrößen und Portfoliokonflikten bleiben aktiv. Es gab weder neues Modelltraining noch eine Erhöhung des Risikobudgets. Es gibt keine nachgewiesen universelle Regel. Die Teilmenge wurde nach Sichtung historischer Ergebnisse gewählt.

## Wie Radar zwischen Strategien umschaltet

[Filtercode](../V203/Phase.mqh) · [Testaufbau](../compass.py) · [Auswertung](../phase.py)

Bei jedem verfügbaren Goldsignal berechnet Radar aus 17 abgeschlossenen M15-Schlusskursen die absolute Nettoänderung geteilt durch die Summe der 16 absoluten Einzeländerungen. Bei ausbleibender Bewegung ist der Wert null. Ein hoher Wert zeigt eine gerichtete Bewegung. Die Zahl der Signale misst keine Zeitanteile der Marktphasen.

| Effizienz | Strategie | Zusätzliche Bedingung für Gold |
|---|---|---|
| Bis einschließlich 0,20 | Umkehr am Rand | K3, K4, K5, K6, K7, K10 oder K11. M5-Schluss im äußeren Drittel oder darüber hinaus, Long am unteren Rand und Short am oberen. Zwei aufeinanderfolgende M5-Kerzen und Umkehr in Handelsrichtung gegenüber Eröffnung und vorherigem Schluss. |
| Über 0,20 und unter 0,35 | Dynamik | Bisherige Freigabe ohne weitere Sperre |
| Ab 0,35 | Impuls | Bewegung in Handelsrichtung, positive Trendbewertung aus M15/H1 und Abstand vom EMA 20 über 1,5 M15-ATR in Handelsrichtung |

US100 behält die bisherigen K12-Regeln. Die Phasenerkennung ist auf Gold beschränkt. Der nachträgliche Test rekonstruiert für jedes Goldsignal die M15-Effizienz und die M5-Umkehr aus den archivierten M5-Kerzen. In zehn der zwölf Radar-Fenster war der Nettoertrag der Seitwärtstrades negativ.

**RadarPause** sperrt Gold im Seitwärtsmarkt. **Kern** verwendet RadarPause und lässt zusätzlich die vier ursprünglichen Module in allen Phasen zu. Beide wurden nach ersten Ergebnissen als Kontrollvarianten ergänzt, mit Neustart im Januar, Juli und Dezember 2025. Die Tests zeigen auch Auswirkungen auf spätere Positionsgrößen und belegte Strategieplätze.

## Aussagekraft und Bedienung

OANDA TMS, MT5-Modell 4, gemeldete 100 % echte Ticks, Kontohebel 1:20, jeweils 1.500 € ohne Nachzahlungen. Die gemeinsamen lokalen Monatsdateien für GOLD.pro, US100.pro und EURUSD beginnen im Januar 2025. Der letzte volle Monat ist November 2026. Somit lassen sich zwölf vollständige Kalenderjahresfenster mit Start jeweils am Monatsersten prüfen. Die Testfenster teilen jeweils elf Monate mit ihren Nachbarn und enthalten bereits verwendete Entwicklungsdaten. Ein unabhängiger Nachweis für neue Marktbedingungen steht aus. Die Tickqualität im Tester garantiert keine zeitgleiche Verfügbarkeit aller Märkte und keine identische Live-Ausführung.

**Jahrescheck** startet über `& ".\START_ULTIMA.bat" Jahrescheck`. Oben ein Jahr auswählen, unten die Phase doppelt anklicken, danach eine Ausführung im Chart öffnen. Die Vergleichsprofile haben eigene Trade-Journale. Die Rendite im normalen Strategiekatalog gehört weiterhin zur Woche vom 14. bis 18. Dezember 2026. **V203-Vergleich** zeigt die historischen Einzelmodule und Gruppen.

Die beiden Stressrechnungen ziehen bei unveränderten Ausführungen entweder zusätzlich 2 % des geplanten Geldrisikos pro Trade oder die zwei größten Geldgewinne ab. Der maximale Equity-Rückgang stammt aus MT5, die Verlustserie folgt abgeschlossenen Trades. Die Monatskurven zeigen gebuchte Salden.

Mit `python -m SnowLab.phase` werden fehlende MT5-Läufe ergänzt und die Berichte erneuert. Bereits archivierte Tests bleiben bestehen. Die Variante wird nur in der temporären Tester-Kopie aktiviert. Die Oberfläche liest die Ergebnisse offline.

## Öffentliche Strategien und die zwei zusätzlichen Kontrolltests

Die drei Testfenster beginnen im Januar, Juli und Dezember 2025. Für beide Varianten bleibt Dynamik die Ausgangsstrategie. Sie werden getrennt geprüft, damit die Änderungen zugeordnet werden können.

* **Momentum20** orientiert sich am [Time-Series Momentum von Moskowitz, Ooi und Pedersen](https://www.aqr.com/Insights/Research/Journal-Article/Time-Series-Momentum). Die Autoren untersuchen die eigene Renditehistorie verschiedener Futures und Forwards. Die Halbierung des Risikobudgets für K7 gegen die Bewegung der letzten 20 abgeschlossenen Gold-Handelstage ist eine eigene Hypothese. Mindestlots, Kosten und Margin können die tatsächliche Änderung begrenzen.
* **Trail** adaptiert den [Chandelier Exit von Charles Le Beau](https://chartschool.stockcharts.com/table-of-contents/technical-indicators-and-overlays/technical-overlays/chandelier-exit). Bei K0, K1, K2 und K8 prüft der Bot ab einer abgeschlossenen Minute mit mindestens einem Referenz-Stoppabstand Kursgewinn, ob er den Stopp nachziehen kann. Für Long zählt das Hoch der letzten 22 abgeschlossenen M15-Kerzen minus drei mittlere True Ranges, für Short das Tief plus drei mittlere True Ranges. Der Stopp darf nur enger werden und muss auf der Gewinnseite des Einstiegskurses liegen. Die M15-Übertragung und die Aktivierungsschwelle sind eigene Anpassungen.
* Der [institutionelle Kostenvergleich von Frazzini, Israel und Moskowitz](https://www.aqr.com/insights/research/working-paper/trading-costs-of-asset-pricing-anomalies) zeigt, warum Ausführungskosten geprüft werden sollten. Die dort untersuchten Aktiengeschäfte liefern keine Kostenschätzung für diesen Gold-CFD.

[Tradewege.csv](Tradewege.csv) enthält die einzelnen Ausführungen. Die letzten vier Spalten messen Bewegungen in ursprünglichen Preisabständen zwischen Einstieg und Stopp. Das Journal nutzt die tatsächlichen Ein- und Ausstiegskurse sowie die Hochs und Tiefs vollständig dazwischenliegender M5-Bid-Kerzen. Die Einstiegs- und Ausstiegskerzen bleiben außen vor. Bei Short wäre der Ask zum Schließen nötig. Die Extremwerte sind daher Näherungen und keine garantierten Ausführungspreise. Ohne vollständige Zwischenkerze bleiben die Felder leer. Die Anzeige dient ausschließlich der Nachanalyse und beeinflusst den Tester nicht.

## Ausstiege und Trefferquote

[Einzelne Ausstiege](Ausstiege.csv) · Die Ansicht **Ausstiege** unterscheidet den ursprünglichen Stopp, nachgezogene Stopps, Kursziele und Schließungen durch den Bot. Der gemeldete Ausstiegsgrund beschreibt den Auslöser. Ob die Entscheidung falsch war, lässt sich daraus allein nicht erkennen. Ein profitabler Stopp zählt als Gewinner. Die Trefferquote teilt Abschlüsse mit positivem Nettoergebnis durch alle abgeschlossenen Trades.

**Sichern** prüft bei K7, K10 und K11 nach einer abgeschlossenen Minute mit mindestens 0,5 Referenz-Stoppabständen Gewinn, ob ein engerer Stopp auf der Gewinnseite möglich ist. Der Zielabstand beträgt 0,1 Referenz-Stoppabstände plus Kostenpuffer. Die ursprünglichen Risikogrenzen und die Brokerprüfung bleiben bestehen. Die Regel entstand nach Betrachtung der Verluststopps im Kalenderjahr 2025. Sie kann längere Gewinnbewegungen vorzeitig beenden und garantiert keinen Mindestgewinn.

Alle fünf Zusatzvarianten werden separat im **Jahrescheck → Kontrolltests** ausgewiesen. Jeder dieser Vergleiche nutzt drei bereits untersuchte Fenster. Die Testzahlen sind historische Simulationen und erlauben keine Aussage über garantierte Gewinne.

## Getrennte Prüfung auf späteren Daten

Die 6.578,76 % und 10.258,99 % sind keine Jahresrenditen. Bei 1.500 € wären für +1.000 % nach einem Jahr 16.500 € nötig und für +1.200 % 19.500 €. Keines der zwölf Fenster von Dynamik oder Radar erreichte auch nur die erste Marke. Die früheren Referenzdaten sind Bestandteil der Vergleichsfenster. Ein positives Testergebnis kann mit negativen Ergebnissen in der Zukunft vereinbar sein.

Der [eingefrorene Quellstand](Pruefung2027/Stand.json) vergleicht Dynamik mit Momentum20. Das niedrigere Risiko in allen drei untersuchten Kontrollfenstern ist der Grund für diese Vorauswahl. Sie beruht auf bekannten Daten. Eine unabhängige Prüfung steht aus. Beide Profile erhalten ein neues Konto mit 1.500 € und Hebel 1:20, ohne Nachzahlungen. Die festen Fenster sind das erste Quartal 2027 als Zwischenstand und das Kalenderjahr 2027 als Haupttest. Der Quartalslauf ist Teil des Jahres und beeinflusst die festgelegten Regeln nicht.

Nach Abschluss des jeweiligen Fensters lässt sich diese Git-Version mit `python -m SnowLab.blind Q1` oder `python -m SnowLab.blind Jahr` lokal im MT5-Tester prüfen. Das Programm verweigert vorzeitige Ausführung und einen geänderten Regelstand. Es gibt keinen automatischen Start und keine Freigabe für Echtgeld.

## Goldausbrüche und gleitende Durchschnitte

[Analyse aller Markenbrüche](Durchschnitte.csv) · [Einzelereignisse der MT5-Kontrollen](Ausbrueche.csv)

Vom 01.01.2025 bis 30.11.2026 untersucht die Kursanalyse M15-Kerzen, die das Hoch oder Tief der 20 vorherigen Kerzen überschritten. Für die Folgestunde müssen zwölf vollständige M5-Kerzen vorliegen. Eine Kerze, die beide Seiten durchbricht, kann zwei Ereignisse liefern. Bewegungen und Zeiträume überlappen sich. Die Rechnung auf Bid-Kerzen enthält keine Handelskosten, keine konkrete Stoppreihenfolge und keine Ausführungsgarantie.

Von 10.123 Ereignissen endeten 5.229 ohne Schluss jenseits der Marke. Bei 4.894 lag der Schluss außerhalb. Als starker Schluss gilt eine Kerze in Ausbruchsrichtung mit mindestens 1,5 vorherigen M15-ATR Spanne und Schluss im äußeren Viertel. Unter 1.483 solchen Ereignissen erreichten 803 in der Folgestunde mindestens eine weitere vorherige ATR in Ausbruchsrichtung. Bei zusätzlicher Bestätigung durch EMA 20 gegenüber EMA 50 auf H1 waren es 488 von 843. Davon unabhängig endeten 240 der 843 wieder innerhalb der durchbrochenen Grenze. Die mittlere gerichtete Veränderung nach einer Stunde mit H1-Bestätigung betrug +0,1965 ATR in 2025 und +0,1182 ATR bis November 2026. Treffer einer Kursmarke sind keine gewonnenen Trades.

Die Zusatzvariante **Ausbruch** nutzt diese Bedingungen auf abgeschlossenen Kerzen für neue K2-Signale, wenn kein ursprüngliches K2-Signal ansteht und die Richtungswartezeit von 480 Minuten abgelaufen ist. Anfangsstopp zwei vorherige ATR, Ziel drei Stoppabstände. Die bisherige Risikosteuerung kann Signale ablehnen. Bei K0 und K2 kann das Ziel um einen Referenz-Stoppabstand erweitert werden, wenn beide Trendzeiträume passen und der letzte abgeschlossene Minutenkurs mindestens 80 % des Zielwegs erreicht hat. Voraussetzung ist ein gleichzeitig engerer Stopp auf 60 % des bisherigen Zielwegs. Einstieg und Ausstieg werden in dieser Variante gemeinsam getestet. Die Wirkung einer Einzelregel lässt sich daraus nicht isolieren.

**SMA / EMA** im Journal und in der Ausbruchsansicht zeigt die Perioden 9, 20, 50, 100 und 200 auf M5, M15 und H1, jeweils einschließlich Steigung, Kursabstand und Kurskreuzung. Die Rekonstruktion aus M5-Bid-Kerzen verwendet nur abgeschlossene Intervalle. Die Folgestunde spielt bei der Signalerzeugung keine Rolle. Die Ausbruchsanalyse ist explorativ. Ein Bericht lässt sich mit `python -m SnowLab.breakout`, `python -m SnowLab.averages` und `python -m SnowLab.exits` nach dem Jahrescheck erneuern.

## Eröffnungen in Asien, London und New York

[Auswertung der Eröffnungsstunden](Handelszeiten.csv) · [Einzelne Eröffnungen](Eroeffnungen.csv) · [Dynamik-Trades je Fenster](Sessiontrades.csv)

Als Vergleichszeiten für Gold verwenden wir die regulären Aktienmarkteröffnungen in [Tokio um 09:00](https://www.jpx.co.jp/english/equities/trading/domestic/01.html), [Hongkong um 09:30](https://www.hkex.com.hk/Global/Exchange/FAQ/Securities-Market?sc_lang=en), [London um 08:00](https://www.londonstockexchange.com/en/resources/faqs/personal-investing) und [New York um 09:30](https://www.nyse.com/trade/hours-calendars), jeweils Ortszeit. Der Goldhandel hat andere Öffnungszeiten. Die Berechnung verwendet exchange_calendars 4.13.4 mit XTKS, XHKG, XLON und XNYS, Börsenfeiertage und die Zeitzone Europe/Warsaw für die Brokeruhr. Sie entspricht der NY08-Zuordnung im Experten und den beobachteten Verschiebungen der täglichen Gold-Handelspause im März und Oktober. Die feste UTC-Eingabe einzelner älterer Strategieregeln wurde nicht verändert.

Über komplette erste Stunden von Januar 2025 bis November 2026 werden die ersten 15 Minuten als Spanne verwendet. Der erste abgeschlossene M5-Kurs außerhalb zwischen Minute 20 und 55 zählt als Ausbruch. Entscheidend für die Rückschau ist, ob der letzte Schluss nach 60 Minuten auf derselben Seite außerhalb liegt. Zwischenzeitliche Rückläufe sind möglich.

| Börse | Vollständige Stunden | Ausbrüche | Bei Stundenschluss außerhalb | Ø Spanne der Stunde |
|---|---:|---:|---:|---:|
| Tokio | 460 | 395 | 60,76 % | 0,434 % |
| Hongkong | 471 | 394 | 64,72 % | 0,457 % |
| London | 484 | 422 | 57,82 % | 0,392 % |
| New York | 479 | 417 | 62,83 % | 0,724 % |

Diese Anteile sind keine Gewinnquoten. Die bestehenden Dynamik-Goldtrades mit Einstieg während der ersten Stunde waren in Hongkong in 12 von 12 überlappenden Fenstern netto positiv, in Tokio in 11, in London und New York jeweils in 9. Die erste Stunde ist noch kein eigenständig validiertes Einstiegssignal. Die Oberfläche liest die archivierten CSV-Dateien ohne zusätzliche Installation. Zur Neuerstellung mit installiertem exchange_calendars dient `python -m SnowLab.sessions`.
