import tempfile
import unittest
from pathlib import Path
from .scaleout import build,mt5,verify_moves,reconcile,Decimal,PROFILES


def signal(uid,t,history,success,allowed):
    return dict(now=t,minute=t,stage="MOVE_SIGNAL",signal_side="1",entry=100,sl=90,tp=110,
                details=f"{uid} 1 {history} {success} {allowed}")


class PartialTests(unittest.TestCase):
    def test_strict_warmup_and_outcomes(self):
        events=[]
        for i in range(8):
            events.append(signal(i,10*i,i,i,0))
            events.append(dict(now=10*i+1,minute=10*i+1,stage="MOVE_RESULT",signal_side="1",
                               entry=114,details=f"{i} 1"))
        events.append(signal(8,80,8,8,1))
        self.assertEqual(verify_moves(events,3)[1]["approved"],1)
        for index,change in [(0,dict(details="0 1 0 0 1")),(1,dict(minute=0)),(1,dict(entry=111)),
                             (-1,dict(details="8 1 7 7 1"))]:
            bad=events.copy()
            bad[index]=dict(bad[index],**change)
            with self.assertRaises(ValueError):
                verify_moves(bad,3)

    def test_split_reconciles_exactly_once(self):
        def deal(kind,volume,cash):
            return dict(entry_type=kind,volume=volume,profit=cash,fee="0",commission="0",swap="0",
                        side=kind,symbol="GOLD.pro",module="7",position_id="1",time="1735776300")
        rows=[dict(deal("0","0","1500"),position_id="0"),deal("0",".005","-1"),
              deal("1",".002","5"),deal("1",".003","7")]
        cuts={"1":Decimal(".002")}
        trades,metrics=reconcile(rows,cuts)
        self.assertEqual((len(trades),trades[0]["net"],metrics["net_eur"]),(1,11,11))
        for bad in (rows[:-1],rows+[rows[-1]],rows[:2]+[deal("1",".005","5")]):
            with self.assertRaises(ValueError):
                reconcile(bad,cuts)

    def test_profiles_tester_only(self):
        with tempfile.TemporaryDirectory() as tmp:
            for name,mode in PROFILES.items():
                code=(build(Path(tmp)/name,name)/"WickPattern"/mt5.EA).read_text("utf-8-sig")
                self.assertIn("if(!tester)return INIT_FAILED;",code)
                self.assertIn(f"const int MOVE_MODE={mode};",code)
                self.assertIn("v-cut<minimum",code)
                self.assertIn("!CanAct())return false;",code)
                self.assertEqual(code.count("trade.PositionClosePartial("),1)
