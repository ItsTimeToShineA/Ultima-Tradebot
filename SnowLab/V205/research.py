"""Autonomous offline learning replay and report. Never sends orders."""
import argparse
from collections import defaultdict
import heapq
import html
import json
from pathlib import Path
import tempfile
import time
from .archive import load, stamp, ROOT, CUTOFF
from .memory import Memory
from .shadow import load_pairs, simulate

PROFILES = ("Dynamik", "Modul", "Richtung", "Kontext", "Marktposition")
MIN_HISTORY = 30
PRIOR = 30
STRESS = .02

def predictions(rows):
    """Update only with outcomes strictly before the next decision.
    Each challenger sees the same archived fills, including its rejected ones.
    No tuning or selection on 2026 results.
    """
    hist = defaultdict(lambda: [0, 0., 0])
    pending = []
    for x in sorted(rows, key=lambda x: (x.entry, x.uid)):
        while pending and pending[0][0] < x.entry:
            _, _, old = heapq.heappop(pending)
            for k in keys(old):
                if k is None:
                    continue
                a = hist[k]
                a[0] += 1
                a[1] += old.r
                a[2] += old.r > 0
        result = {}
        for profile, k in zip(PROFILES[1:], keys(x)):
            parent = {"Modul":None,"Richtung":"Modul","Kontext":"Richtung","Marktposition":"Richtung"}[profile]
            base = result.get(parent,dict(expected_r=0.,win_probability=.5))
            n,total,wins = hist[k] if k is not None else (0,0.,0)
            mean = (total + PRIOR*base["expected_r"])/(n+PRIOR)
            prob = (wins + PRIOR*base["win_probability"])/(n+PRIOR)
            result[profile] = dict(samples=n, expected_r=mean, win_probability=prob,
                                   keep=n < MIN_HISTORY or mean > 0)
        yield x, result
        heapq.heappush(pending, (x.exit, x.uid, x))

def keys(x):
    market = None
    if x.market is not None:
        m15,h1,eff=x.market
        market=(*x.group,"market",min(2,int(m15*3)),min(2,int(h1*3)),int(eff>=.35))
    return [(x.symbol, x.module), x.group, x.context, market]

def stats(rows):
    # Drawdown is an additive closed-position R measure, not equity drawdown.
    values = [x.r for x in sorted(rows, key=lambda x:(x.exit, x.uid))]
    total = peak = dd = 0.
    for r in values:
        total += r
        peak = max(peak, total)
        dd = max(dd, peak-total)
    gains, losses = sum(max(v,0) for v in values), sum(max(-v,0) for v in values)
    return dict(trades=len(values), net_r=round(total,4),
                win_rate=round(100*sum(v>0 for v in values)/len(values),2) if values else None,
                pf=round(gains/losses,4) if losses else None, dd_r=round(dd,4),
                stress_r=round(total-STRESS*len(values),4))

def evaluate(rows):
    splits = {name:{p:[] for p in PROFILES} for name in ("2025","2026")}
    decisions = []
    for x, pred in predictions(rows):
        year = "2025" if x.entry < CUTOFF else "2026"
        splits[year]["Dynamik"].append(x)
        for p, d in pred.items():
            if d["keep"]:
                splits[year][p].append(x)
        decisions.append(dict(id=x.uid, entry=stamp(x.entry), exit=stamp(x.exit),
                              module=x.module, side=x.side, market=x.market, net_r=x.r, **pred))
    out = {}
    for year, variants in splits.items():
        months = sorted({stamp(x.entry)[:7] for x in variants["Dynamik"]})
        out[year] = {}
        for p,xs in variants.items():
            kept={y.uid for y in xs}
            out[year][p] = dict(**stats(xs),
                excluded=stats([x for x in variants["Dynamik"] if x.uid not in kept]),
                monthly={m:stats([x for x in xs if stamp(x.entry)[:7]==m]) for m in months})
    return out, decisions

def audit(rows):
    groups = defaultdict(list)
    for x in rows:
        groups[x.group].append(x)
    out = []
    for (symbol,module,side), xs in sorted(groups.items()):
        known = [x for x in xs if x.mfe is not None]
        out.append(dict(symbol=symbol,module=module,side=side,**stats(xs),
                        known_paths=len(known),
                        lost_after_1r=sum(x.r<=0 and x.mfe>=1 for x in known),
                        lost_without_half_r=sum(x.r<=0 and x.mfe<.5 for x in known),
                        winner_gave_back_1r=sum(x.r>0 and x.mfe>=1 and x.gross_exit is not None and x.mfe-x.gross_exit>=1 for x in known)))
    return out

def write_memory(rows, dest):
    # Rebuild the derived journal from source archives on each successful run.
    with tempfile.TemporaryDirectory(dir=dest.parent) as tmp:
        path = Path(tmp)/"experience.sqlite"
        mem = Memory(path)
        try:
            for x in rows:
                mem.observe(x.uid,stamp(x.entry),x.module,x.side,1,
                            json.dumps(dict(symbol=x.symbol,reward=x.reward,friction=x.friction,market=x.market)))
                mem.resolve(x.uid,stamp(max(x.exit,x.entry+1)),x.r,x.mfe,x.mae)
        finally:
            mem.close()
        path.replace(dest)

def report(data):
    def table(headers, rows):
        def cell(x):
            return html.escape("–" if x is None else str(x))
        return "<table><thead><tr>"+"".join(f"<th>{cell(h)}</th>" for h in headers)+"</tr></thead><tbody>"+ "".join(
            "<tr>"+"".join(f"<td>{cell(v)}</td>" for v in row)+"</tr>" for row in rows)+"</tbody></table>"
    parts = ['<!doctype html><html lang="de"><meta charset="utf-8"><title>Ultima V205 – Lernlabor</title>',
             '<style>body{background:#09121f;color:#eff4fc;font:16px system-ui;margin:32px auto;max-width:1180px;padding:0 20px}h1,h2{color:#48dfba}table{border-collapse:collapse;width:100%;margin:16px 0 30px;background:#101f31}th,td{text-align:right;padding:10px;border-bottom:1px solid #223750}th:first-child,td:first-child{text-align:left}th{color:#a2b3c9}p{line-height:1.55}.note{color:#f6c56a}</style>',
             '<h1>ULTIMA · V205 Lernlabor</h1>',
             '<p class="note">Historischer Signalvergleich. Kein neuer MT5-Portfoliotest, keine Live-Freigabe. 2026 ist bereits bekannte Entwicklungszeit.</p>',
             '<p>Marktposition: '+str(data['market_coverage'])+' Trades mit vollständigen M15- und H1-Fenstern. Die übrigen werden von dieser Variante nicht gesperrt.</p>',
             '<p>Jeder Lernstand nutzt nur vorher abgeschlossene Trades. 2025 und 2026 werden ohne doppelte Handelsmonate verbunden. Die Konten hatten unterschiedliche Startzeitpunkte. R ist das geplante Geldrisiko.</p>']
    for year, variants in data["results"].items():
        parts += [f"<h2>{year} · {'Lernphase' if year=='2025' else 'chronologische Prüfung'}</h2>",
                  table(["Variante","Trades","Netto R","Treffer %","PF","DD R","Stress R","Ausgefiltert","Ausgefiltert R"],
                        [[p,x["trades"],x["net_r"],x["win_rate"],x["pf"],x["dd_r"],x["stress_r"],x["excluded"]["trades"],x["excluded"]["net_r"]] for p,x in variants.items()])]
    parts += ['<h2>Monatliche Ergebnisse in R · 2026</h2>',
              table(["Monat",*PROFILES],[[m,*[data["results"]["2026"][p]["monthly"][m]["net_r"] for p in PROFILES]]
                   for m in data["results"]["2026"]["Dynamik"]["monthly"]]),
               '<h2>Simulierte verpasste Chancen und Gegenrichtung</h2>',
              '<p>Separate Paar-Simulation aus dem vorhandenen MT5-Archiv. Unmatched bedeutet kein Fill mit derselben Signalminute, Modul und Richtung. Die simulierten R-Werte sind nicht die gebuchten Netto-R der echten Positionen; Kosten, Slot-Belegung und Margin können abweichen.</p>',
              table(["Jahr","Paare","Original R","Lernvariante R","Original","Gegenseite","Pause","Ohne passenden Fill","Davon Original positiv","Ohne Fill Original R"],
                    [[year,*[x[k] for k in ("pairs","original_r","challenger_r","original","opposite","pause","unmatched","unmatched_original_positive","unmatched_original_r")]] for year,x in data["shadow"].items()]),
              '<h2>Fehlersuche nach Modul und Richtung</h2>',
              '<p>Die Bewegungsschätzungen beruhen auf BID-Kerzen. Die Auffälligkeiten sind Hypothesen über Einstiege und Ausstiege. Ein Verlust kann eine korrekte Entscheidung sein. Unbekannte Pfade werden nicht bewertet.</p>',
              table(["Markt","Modul","Richtung","Trades","Netto R","Pfade bekannt","Verlust nach +1R","Verlust ohne +0,5R","Gewinner mit Abgabe ≥1R"],
                    [[x[k] for k in ("symbol","module","side","trades","net_r","known_paths","lost_after_1r","lost_without_half_r","winner_gave_back_1r")] for x in data["audit"]]),
              '<p>Die Varianten verändern keine Handelsregeln. Es gibt keine automatische Auswahl für Live-Trading. Die Risiko- und Margin-Wechselwirkungen benötigen einen echten Portfoliotest.</p></html>']
    return "\n".join(parts)

def run(root, dest):
    rows = load(root)
    if not rows:
        raise ValueError("Empty archive")
    dest.mkdir(parents=True, exist_ok=True)
    results, decisions = evaluate(rows)
    data = dict(results=results, audit=audit(rows), shadow=simulate(load_pairs(root)), source="MT5 archived Dynamik; candidate-level replay",
                cutoff="2026-01-01", market_coverage=sum(x.market is not None for x in rows), profiles=list(PROFILES), min_history=MIN_HISTORY, prior=PRIOR)
    from . import pair_benchmark
    pairs=pair_benchmark.run(root)
    from . import meta,guard,diagnostics,capacity,resilience
    additional=[]
    if all((root/"Marktphasen"/"Dynamik"/k/"tag.txt").exists() for k in meta.WINDOWS):
        meta_data=meta.run(root)
        guard_data=guard.run(root)
        diagnostic_data=diagnostics.run(root)
        capacity_data=capacity.run(root)
        resilience_data=resilience.run(root)
        additional=[("resilience_results.json",json.dumps(resilience_data,separators=(",",":"),ensure_ascii=False,allow_nan=False)),
                    ("resilience_report.html",resilience.report(resilience_data)),
                    ("capacity_results.json",json.dumps(capacity_data,separators=(",",":"),ensure_ascii=False,allow_nan=False)),
                    ("capacity_report.html",capacity.report(capacity_data)),
                    ("diagnostics_results.json",json.dumps(diagnostic_data,separators=(",",":"),ensure_ascii=False,allow_nan=False)),
                    ("diagnostics_report.html",diagnostics.report(diagnostic_data)),
                    ("guard_results.json",json.dumps(guard_data,separators=(",",":"),ensure_ascii=False,allow_nan=False)),
                    ("guard_report.html",guard.report(guard_data)),
                    ("meta_results.json",json.dumps(meta_data,indent=2,ensure_ascii=False,allow_nan=False)),
                    ("meta_report.html",meta.report(meta_data))]
    write_memory(rows,dest/"experience.sqlite")
    if root.resolve()==ROOT.resolve():
        from .entries import train
        from .confirmation import run as compare_filters
        compare_filters(dest)
        train(rows,dest,"Historisches Dynamik-Archiv · 2025 und Januar bis November 2026. Fortlaufende Lerngeschichte, getrennte ursprüngliche Testkonten.")
    for name, text in (("results.json",json.dumps(data,indent=2,allow_nan=False)),
                       ("decisions.json",json.dumps(decisions,indent=2,allow_nan=False)),
                       ("pair_benchmark.json",json.dumps(pairs,indent=2,ensure_ascii=False,allow_nan=False)),
                       ("pair_benchmark.html",pair_benchmark.report(pairs)),
                       ("report.html",report(data)),*additional):
        with tempfile.NamedTemporaryFile(mode="w",encoding="utf-8",dir=dest,delete=False) as f:
            f.write(text)
        Path(f.name).replace(dest/name)
    return data

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--root",type=Path,default=ROOT)
    p.add_argument("--output",type=Path,default=ROOT.parent/"Backtests"/"V205")
    p.add_argument("--interval",type=int,default=0,help="Seconds between repeated archive replays; 0 executes once")
    a=p.parse_args()
    if a.interval and a.interval<60:
        p.error("Interval must be at least 60 seconds")
    while True:
        result=run(a.root,a.output)
        print(a.output/"report.html",flush=True)
        if not a.interval:
            break
        time.sleep(a.interval)

if __name__=="__main__":
    main()
