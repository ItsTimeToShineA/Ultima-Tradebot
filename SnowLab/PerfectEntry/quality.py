"""Fixed quality score on the first eligible retest. All inputs are closed bars."""
from . import split
from .engine import HERE
from SnowLab.V205 import mt5

WINDOWS={"may":("2025-05-01","2025-05-30",False),
         "june":("2025-06-02","2025-06-30",False)}
NAMES=["Dynamik","Sweep-6","Sweep-6-Q","Ausbruch-12","Ausbruch-12-Q"]

QUALITY="""
            double width=g1.H(d)-g1.L(d);
            double impulse=g1.C(d,age)-g1.O(d,age);
            double depth=level[j]-g1.L(d);
            double support=MathMin(g1.O(d),g1.C(d))-g1.L(d);
            double ceiling=g5.Hi(d,1,24);
            double room=ceiling-g1.C(d);
            int score=0;
            if(impulse>=0.5*g1.atr[age+1] && age<=3)score++;
            if(depth<=0.25*g1.atr[1])score++;
            if(width>0 && (support>=width/3 || g1.C(d)-g1.O(d)>=width/2)
               && g1.H(d)-g1.C(d)<=width/4)score++;
            if(g5.Trend(d) && g15.Trend(d))score++;
            if(room<=0 || room>=2*dist)score++;
            AuditEvent(t,10,d,"PE_SCORE",IntegerToString(score));
            if(score<3){armed[j]=0;continue;}
"""

def build(path,name):
    src=split.build(path,name.removesuffix("-Q"))
    if name.endswith("-Q"):
        f=src/"WickPattern"/mt5.EA
        code=f.read_text("utf-8-sig")
        line="               MakeSignal(sig[10],10,d,d*sl,0,2,180,t);"
        code=mt5.replace_once(code,line,QUALITY+line)
        f.write_text(code,"utf-8-sig")
    return src

if __name__=="__main__":
    split.main(WINDOWS,NAMES,build,"PerfectEntryQuality","quality.json")
