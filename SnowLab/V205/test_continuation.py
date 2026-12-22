import tempfile
import unittest
from pathlib import Path
from .continuation import build,PROFILES,inspect_exits,mt5


class ContinuationTests(unittest.TestCase):
    def test_isolation(self):
        with tempfile.TemporaryDirectory() as work:
            for name in PROFILES:
                file=build(Path(work)/name,name)/"WickPattern"/mt5.EA
                code=file.read_text("utf-8-sig")
                self.assertIn("if(!tester)return INIT_FAILED;",code)
                self.assertIn("if(pendingClose[k]==ticket||endSession||adverse||late||age>=limit)",code)
                self.assertIn("d*(desired-sl)>TickSize(sym)*.5",code)
                self.assertEqual("lastExit-d*.30*span" in code,name=="Trend150")
                self.assertEqual(">=.95*span" in code,name=="TrendLate")

    def test_stop_direction_and_target(self):
        for d in (1,-1):
            t=dict(id="42",side="Long" if d==1 else "Short",price=100,sl=100-d,tp=100+4*d,
                   symbol="GOLD.pro",close=100+5*d)
            e=dict(stage="STOP_TIGHTENED",details="42",sl=100+2*d,tp=100+5*d)
            self.assertEqual(inspect_exits([t],[e],1),1)
            for bad in (dict(e,sl=100-2*d),dict(e,tp=100+3*d),dict(e,sl=100)):
                with self.assertRaises(ValueError):
                    inspect_exits([t],[bad],1)
            with self.assertRaises(ValueError):
                inspect_exits([t],[],1)
