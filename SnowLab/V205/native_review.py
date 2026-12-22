"""Cost and concentration diagnostics for completed, verified MT5 series only."""
from collections import Counter, defaultdict
from datetime import date
from decimal import Decimal, ROUND_HALF_UP
from html import escape
import json
from pathlib import Path

from SnowLab import desk, lab
from .campaign import CONTROL, atomic_write
from .mt5 import WINDOWS, PROFILES, controls_match, result_from_archive, verify_saved
from .verify_mt5 import verify_archive


def cents(x):
    return float(Decimal(str(x)).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP))


def months_between(start, end):
    d = date.fromisoformat(start)
    while d <= date.fromisoformat(end):
        yield d.strftime("%Y-%m")
        d = date(d.year + (d.month == 12), d.month % 12 + 1, 1)


def analyse_costs(record, trades, deals, stats):
    """Charge only the shortfall vs. the EA's round-trip budget, per position."""
    rates = {"GOLD.pro": Decimal(str(stats["gold_roundtrip_fee"])),
             "US100.pro": Decimal(str(stats["nas_roundtrip_fee"]))}
    if any(not x.is_finite() or x < 0 for x in rates.values()):
        raise ValueError("Ungültiger Gebührensatz")
    booked = defaultdict(Decimal)
    for d in deals:
        if d["position_id"] != "0":
            booked[d["position_id"]] -= Decimal(d["commission"]) + Decimal(d["fee"])
    if set(booked) != {t["id"] for t in trades} or len(booked) != len(trades):
        raise ValueError("Gebühren nicht eindeutig zuordenbar")
    monthly = {k: Decimal(str(record["monthly"].get(k, 0))) for k in months_between(record["start"], record["end"])}
    net = Decimal(str(record["net_eur"]))
    if set(record["monthly"]) - monthly.keys() or cents(sum(monthly.values())) != cents(net):
        raise ValueError("Monatssummen widersprechen dem Testergebnis")
    modules, counts = defaultdict(Decimal), Counter()
    costs = [Decimal(0), Decimal(0)]
    for t in trades:
        lots = Decimal(t["lots"])
        if not lots.is_finite() or lots <= 0 or t["symbol"] not in rates:
            raise ValueError("Unbekanntes Instrument oder Volumen")
        charge = booked[t["id"]]
        if not charge.is_finite():
            raise ValueError("Ungültige gebuchte Kosten")
        budget = rates[t["symbol"]] * lots
        paid = max(Decimal(0), charge)
        extra = max(Decimal(0), budget - paid)
        costs[0] += extra
        costs[1] += max(Decimal(0), 2 * budget - paid)
        # The 1x adjustment is allocated on exit. Original cash flows retain their booking dates.
        monthly[t["exit"][:7]] -= extra
        key = "K" + str(int(t["module"]))
        counts[key] += 1
        modules[key] += Decimal(str(t["net"])) - extra
    adjusted = net - costs[0]
    if not trades or cents(sum(modules.values())) != cents(adjusted):
        raise ValueError("Modulsummen widersprechen der Abrechnung")
    best = max(monthly, key=monthly.get)
    strongest = max(modules, key=modules.get)
    return dict(booked_fees=cents(sum(booked.values())), extra=cents(costs[0]),
                adjusted=cents(adjusted), double=cents(net-costs[1]),
                adjusted_pct=cents(100*adjusted/record["capital"]),
                positive=sum(cents(v)>0 for v in monthly.values()), months=len(monthly),
                best=best, without_best=cents(adjusted-monthly[best]),
                strongest=strongest, without_strongest=cents(adjusted-modules[strongest]),
                months_eur={k:cents(v) for k,v in monthly.items()},
                modules_eur={k:cents(v) for k,v in modules.items()}, counts=dict(counts),
                rates={k:float(v) for k,v in rates.items()})


def checked_series(data):
    if data["status"] != "complete" or tuple(data["profiles"][:2]) != CONTROL:
        raise ValueError("Serientest noch nicht vollständig geprüft")
    expected = [(w, p) for w in data["windows"] for p in data["profiles"]]
    if not expected or len(set(expected)) != len(expected) or expected != [
            (r["window"], r["profile"]) for r in data["results"]]:
        raise ValueError("Unvollständige oder doppelte Serie")
    for w in data["windows"]:
        rows = [r for r in data["results"] if r["window"] == w]
        if data["controls"].get(w) != "Bestanden" or not controls_match(*rows[:2]):
            raise ValueError("Kontrollabweichung")
    return data["results"]


def details(output, r):
    # Derive the archive path locally. Never follow absolute paths from a shared report.
    w, name = r["window"], r["profile"]
    digest = r["fingerprint"]
    if w not in WINDOWS or name not in PROFILES or len(digest)!=64 or any(c not in "0123456789abcdef" for c in digest):
        raise ValueError("Unbekannte Archivkennung")
    path = output / w / name / digest[:16]
    verify_saved(json.loads((path/"verified.json").read_text(encoding="utf-8")), r)
    learning = verify_archive(path, PROFILES[name])
    desk.load.cache_clear()
    stats, trades, months, paid, cash = desk.load(path)
    verify_saved(r, result_from_archive(name, w, digest, path, stats, trades, months, paid, cash,
                                         learning, lab.return_pct))
    result = {k:r[k] for k in ("window","profile","start","end","capital","leverage","net_eur",
                               "return_pct","equity_dd_pct","trades","profit_factor","learning")}
    result.update(analyse_costs(r, trades, desk.audit(path, "deals"), stats))
    result["missing_cross"] = int(stats["intermarket_missing_minutes"])
    result["no_model"] = sum(e["stage"]=="ML_NO_MODEL" for e in desk.audit(path, "events"))
    return result

def fmt(v):
    return f"{v:,.2f}".translate(str.maketrans(".,", ",."))


def amount(v):
    return f'<span class="{"gain" if v>0 else "loss" if v<0 else ""}">{fmt(v)}</span>'


def table(head, rows):
    return ('<div class="scroll"><table><thead><tr>' +
            ''.join(f'<th>{escape(title)}</th>' for title in head) +
            '</tr></thead><tbody>' +
            ''.join('<tr>'+''.join(f'<td>{cell}</td>' for cell in row)+'</tr>' for row in rows) +
            '</tbody></table></div>')


def render(rows):
    parts = ['''<!doctype html><html lang="de"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Ultima V205 · MT5-Auswertung</title>
<style>
*{box-sizing:border-box}body{background:#0b1521;color:#e2ebf5;font:15px/1.53 "Segoe UI",sans-serif;
margin:auto;max-width:1320px;padding:3vw}h1,h2,h3{line-height:1.2;color:#fff;margin:1.3em 0 .45em}
h1{font-size:clamp(26px,4vw,46px);margin-top:.25em;letter-spacing:-.03em}
h2{font-size:26px}p{color:#bdcada;max-width:105ch}strong,.gain,a{color:#6be0c1}.loss{color:#ff9797}
small{font-size:13px;font-weight:bold;letter-spacing:.13em;color:#6be0c1}
.scroll{overflow:auto;border:1px solid #293d51;border-radius:10px;margin:12px 0 22px}
table{width:100%;border-collapse:collapse;font-variant-numeric:tabular-nums;background:#101f30}
th,td{text-align:right;padding:10px 12px;white-space:nowrap}th{font-size:13px;color:#b9c9de;background:#182a3e}
td{border-top:1px solid #253649}td:first-child,th:first-child{text-align:left;position:sticky;left:0;background:#16273a}
tr:hover td{background:#20364c}details{margin:12px 0}summary{cursor:pointer;color:#a6d7fb;font-weight:600;padding:8px 0}
nav a{display:inline-block;margin-right:24px}section{border-top:1px solid #344454;margin-top:24px}
@media print{body{padding:0;font-size:9pt}body,td,th,td:first-child,th:first-child{background:white;color:black}
p,h1,h2,h3,strong,small,.gain,.loss{color:black}td,th{font-size:8pt;padding:4px}nav{display:none}.scroll{overflow:visible}}
</style></head><body><small>ULTIMA &nbsp; / &nbsp; V205 &nbsp; / &nbsp; STRATEGIETESTER</small>
<h1>Ertrag, Risiko und Kosten</h1>
<p>Historische MT5-Tests mit echten Ticks. Jeder Zeitraum startet mit 1.500 € und leerem Lernstand bei Hebel 1:20.
Die Ergebnisse der Zeiträume lassen sich nicht addieren. Die Daten waren bereits in der Entwicklung bekannt.
Keine Prognose und keine Freigabe für den Livehandel.</p>''']
    groups = {r["window"]: [] for r in rows}
    for r in rows:
        groups[r["window"]].append(r)
    parts.append('<nav>'+''.join(f'<a href="#{w}">{rs[0]["start"]} – {rs[0]["end"]}</a>' for w,rs in groups.items())+'</nav>')
    for w, rs in groups.items():
        ref = rs[0]
        rates = ref["rates"]
        if any(r["rates"] != rates for r in rs):
            raise ValueError("Unterschiedliche Gebührensätze im Vergleich")
        parts.append(f'<section id="{w}"><h2>{ref["start"]} bis {ref["end"]}</h2>'
                     '<p>Kontrolllauf bestanden. Dynamik und Beobachten liefern identische Trades, Monatsbeträge und Risikokennzahlen.</p>')
        parts.append(table(["Profil","MT5 netto €","Rendite","Equity-DD","Profitfaktor","Trades","Netto 1× €","Netto 2× €","Monate im Plus"],
            ([escape(r["profile"]),amount(r["net_eur"]),fmt(r["return_pct"])+" %",
              '<span class="'+("loss" if r["equity_dd_pct"]>=15 else "")+'">'+fmt(r["equity_dd_pct"])+' %</span>',
              fmt(r["profit_factor"]),r["trades"],amount(r["adjusted"]),amount(r["double"]),f'{r["positive"]}/{r["months"]}']
             for r in rs)))
        parts.append(f'<p>Die ersten fünf Kennzahlen stammen aus MT5. Rot markierte Equity-Rückgänge erreichen oder überschreiten 15 %. '
                     f'Die letzten drei Spalten verwenden eine separate Kostenrechnung. Der einfache Ansatz gilt je Lot für Ein- und Ausstieg zusammen. Er beträgt '
                     f'bei Gold {fmt(rates["GOLD.pro"])} € und bei US100 {fmt(rates["US100.pro"])} €. '
                     'Die Spalte 2× verdoppelt diese Ansätze. Positive Monate basieren auf dem einfachen Ansatz.</p>')
        parts.append('<h3>Wie stark hängt der Gewinn von einzelnen Beiträgen ab?</h3>')
        parts.append(table(["Profil","Gebucht¹ €","Ergänzt €","Rendite 1×","Bester Monat","Rest €","Stärkstes Modul","Rest €"],
            ([escape(r["profile"]),fmt(r["booked_fees"]),fmt(r["extra"]),fmt(r["adjusted_pct"])+" %",
              r["best"],amount(r["without_best"]),escape(desk.strategy(r["strongest"][1:])),amount(r["without_strongest"])]
             for r in rs)))
        parts.append('<p>¹ Gebuchte Kommissionen und Gebühren. Pro Position wird nur die fehlende Differenz zum Kostenansatz beim Ausstieg ergänzt. '
                     'Swaps verbleiben im MT5-Ergebnis. Beide Restbeträge ziehen jeweils einen Beitrag vom Ergebnis mit einfachem Kostenansatz ab. '
                     'Positionsgrößen, Folgeorders und Lernentscheidungen bleiben unverändert. Rundungsdifferenzen sind möglich.</p>')
        parts.append('<details><summary>Monatsbeiträge mit einfachem Kostenansatz in Euro</summary>')
        parts.append(table(["Profil"]+[m[2:].replace("-", "/") for m in ref["months_eur"]],
                     ([escape(r["profile"])]+[amount(v) for v in r["months_eur"].values()] for r in rs)))
        parts.append('</details><details><summary>Module mit einfachem Kostenansatz in Euro und Anzahl der Trades</summary>')
        parts.append(table(["Modul"]+[r["profile"] for r in rs],
            ([escape(desk.strategy(str(k)))]+[amount(r["modules_eur"][key])+f' · {r["counts"][key]}' if key in r["counts"] else "–"
                                             for r in rs] for k in range(13) for key in ["K"+str(k)])))
        parts.append('</details><details><summary>Lernentscheidungen und Datenabdeckung</summary>')
        parts.append(table(["Profil","Lernpaare","Pausen","Slot gesperrt","Gold max.","K9 ohne Modell","Fehlende Querdaten (Min.)"],
            ([escape(r["profile"])]+[r["learning"].get(k,"–") for k in ("learned","pause","slot_denied","gold_peak")]+
             [r["no_model"],r["missing_cross"]] for r in rs)))
        parts.append('<p>Gesperrte Zusatzpositionen zählen bereits zu den Pausen. Ein Strich steht für einen nicht ausgewiesenen Wert. '
                     'Das separate K9-Modell beginnt im Januar 2026. Fehlende Querdaten zählen Minuten mit nicht frischen Referenzkursen '
                     'im Strategiefilter. Sie sind getrennt von der MT5-Tickqualität zu beurteilen.</p></details></section>')
    parts.append('</body></html>')
    return "\n".join(parts)


def publish(output, data):
    from .entries import train_pass
    rows = []
    for r in checked_series(data):
        rows.append(details(output,r))
        train_pass(output,r)
    html = render(rows)
    folder = output / "campaign"
    atomic_write(folder/"review.json", json.dumps(rows, indent=2, allow_nan=False, ensure_ascii=False))
    atomic_write(folder/"review.html", html)
    return rows
