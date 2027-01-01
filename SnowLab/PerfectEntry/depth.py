"""Fixed factorial experiment. M1 observations are audit-only."""
from .liquidity import build as parent, split, mt5, WINDOWS
names=["Dynamik","Liquiditaet","Tiefer","Spaeter","Beides"]
windows={k:WINDOWS[k] for k in ("may","fall","july")}
# Legacy folder name only. V206 has already tested December.
windows["blind"]=("2026-12-22","2026-12-31",False)

def build(path,name):
    src=parent(path,"Dynamik" if name=="Dynamik" else "Liquiditaet")
    file=src/"WickPattern"/mt5.EA
    code=file.read_text("utf-8-sig")
    point="            SecondEntry(sig,t);"
    code=mt5.replace_once(code,point,'''            if(g1.Fresh(t)&&g1.End(0)==t)
               AuditEvent(t,10,0,"PATH_M1","closed",g1.O(1),g1.L(1),g1.H(1),g1.C(1));
'''+point)
    if name in ("Tiefer","Beides"):
        code=mt5.replace_once(code,"if(low<=pivot[j] &&","if(low<=pivot[j]-.25*atr &&")
    if name in ("Spaeter","Beides"):
        code=mt5.replace_once(code,"t-broken[j]>360","t-broken[j]>720")
        code=mt5.replace_once(code,"if(low<=pivot[j]","if(t-broken[j]>=240 && low<=pivot[j]")
    file.write_text(code,"utf-8-sig")
    return src

if __name__=="__main__":
    split.main(windows,names,build,"PerfectDepth","depth.json")
    split.main({"fresh":("2022-07-05","2022-07-05",True)},names,build,"PerfectDepth","depth_fresh.json")
