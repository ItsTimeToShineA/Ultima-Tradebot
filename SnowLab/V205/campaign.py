"""Resumable native MT5 campaign; no live orders or automatic release.

Each result is obtained through verified_run, including already cached results.
Do not accept a report file itself as proof that a test passed.
"""
import html
import json
import os
from pathlib import Path
import tempfile
from .mt5 import WINDOWS,DEFAULT,verified_run,controls_match

CONTROL=("Dynamik","Beobachten")
CAMPAIGN_WINDOWS=("01","N")
CAMPAIGN_PROFILES=DEFAULT

def atomic_write(path,content):
    path.parent.mkdir(parents=True,exist_ok=True)
    with tempfile.NamedTemporaryFile(mode="w",encoding="utf-8",dir=path.parent,delete=False) as f:
        f.write(content);temp=Path(f.name)
    try:
        temp.replace(path)
    finally:
        if temp.exists():
            temp.unlink()

def report(data):
    def row(vals,tag="td"):
        return "<tr>"+"".join(f"<{tag}>{html.escape(str(v))}</{tag}>" for v in vals)+"</tr>"
    status={"running":"Läuft / unterbrochen","complete":"Vollständig verifiziert","blocked":"Kontrollabweichung","failed":"Fehler"}
    parts=['<!doctype html><html lang="de"><meta charset="utf-8"><title>Ultima · MT5-Serientest</title>',
           '<style>body{background:#09121f;color:#eff4fc;font:16px system-ui;margin:32px auto;max-width:1280px;padding:0 20px}h1,h2{color:#48dfba}table{border-collapse:collapse;width:100%;margin:16px 0 30px;background:#101f31}th,td{text-align:right;padding:8px;border-bottom:1px solid #223750}th:first-child,td:first-child{text-align:left}th{color:#a2b3c9}.note{color:#f6c56a}</style>',
           '<h1>ULTIMA · MT5-Serientest</h1>',
           f'<p class="note">{html.escape(status[data["status"]])} · {len(data["results"])} von {len(data["windows"])*len(data["profiles"])} geprüften Läufen.</p>',
           '<p>Januar–Dezember 2025 und Januar–November 2026 beginnen getrennt mit 1.500 EUR, leerem Lernstand und Hebel 1:20. Der optionale Langlauf überschneidet beide Perioden und führt den Lernstand weiter. Keine unabhängigen Entwicklungsdaten, keine Live-Freigabe. Frühere verifizierte Archive werden nur bei identischem Fingerabdruck erneut geprüft und verwendet.</p>']
    if data.get("error"):
        parts.append('<p class="note">'+html.escape(data["error"])+'</p>')
    if data.get("review") and data["status"]=="complete":
        parts.append('<p><a style="color:#48dfba" href="review.html">Kosten, Monatswerte und Modulbeiträge im Detail</a></p>')
    for window in data["windows"]:
        a,b=WINDOWS[window]
        parts.extend([f'<h2>{a} bis {b}</h2>',f'<p>Kontrolllauf: {html.escape(data["controls"].get(window,"Ausstehend"))}</p>','<table>',
                      row(["Profil","Rendite %","Equity-DD %","Netto EUR","Trades","PF","Lernpaare","Slot abgelehnt","Gold-Maximum"],"th")])
        by_profile={x["profile"]:x for x in data["results"] if x["window"]==window}
        for name in data["profiles"]:
            x=by_profile.get(name)
            if x is None:
                parts.append(row([name,"Ausstehend","—","—","—","—","—","—","—"]))
                continue
            l=x["learning"]
            parts.append(row([name,x["return_pct"],round(x["equity_dd_pct"],4),x["net_eur"],x["trades"],round(x["profit_factor"],4),
                             l.get("learned",0),l.get("slot_denied",0),l.get("gold_peak","—")]))
        parts.append("</table>")
    parts.append('<p>Keine gemeinsame Rendite aus getrennt gestarteten Konten. Ein nicht bestandener Kontrolllauf blockiert die folgenden Vergleiche. Bei Fehlern bleiben bereits verifizierte Resultate erhalten; nach Korrektur den Serientest erneut starten.</p></html>')
    return "\n".join(parts)

def save(output,data):
    target=output/"campaign"
    atomic_write(target/"comparison.json",json.dumps(data,indent=2,ensure_ascii=False,allow_nan=False))
    atomic_write(target/"comparison.html",report(data))

def run(output,windows=CAMPAIGN_WINDOWS,profiles=CAMPAIGN_PROFILES,runner=verified_run, *, reviewer=None):
    windows=tuple(windows);profiles=tuple(profiles)
    if not windows or len(set(windows))!=len(windows) or any(w not in WINDOWS for w in windows):
        raise ValueError("Invalid campaign windows")
    if profiles[:2]!=CONTROL or len(set(profiles))!=len(profiles):
        raise ValueError("Control runs must come first")
    data=dict(status="running",windows=list(windows),profiles=list(profiles),controls={},results=[])
    save(output,data)
    try:
        for window in windows:
            controls={}
            for name in profiles:
                print("CAMPAIGN",window,name,flush=True)
                result=runner(name,window,output)
                if result["profile"]!=name or result["window"]!=window:
                    raise ValueError("Abweichende Profil- oder Fensterkennung")
                data["results"].append(result)
                if name in CONTROL:
                    controls[name]=result
                    if len(controls)==2:
                        ok=controls_match(controls[CONTROL[0]],controls[CONTROL[1]])
                        data["controls"][window]="Bestanden" if ok else "Nicht bestanden"
                        if not ok:
                            data.update(status="blocked",error=f"{window}: Beobachten reproduziert Dynamik nicht. Keine Freigabe weiterer Läufe.")
                            save(output,data)
                            return data
                save(output,data)
        data["status"]="complete"
        if reviewer is not None:
            reviewer(output,data)
            data["review"]=True
        save(output,data)
        return data
    except Exception as exc:
        data.update(status="failed",error=f"{type(exc).__name__}: {exc}")
        save(output,data)
        raise

def main():
    import argparse
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--output",type=Path,default=Path(__file__).resolve().parents[2]/"Backtests"/"V205"/"MT5")
    p.add_argument("--continuous",action="store_true",help="Include the longer continuous run as well")
    args=p.parse_args()
    if os.name!="nt":
        p.error("MT5/MetaEditor für Windows erforderlich.")
    from .native_review import publish
    result=run(args.output,reviewer=publish,windows=(*CAMPAIGN_WINDOWS,"L") if args.continuous else CAMPAIGN_WINDOWS)
    if result["status"]!="complete":
        raise SystemExit(2)

if __name__=="__main__":
    main()
