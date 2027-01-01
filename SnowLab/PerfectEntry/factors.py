"""Screen on May/June fills. Confirm selected rules with independent MT5 reruns."""
from . import quality, split
from .engine import HERE
from SnowLab import desk
from SnowLab.V205 import mt5
import json

ROOT="SweepFactors"
BITS=("Impuls","Tiefe","Kerze","Trend","Platz")
def label(mask):
    return "+".join(b for i,b in enumerate(BITS) if mask & (1<<i))

def build(path,name):
    src=split.build(path,"Dynamik" if name=="Dynamik" else "Sweep-6")
    f=src/"WickPattern"/mt5.EA
    code=f.read_text("utf-8-sig")
    if name!="Dynamik":
        mask=int(name[1:])
        factors=quality.QUALITY
        for bit in (1,2,4,8,16):
            factors=factors.replace("score++;",f"score|={bit};",1)
        factors=mt5.replace_once(factors,"if(score<3)",f"if((score & {mask})!={mask})")
        line="               MakeSignal(sig[10],10,d,d*sl,0,2,180,t);"
        code=mt5.replace_once(code,line,factors+line)
    marker="   if(!Demo()||!allowed||!owned)return;"
    code=mt5.replace_once(code,marker,marker+"\n   if(TimeCurrent()>=D'2022.07.07 12:59' && TimeCurrent()<D'2022.07.08 00:00'){TesterStop();return;}")
    f.write_text(code,"utf-8-sig")
    return src

def screen():
    split.main(quality.WINDOWS,["F0"],build,ROOT,"screen.json")

if __name__=="__main__":screen()
