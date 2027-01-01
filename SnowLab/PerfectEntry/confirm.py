from .factors import ROOT,build,label,split,quality,desk,mt5,HERE,json
from statistics import mean

def fills(row):
    path=next((mt5.ROOT/"Backtests"/ROOT/row["window"]/row["variant"]).glob("*/"+row["archive"]))
    _,trades,_,_,_=desk.load(path)
    pnl={t["id"]:t["net"] for t in trades}
    scores={}
    signals={}
    result=[]
    for e in desk.audit(path,"events"):
        if e["module"]!="10":continue
        key=e["minute"],e["signal_side"]
        if e["stage"]=="PE_SCORE":scores[key]=int(e["details"])
        if e["stage"]=="PE_NEW":signals[key]=scores[key]
        if e["stage"]=="FILL" and key in signals:
            cash=pnl[e["details"]]
            result.append((signals.pop(key),cash/float(e["planned_risk_cash"]),cash))
    assert len(result)==row["retests"]["n"]
    return result

def ranking():
    rows=json.loads((HERE/"screen.json").read_text())
    assert len(rows)==2
    samples=[fills(row) for row in rows]
    results=[]
    for mask in range(32):
        monthly=[[r for m,r,c in group if m&mask==mask] for group in samples]
        both=sum(monthly,[])
        results.append(dict(id=mask,label=label(mask) or "Sweep pur",counts=list(map(len,monthly)),
            score=min(map(sum,monthly)),total=sum(both),**split.metrics(both)))
    winners=[]
    for single in (True,False):
        eligible=[r for r in results if r["id"] and (r["id"].bit_count()==1)==single and min(r["counts"])>=3]
        winners.append(max(eligible,key=lambda r:(r["score"],r["total"],r["n"],-r["id"]))["id"])
        for metric in ("win","crv"):
            top=max(r[metric] for r in eligible)
            winners.extend(r["id"] for r in eligible if r[metric]==top)
    return results,list(dict.fromkeys(winners))

if __name__=="__main__":
    results,winners=ranking()
    (HERE/"selection.json").write_text(json.dumps(dict(results=results,winners=winners),indent=2),"utf8")
    windows={"july":("2025-07-01","2025-07-31",False),"morning":("2022-07-07","2022-07-07",True)}
    split.main(windows,["Dynamik","F0",*[f"F{i}" for i in winners]],build,ROOT,"confirm.json")
