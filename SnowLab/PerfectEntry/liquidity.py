"""Frozen liquidity, sweep, break, retest pilot."""
from . import split
from .engine import HERE
from SnowLab.V205 import mt5

WINDOWS={"may":("2025-05-01","2025-05-30",False),
         "july":("2025-07-01","2025-07-31",False),
         "fall":("2026-09-01","2026-09-30",False),
         "fresh":("2026-12-21","2026-12-21",False)}

def build(path,name):
    src=split.original(path,"Dynamik")
    file=src/"WickPattern"/mt5.EA
    code=file.read_text("utf-8-sig")
    marker="   if(!Demo()||!allowed||!owned)return;"
    code=mt5.replace_once(code,marker,marker+"\n   if(TimeCurrent()>=D'2026.12.21 00:00' && TimeCurrent()<D'2026.12.21 04:05')return;")
    if name=="Liquiditaet":
        helper=(HERE/"Liquidity.mqh").read_text("utf8")
        code=mt5.replace_once(code,"void OnTick()",helper+"\nvoid OnTick()")
        point="            SecondEntry(sig,t);"
        code=mt5.replace_once(code,point,"            LiquidityEntry(sig,t);\n"+point)
    elif name!="Dynamik":
        raise ValueError(name)
    file.write_text(code,"utf-8-sig")
    return src

if __name__=="__main__":
    split.main(WINDOWS,["Dynamik","Liquiditaet"],build,"PerfectLiquidity","liquidity.json")
