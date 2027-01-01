"""V2-00 control, then gate only the supplemental retests."""
from .phase import windows,split,HERE,mt5
from . import impulse

extra=["V2-Warten","V3-Retest"]

def build(path,name):
    src=impulse.build(path,"V2-00")
    file=src/"WickPattern"/mt5.EA
    code=file.read_text("utf-8-sig")
    point="            MakeSignal(sig[10],10,d,d*sl,0,2,180,t);"
    block=(HERE/"Phase.mqh").read_text("utf8").replace("V3_INDEX","8" if name==extra[1] else "0")
    block=block.replace("if(k==10)","").replace("t,k,d","t,10,d").replace("return;","continue;")
    file.write_text(mt5.replace_once(code,point,block+"\n"+point),"utf-8-sig")
    return src

if __name__=="__main__":
    split.main(windows,extra,build,"PerfectPhase","phase_extra.json")
