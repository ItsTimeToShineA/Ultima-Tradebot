"""Build the separate, disabled-by-default Close10 chart candidate in a fresh directory."""
from pathlib import Path
import re
import shutil
import sys
from . import ticks

ROOT=Path(__file__).parent
SOURCE=ROOT/'V203'/'WickPattern'/'SNOW5_V203_WickPattern.mq5'


def render():
    text=SOURCE.read_text('utf8')
    def replace(start,end,body):
        nonlocal text
        if text.count(start)!=1:
            raise ValueError(start)
        i=text.index(start)
        j=text.index(end,i+len(start))
        text=text[:i]+body+text[j:]
    def change(a,b):
        nonlocal text
        if text.count(a)!=1:
            raise ValueError(a)
        text=text.replace(a,b)
    # Freeze strategy settings at the tested Close10 values. Only chart controls remain inputs.
    opts=dict(line.split('=',1) for line in (ROOT/'archive/Close10/inputs.set').read_text('utf-16').splitlines() if '=' in line)
    opts['RebuildMode']='false'
    opts['DepthOnly']='false'
    opts['SelectiveBrake']='false'
    opts['RecoveryBrake']='false'
    opts['K9Mode']='0'  # chart remains on Close10
    if int(opts['GateModules'])!=ticks.ENTRIES['Close10']:
        raise ValueError('Close10 mask mismatch')
    def freeze(match):
        typ,key=match.groups()
        if key=='EnableTesterOrders':
            return ''
        if key=='AuditTag':
            return 'string AuditTag="";'
        val=opts[key]
        if typ=='string':
            if not re.fullmatch(r'[A-Za-z0-9.]+',val):
                raise ValueError(key)
            val='"'+val+'"'
        elif not re.fullmatch(r'true|false|-?[0-9.]+',val):
            raise ValueError(key)
        return f'const {typ} {key}={val};'
    text=re.sub(r'^input (\w+) (\w+)=.*$',freeze,text,flags=re.M)
    replace('#property description','#include <Trade','''#property description "ULTIMA Close10 chart candidate. Off by default. Not forward validated."
''')
    replace('bool Demo()','bool GetQuote(', '#include "Forward.mqh"\n')
    replace('   tester=MQLInfoInteger','   if(TestModule<', '''   if(!BindAccount())return INIT_FAILED;
''')
    replace('   root="S203R1.', '   if(!GlobalVariableCheck(lease))','''   if(!ManageOnly&&!CheckSpecs()){Print("Check broker contract data and synchronization.");return INIT_FAILED;}
   root="U10."+IntegerToString(boundLogin);
   lease=root+".owner";
''')
    replace('   if(tester){GlobalVariableDel','   CheckDD();','''   double saved=0;
   halted=ReadGV(root+".halt",saved)&&saved>0;
   peak=AccountInfoDouble(ACCOUNT_EQUITY);
   if(ReadGV(root+".peak",saved))peak=MathMax(peak,saved);
   if(!SaveGV(root+".peak",peak))return INIT_FAILED;
   GlobalVariablesFlush();
''')
    replace('   Print("SNOW5 R1 TESTER ONLY','   return INIT_SUCCEEDED;', '''   Print("Ultima Close10 chart ",EnumToString(Mode)," manage only=",ManageOnly," tag=",AuditTag);
''')
    replace('double OnTester()','void OnDeinit','')
    replace('   // Dedicated monthly funding scenario','   StepPairs();','''   if(!CanAct()){Latch("Trading permission or lease lost");return;}
   if(!ManageOnly&&!CheckSpecs()&&!halted)Latch("Symbol settings changed");
   if(lastMinute!=TimeCurrent()-TimeCurrent()%60)
      Comment("Ultima Close10 | ",EnumToString(Mode)," | ",
              halted?"HALT":ManageOnly?"MANAGE ONLY":EntryMarginOK()?"ACTIVE":"ENTRY BLOCKED",
              " | ",AuditTag);
''')
    change('      peak=eq; // Tester-only: no disk write for every tick high; peak remains in memory.', '''      peak=eq;
      if(!SaveGV(root+".peak",peak))Latch("Peak persistence failed");''')
    change('   if(!Demo()||!allowed||!owned)return;', '   if(!BoundAccount()||!allowed||!owned)return;')
    change('   if(d==0||!ModuleOn(k))return;', '   if(d==0||!ModuleOn(k)||!CanEnter())return;')
    change('   if(preempt&&CanAct()&&!halted)', '   if(preempt&&CanEnter())')
    change('   if(!CanAct())return;\n   if(!OrderSend', '   if(!CanEnter())return;\n   if(!OrderSend')
    change('   double pr,pn;int pc;', '   GlobalVariablesFlush();\n   double pr,pn;int pc;')
    change('   AuditClose();', '   if(owned){GlobalVariablesFlush();Comment("");}\n   AuditClose();')
    if 'TesterDeposit' in text or 'EnableTesterOrders' in text or 'OnTester(' in text:
        raise ValueError('Tester code left in chart build')
    return text


def build(dest):
    text=render()
    dest.mkdir(parents=True,exist_ok=False)
    for header in [*(ROOT/'V203/R1').glob('*.mqh'),ROOT/'Forward.mqh']:
        shutil.copyfile(header,dest/header.name)
    (dest/'Ultima_Close10.mq5').write_text(text,'utf8')


if __name__=='__main__':
    build(Path(sys.argv[1]))
