import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from decimal import Decimal
from .campaign import run,CONTROL,CAMPAIGN_WINDOWS
from .mt5 import WINDOWS,result_from_archive,verify_saved,controls_match

def record(name,window,net=150,monthly=None):
    return dict(profile=name,window=window,net_eur=net,return_pct=net/15,equity_dd_pct=10,
                trades=100,profit_factor=1.5,learning={},trade_signature="same",monthly=monthly or {"2025-01":net})

class CampaignTests(unittest.TestCase):
    def test_two_windows_and_controls(self):
        with TemporaryDirectory() as t:
            out=Path(t);calls=[]
            def runner(name,window,output):
                calls.append((name,window))
                return record(name,window)
            p=(*CONTROL,"Selektiv3Gold")
            result=run(out,profiles=p,runner=runner)
            self.assertEqual(result["status"],"complete")
            self.assertEqual(len(calls),6)
            self.assertEqual(result["controls"],{"01":"Bestanden","N":"Bestanden"})
            self.assertEqual(WINDOWS["N"],("2026-01-01","2026-11-30"))
            self.assertEqual(json.loads((out/"campaign"/"comparison.json").read_text())["status"],"complete")
            self.assertIn("Vollständig verifiziert",(out/"campaign"/"comparison.html").read_text())

    def test_mismatch_and_error_are_fail_closed(self):
        with TemporaryDirectory() as t:
            out=Path(t);calls=[]
            def mismatch(name,window,output):
                calls.append(name)
                return record(name,window,monthly={"2025-01":100,"2025-02":50} if name=="Beobachten" else None)
            result=run(out,profiles=(*CONTROL,"Selektiv3Gold"),runner=mismatch)
            self.assertEqual(result["status"],"blocked")
            self.assertEqual(calls,list(CONTROL))
            self.assertEqual(len(result["results"]),2)
            def broken(name,window,output):
                if name=="Beobachten":raise ValueError("tick gap")
                return record(name,window)
            with self.assertRaises(ValueError):
                run(out,profiles=(*CONTROL,"Selektiv3Gold"),runner=broken)
            x=json.loads((out/"campaign"/"comparison.json").read_text())
            self.assertEqual(x["status"],"failed")
            self.assertEqual(len(x["results"]),1)

    def test_rederive_cached_metrics(self):
        stats=dict(leverage=20,quote_gaps=0,postfill_unknown_or_breach=0,monthly_payments=0,
                   equity_dd_pct=12,profit_factor=2)
        cash=Decimal("1650");paid=Decimal("1500")
        months={"2025-12":[0,0,Decimal("100"),0],"2026-01":[0,0,Decimal("50"),0]}
        trade=dict(t=1,u=2,module="0",symbol="GOLD.pro",side="Long",price=100.,close=101.,sl=99.,tp=102.,lots=".01")
        trades=[dict(trade,net=200),dict(trade,net=-50)]
        args=("Dynamik","L","abc",Path("out"),stats,trades,months,paid,cash,{},lambda net,cap:100*net/cap)
        result=result_from_archive(*args)
        self.assertEqual(result["monthly"],{"2025-12":100,"2026-01":50})
        self.assertAlmostEqual(result["segment_2026"]["booked_return_pct"],3.125)
        self.assertEqual(verify_saved(dict(result,archive="old"),result),result)
        for field in ("return_pct","win_rate","profit_factor","segment_2026","monthly","fingerprint","trade_signature"):
            with self.assertRaises(ValueError):
                verify_saved(dict(result,**{field:None}),result)
        self.assertFalse(controls_match(result,dict(result,trade_signature="different")))
        self.assertTrue(controls_match(result,dict(result,archive="other")))
        with self.assertRaises(ValueError):
            result_from_archive(*((*args[:4],dict(stats,quote_gaps=1),*args[5:])))

if __name__=="__main__":
    unittest.main()
