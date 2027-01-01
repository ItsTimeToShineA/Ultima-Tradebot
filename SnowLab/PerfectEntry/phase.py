"""Perfect Entry V3: entry vetoes on original K10 only."""
from . import split
from .engine import HERE
from SnowLab.V205 import mt5

windows={"mai":("2025-05-01","2025-05-30",False),
         "juli":("2025-07-01","2025-07-31",False),
         "sep":("2026-09-01","2026-09-30",False)}
variants=["Dynamik","Trendfolge","Kontra","Phase","Lage","Volatilitaet","Europa","USA","Adaptiv"]

def build(path,name):
    src=split.original(path,"Dynamik")
    file=src/"WickPattern"/mt5.EA
    code=file.read_text("utf-8-sig")
    marker='   AuditEvent(t,k,d,"SIGNAL","native",0,s.stop,0,0,0,0);'
    block=(HERE/"Phase.mqh").read_text("utf8").replace("V3_INDEX",str(variants.index(name)))
    file.write_text(mt5.replace_once(code,marker,marker+"\n"+block),"utf-8-sig")
    return src

if __name__=="__main__":
    split.main(windows,variants,build,"PerfectPhase","phase.json")
