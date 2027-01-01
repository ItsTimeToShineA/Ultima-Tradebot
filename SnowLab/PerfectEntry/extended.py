from .liquidity import build,split,mt5

def extended(path,name):
    src=build(path,name)
    file=src/"WickPattern"/mt5.EA
    code=file.read_text("utf-8-sig")
    marker="   if(!Demo()||!allowed||!owned)return;"
    code=mt5.replace_once(code,marker,marker+"\n   if(TimeCurrent()>=D'2026.12.22 00:00'){TesterStop();return;}")
    file.write_text(code,"utf-8-sig")
    return src

if __name__=="__main__":
    split.main({"extended":("2026-12-21","2026-12-22",False)},["Dynamik","Liquiditaet"],extended,"PerfectLiquidity","extended.json")
