"""Paired MT5 tests of the fixed K5/K10 wick rule with a separate 2022 window."""
import json

from SnowLab import desk, lab, ticks
from . import regime, wick_bars, wick_diagnostics, wick_forward, wick_phase
from .campaign import atomic_write
from .native_review import amount, fmt, table
from .verify_mt5 import verify_archive


HOLDOUT = "GoldQ422"
WINDOWS = {
    "Gold2024": regime.DATES["Gold2024"],
    HOLDOUT: ("2022-10-03", "2022-12-30"),
    "GoldH122": ("2022-01-03", "2022-06-30"),
    "01": regime.DATES["01"],
    "N": regime.DATES["N"],
}
MODES = {"continuation": "In Signalrichtung", "range": "Seitwärts",
         "countertrend": "Gegen Signalrichtung", "unavailable": "Datenlücke"}


def review(path, config, name, window):
    start, end = WINDOWS[window]
    stats = ticks.analyse.analyse(path, dict(start=start, end=end, capital="1500"), **config)
    desk.load.cache_clear()
    _, trades, _, deposit, balance = desk.load(path)
    learning = verify_archive(path, 13)
    proposals, _ = regime.check_guard(desk.audit(path, "events"), desk.audit(path, "deals"))
    if (deposit != 1500 or not trades or proposals != learning.get("pause", 0)
            or any(stats[key] for key in ("entry_locks", "quote_gaps",
                                          "postfill_unknown_or_breach", "monthly_payments"))):
        raise ValueError(f"Unvollständige Abrechnung oder abweichende Lernentscheidung in {path}")
    modules = {}
    for key in ("5", "10"):
        selected = [t["net"] for t in trades if t["module"] == key]
        modules["K" + key] = {"trades": len(selected), "net": round(sum(selected), 2)}
    return dict(name=name, window=window, start=start, end=end, modules=modules,
                currency="USD" if config.get("gold_usd") else "EUR", trades=len(trades),
                net=float(balance-deposit), pct=float(lab.return_pct(balance-deposit, deposit)),
                dd=stats["equity_dd_pct"], pf=stats["profit_factor"], archive=path.name)


def render(rows):
    page = """<!doctype html><html lang="de"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1"><title>Ultima · K5/K10</title>
<style>body{background:#0b1521;color:#e3edf8;font:16px/1.5 system-ui;max-width:1180px;margin:3vw auto;padding:0 20px}
h1,h2,.gain{color:#65dfbd}.loss{color:#ffa8a8}p{max-width:95ch}.scroll{overflow:auto}
table{width:100%;border-collapse:collapse;font-variant-numeric:tabular-nums}th,td{text-align:right;padding:.45rem;white-space:nowrap;border-bottom:1px solid #26415b}th:first-child,td:first-child{text-align:left}
summary{cursor:pointer;margin:1em 0;color:#9aceed}</style></head><body><h1>K5 und K10 · Wick-Einstiege</h1>
<p>Je Vergleich starten beide Varianten mit 1.500 Kontoeinheiten, Hebel 1:20 und leerem Lernstand. MT5 verwendet echte Broker-Ticks. Im Goldprofil fehlen die Fremdsignale des EUR-Portfolios. K5 sucht Long-Umkehrsignale, K10 gescheiterte Ausbrüche an H1-Kursmarken.</p>
<p>Die neue Regel bewertet die vier M15-Schlusskursänderungen vor dem dreißigminütigen Setup. Ab einer gerichteten Bewegung von 0,35 relativ zum insgesamt zurückgelegten Kursweg gilt die Richtung als Trend. Sechs danach abgeschlossene M5-Kerzen liefern die Dochte. In Trendrichtung darf der Gegendocht der Bestätigungskerze höchstens ein Drittel ausmachen. Seitwärts braucht es einen stützenden Docht von mindestens einem Drittel im äußeren Viertel der früheren Spanne. Gegen den Trend muss der Schlusskurs zudem die Mitte zurückerobern. Bei Datenlücken und Wiedereinstiegen gilt das bisherige Verhalten.</p>
<h2>Ergebnisse je Konto</h2><p>WickPhase stand vor dem Test im vierten Quartal 2022 fest. Die Zeiträume 2024 bis 2026 waren bereits im Projekt ausgewertet worden. Jeder Zeitraum ist ein eigener Test.</p>"""
    page += """<p>WickDruck kombiniert die gerichtete M15-Bewegung mit dem mittleren Dochtüberhang der sechs abgeschlossenen M5-Kerzen. In jeder Kerze wird der Gegendocht vom stützenden Docht abgezogen und durch die gesamte Spanne geteilt. Beide Komponenten zählen je zur Hälfte. Die drei Phasen verwenden dieselben Grenzen bei ±0,35. Das erste Halbjahr 2022 war der neue Prüfzeitraum für diese zusätzliche Regel.</p>"""
    page += table(["Zeitraum", "Profil", "Konto", "Netto", "Rendite %", "Equity-DD %", "PF", "Trades",
                   "K5 netto (Trades)", "K10 netto (Trades)"],
                  [(r["start"]+" – "+r["end"], r["name"], r["currency"], amount(r["net"]),
                    amount(r["pct"]), fmt(r["dd"]), fmt(r["pf"]), r["trades"],
                    *[f'{amount(m["net"])} ({m["trades"]})' for m in r["modules"].values()]) for r in rows])
    page += """<h2>Welche Signale ließ der Filter durch?</h2>
<p>Die Schattenbeobachtung misst das Ergebnis in Einheiten des ursprünglichen Risikos (R). Ihr Mittelwert umfasst eindeutig zugeordnete, vollständig abgeschlossene Signalpaare. Eine Freigabe durch den Wick-Filter kann noch an einer späteren Orderprüfung scheitern.</p>
<p>Für die nachträgliche Phasenprüfung zählen sechs vollständige M5-Kerzen ab der ersten Kerzeneröffnung nach der Entscheidung. Eine gerichtete Schlusskursbewegung mit Effizienz ab 0,35 zählt als Bewegung in Signalrichtung, ab 0,35 in Gegenrichtung als Gegenbewegung. Der Bereich dazwischen zählt als seitwärts. Der Vergleich mit der häufigsten Folgephase nutzt dieselben auswertbaren Signale. Überlappende Fenster können dieselbe Preisbewegung enthalten.</p>"""
    for r in rows:
        if "shadow" not in r:
            continue
        shadow, forward = r["shadow"], r["forward"]
        outcomes = {(g["module"], g["mode"], g["allow"]): g for g in forward["rows"]}
        page += f'<details open><summary>{r["start"]} – {r["end"]} · {r["currency"]} · {r["name"]}</summary>'
        page += f'<p>{shadow["decisions"]} Prüfungen, {shadow["allowed"]} Freigaben, {shadow["skipped"]} Pausen. '
        page += f'Von {forward["evaluated"]} auswertbaren Phasen stimmten {forward["correct"]} mit diesem Folgefenster überein. '
        page += f'Die häufigste Folgephase allein traf {forward["majority_correct"]} davon.</p>'
        values = []
        for g in shadow["groups"]:
            outcome = outcomes.get((g["module"], g["mode"], g["allow"]), {})
            counts = [outcome.get(k, 0) for k in ("continuation", "range", "countertrend")]
            values.append((g["module"], MODES[g["mode"]], "frei" if g["allow"] else "pausiert",
                           g["decisions"], g["matched"], fmt(g["mean_r"]) if g["matched"] else "–", *counts))
        page += table(["Modul", "Phase vor Einstieg", "Filter", "Signale", "Schattenpaare", "Ø R",
                       "Danach in Richtung", "Danach seitwärts", "Danach entgegen"], values)+"</details>"
    return page + "</body></html>"


def run(root=regime.ROOT):
    rows = []
    for window in WINDOWS:
        for name, builder in ((regime.NAME, regime.build), (wick_phase.NAME, wick_phase.build),
                              ("WickDruck", wick_phase.build)):
            path, cfg = regime.collect(root, name, window, builder=builder, dates=WINDOWS)
            result = review(path, cfg, name, window)
            if name != regime.NAME:
                bars = wick_bars.ensure_holdout_bars(root, window) if window in (HOLDOUT, "GoldH122") else None
                result["shadow"] = wick_diagnostics.summarize(path)
                result["forward"] = wick_forward.evaluate(path, bars)
                if sum(g["decisions"] for g in result["shadow"]["groups"]) != result["shadow"]["decisions"]:
                    raise ValueError("Anzahl der Wick-Entscheidungen weicht ab")
            rows.append(result)
    directory = root / "WickStudy"
    atomic_write(directory/"results.json", json.dumps(rows, indent=2, allow_nan=False))
    atomic_write(directory/"report.html", render(rows))
    return rows


if __name__ == "__main__":
    run()
