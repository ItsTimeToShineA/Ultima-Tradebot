"""Audit the post-test diagnostic without connecting to a terminal."""
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
import json

from .campaign import CONTROL, run
from .native_review import analyse_costs, checked_series, months_between, render
from .test_campaign import record


class NativeReviewTests(unittest.TestCase):
    def setUp(self):
        self.stats = dict(gold_roundtrip_fee=8, nas_roundtrip_fee=2)
        self.r = dict(record("Dynamik","01",80,{"2025-01":100,"2025-03":-20}),
                      capital=1500, start="2025-01-01", end="2025-03-31")
        self.trades = [dict(id="1", lots="1", symbol="GOLD.pro", net=100, module="0", exit="2025-01-01"),
                       dict(id="2", lots="2", symbol="US100.pro", net=-20, module="12", exit="2025-03-01")]
        self.deals = [dict(position_id="1", commission="-1", fee="0"),
                      dict(position_id="1", commission="0", fee="-2"),
                      dict(position_id="2", commission="-5", fee="0")]

    def calc(self):
        return analyse_costs(self.r, self.trades, self.deals, self.stats)

    def test_fee_floor_per_position_not_global(self):
        x = self.calc()
        self.assertEqual((x["booked_fees"],x["extra"],x["adjusted"],x["double"]), (8,5,75,64))
        self.assertEqual((x["positive"],x["months"]), (1,3))
        self.assertEqual(x["months_eur"], {"2025-01":95,"2025-02":0,"2025-03":-20})
        self.assertEqual((x["without_best"],x["without_strongest"]), (-20,-20))
        self.assertEqual(x["counts"], {"K0":1,"K12":1})
        self.assertEqual(list(months_between("2025-12-01","2026-01-31")), ["2025-12","2026-01"])

    def test_charged_fees_never_refunded_or_charged_again(self):
        self.deals[0]["commission"] = "-17"
        self.assertEqual((self.calc()["extra"], self.calc()["double"]), (0,77))

    def test_incomplete_or_inconsistent_fees(self):
        self.deals.pop()
        with self.assertRaises(ValueError):
            self.calc()
        self.deals.append(dict(position_id="2",commission="NaN",fee="0"))
        with self.assertRaises(ValueError):
            self.calc()

    def test_invalid_module_or_month_totals(self):
        self.trades[1]["net"] = -19
        with self.assertRaises(ValueError):
            self.calc()
        self.r["monthly"]["2025-02"] = 1
        with self.assertRaises(ValueError):
            self.calc()

    def test_unknown_symbol_and_invalid_volume(self):
        for key,val in (("lots","0"),("lots","NaN"),("symbol","EURUSD")):
            with self.subTest(key=key,val=val), self.assertRaises(ValueError):
                self.trades[0][key] = val
                self.calc()

    def test_control_and_completeness(self):
        data = dict(status="complete",profiles=CONTROL,windows=["01"],controls={"01":"Bestanden"},
                    results=[record(p,"01") for p in CONTROL])
        self.assertEqual(len(checked_series(data)),2)
        for override in (dict(status="failed"),dict(controls={}),dict(results=data["results"][:1]),
                         dict(windows=["01","01"])):
            with self.assertRaises(ValueError):
                checked_series(dict(data,**override))
        data["results"][1]["trade_signature"] = "other"
        with self.assertRaises(ValueError):
            checked_series(data)

    def test_campaign_links_only_completed_review(self):
        def runner(name,w,output):
            return record(name,w)
        def fail(output,data):
            raise ValueError("Kostenprüfung")
        with TemporaryDirectory() as t:
            out=Path(t)
            path=out/"campaign"/"comparison.html"
            run(out,profiles=CONTROL,runner=runner,reviewer=lambda p,d:checked_series(d))
            self.assertIn("review.html", path.read_text("utf8"))
            with self.assertRaises(ValueError):
                run(out,profiles=CONTROL,runner=runner,reviewer=fail)
            self.assertNotIn("review.html", path.read_text("utf8"))
            self.assertEqual(json.loads(path.with_suffix(".json").read_text("utf8"))["status"],"failed")

    def test_report_contains_no_archive_path(self):
        html=render([dict(self.r,**self.calc(),no_model=0,missing_cross=0,archive="private-path")])
        self.assertNotIn("private-path",html)
        self.assertIn("75,00",html)
        self.assertIn("K12",html)
