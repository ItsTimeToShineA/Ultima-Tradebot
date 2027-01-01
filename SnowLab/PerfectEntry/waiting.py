"""Paired MT5 pilot with a fixed six-bar wait and no tuning on validation days."""
from . import engine as base
from SnowLab.V205 import mt5
import json

build_base=base.source

def build(path,name):
    src=build_base(path,"Dynamik")
    if name=="Wait6":
        f=src/"WickPattern"/mt5.EA
        text=f.read_text("utf-8-sig")
        marker="void OnTick()"
        helper=(base.HERE/"Waiting.mqh").read_text("utf8").replace("WAIT_BARS","6")
        text=mt5.replace_once(text,marker,helper+"\n"+marker)
        marker="            SecondEntry(sig,t);"
        f.write_text(mt5.replace_once(text,marker,"            WaitingRetest(sig,t);\n"+marker),"utf-8-sig")
    return src

def main():
    base.ROOT=mt5.ROOT/"Backtests"/"PerfectEntryWait6"
    base.source=build
    base.WINDOWS={"gold":("2022-03-01","2022-03-31",True),"portfolio":("2025-03-03","2025-03-28",False),
                  "freshA":("2022-07-01","2022-07-04",True),"freshB":("2022-07-06","2022-07-06",True)}
    rows=[]
    for w in base.WINDOWS:
        for n in ("Dynamik","Wait6"):
            print(w,n,flush=True)
            row=base.run(w,n)
            archive=next((base.ROOT/w/n).glob("*/"+row["archive"]))
            from collections import Counter
            events=list(base.desk.audit(archive,"events"))
            origins={(e["minute"],e["signal_side"]):e["details"] for e in events if e["stage"]=="PE_NEW"}
            row["confirmed"]=dict(Counter(origins.values()))
            row["matched_fills"]=sum(e["stage"]=="FILL" and e["module"]=="10" and (e["minute"],e["signal_side"]) in origins for e in events)
            rows.append(row)
            (base.HERE/"waiting.json").write_text(json.dumps(rows,indent=2),"utf8")

if __name__=="__main__":main()
