"""Exploratory follow-up after observing the three baseline months."""
from .phase import windows,split,build as original,mt5
follow=["NurTrend","OhneSeitwaerts"]

def build(path,name):
    src=original(path,"Phase")
    file=src/"WickPattern"/mt5.EA
    code=mt5.replace_once(file.read_text("utf-8-sig"),"phase!=1",dict(zip(follow,["phase==2","phase!=0"]))[name])
    file.write_text(code,"utf-8-sig")
    return src

if __name__=="__main__":
    split.main(windows,follow,build,"PerfectPhase","phase_follow.json")
