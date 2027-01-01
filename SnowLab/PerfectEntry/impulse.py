"""Perfect Entry V2. Frozen masks, tester only. No changes to exits."""
from . import split
from .engine import HERE
from SnowLab.V205 import mt5

names=["Dynamik","Liquiditaet"]+[f"V2-{i:02}" for i in range(32)]
dev={"mai":("2025-05-01","2025-05-30",False)}
check={"okt":("2024-10-01","2024-10-31",True)}
gap={"rest":("2026-12-21","2026-12-22",False)}

def build(path,name):
    src=split.original(path,"Dynamik")
    file=src/"WickPattern"/mt5.EA
    code=file.read_text("utf-8-sig")
    rep=mt5.replace_once
    marker="   if(!Demo()||!allowed||!owned)return;"
    code=rep(code,marker,marker+"""
   if(TimeCurrent()>=D'2026.12.21 04:05'){TesterStop();return;}
   if(TimeCurrent()>=D'2026.12.21 00:00' && TimeCurrent()<D'2026.12.21 04:02')return;""")
    if name!="Dynamik":
        helper=(HERE/"Liquidity.mqh").read_text("utf8")
        if name.startswith("V2-"):
            mask=int(name[3:])
            helper=rep(helper,"static int sideTrend[2];","""static int sideTrend[2];
   static datetime touch[2];
   static double ceiling[2];
   static bool wick[2];""")
            helper=rep(helper,"if(reset){","if(reset){ArrayInitialize(touch,0);")
            helper=rep(helper,"if(sweep[j]>0)",(HERE/"Impulse.mqh").read_text("utf8").replace("MASK_VALUE",str(mask))+"\n      if(sweep[j]>0)")
            start=helper.index("            double am=")
            stop=helper.index("            sweep[j]=0;",start)
            helper=helper[:start]+"""            touch[j]=t;ceiling[j]=g1.H(d);
            wick[j]=(g1.O(d)-low>=.3*(g1.H(d)-low));
"""+helper[stop:]
        code=rep(code,"void OnTick()",helper+"\nvoid OnTick()")
        point="            SecondEntry(sig,t);"
        code=rep(code,point,"            LiquidityEntry(sig,t);\n"+point)
    file.write_text(code,"utf-8-sig")
    return src

def run(w,variants,key):
    split.main(w,variants,build,"PerfectImpulse","impulse_"+key+".json")

if __name__=="__main__":
    run(dev,names,"dev")
