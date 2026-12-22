"""Causality, feedback and native reconciliation tests."""
from dataclasses import replace
from pathlib import Path
from tempfile import TemporaryDirectory
import sqlite3
import unittest

from . import archive, entries, trend_mt5, mt5


def trade(i,t=15000,r=1.):
    return archive.Trade("TW:"+str(i),t,t+10,"K0","GOLD.pro","long",r,1.,2.,.01,"3")


def pattern(x):
    return entries.Snapshot("with","support")


def bars(width):
    data=[(n*width,1,6,0,n) for n in range(1,6)]
    return ([x[0] for x in data],data)


def fixture(n=32):
    trades=[]
    events=[]
    def event(t,stage,details):
        return dict(now=str(t),minute=str(t),stage=stage,details=details,signal_side="1",module="0")
    for i in range(n):
        t=15000+i*20
        count=len(trades)
        pause=int(i>=30 and (i-30)%5!=4)
        base=-count/(count+30)
        intermediate=(-count+30*base)/(count+30)
        score=(-count+30*intermediate)/(count+30)
        events.append(event(t,"TW_DECISION",f"1 2 {count} {count} {base} {score} 0 {pause}"))
        if not pause:
            trades.append(trade(i,t,-1))
            events.append(event(t,"FILL",str(i)))
            events.append(event(t+10,"TW_LEARN",f"{i} -1"))
    return trades,events,dict(tw_errors=0,tw_learned=len(trades),tw_paused=n-len(trades))


class EntryTests(unittest.TestCase):
    def test_closed_bar_only_and_side_symmetry(self):
        higher={15:bars(900),60:bars(3600)}
        t=18000
        # Ensure both higher frames close exactly at decision time.
        higher[15]=([t-900*i for i in range(4,-1,-1)],[(t-900*i,1,6,0,5-i) for i in range(4,-1,-1)])
        m5=[(t-i*300,3,5,2,4) for i in range(7,1,-1)]+[(t-300,3,5,0,4),(t,1,100,0,99)]
        def read(side):
            return entries.snapshot(([b[0] for b in m5],m5),higher,t,side)
        s=read("long")
        self.assertEqual((s.trend,s.candle,s.bar_end),("with","sweep",t))
        self.assertEqual(read("short").trend,"against")
        m5[-1]=(t,5,6,0,0)
        self.assertEqual(read("long"),s)
        m5.pop(2)
        self.assertEqual(read("long").candle,"?")

    def test_no_same_second_learning_or_future_influence(self):
        rows=[trade(1,100,-1),trade(2,110,1),trade(3,111,1)]
        a,_=entries.replay(rows,pattern)
        b,_=entries.replay([*rows[:2],trade(3,111,-999)],pattern)
        self.assertEqual([x["n_context"] for x in a],[0,0,1])
        self.assertEqual(a[-1]["losses"],1)
        self.assertEqual(a[-1]["estimate"],b[-1]["estimate"])

    def test_unknown_still_learns_module_and_instrument_split(self):
        rows=[trade(1,100,-1),trade(2,111),replace(trade(3,122),symbol="US100.pro")]
        j,state=entries.replay(rows,lambda x:entries.Snapshot() if x.entry==100 else pattern(x))
        self.assertEqual([x["n_module"] for x in j],[0,1,0])
        self.assertEqual([x["n_context"] for x in j],[0,0,0])
        self.assertTrue(all(x["decision"]=="observe" for x in j))

    def test_idempotent_storage_includes_final_trade(self):
        rows=[trade(i,100+i*20,-1) for i in range(35)]
        j,state=entries.replay(rows,pattern)
        self.assertEqual(j[29]["decision"],"observe")
        self.assertEqual(j[30]["decision"],"pause")
        self.assertEqual(j[-1]["n_context"],34)
        with TemporaryDirectory() as tmp:
            db=Path(tmp)/"entries.sqlite"
            for _ in range(2):
                entries.save_db(db,j,state)
            conn=sqlite3.connect(db)
            try:
                self.assertEqual(conn.execute("SELECT COUNT(*) FROM entries").fetchone()[0],35)
                self.assertEqual(conn.execute("SELECT MIN(losses) FROM model").fetchone()[0],35)
            finally:
                conn.close()
        with self.assertRaises(ValueError):
            entries.replay(rows+rows,pattern)

    def test_native_four_pauses_then_recheck(self):
        rows,events,stats=fixture(35)
        self.assertEqual(trend_mt5.audit(events,rows,stats,pattern),dict(learned=31,pause=4,decisions=35))

    def test_native_rejects_bad_scores_fills_and_early_updates(self):
        for mutation in ("shape","score","time","missing","duplicate","result","action"):
            rows,events,stats=fixture()
            if mutation=="shape":events[0]["details"]="1 3 0 0 0 0 0 0"
            if mutation=="score":events[0]["details"]="1 2 0 0 0 0.1 0 0"
            if mutation=="time":events[2]["now"]="15009"
            if mutation=="missing":events.pop(1)
            if mutation=="duplicate":events.insert(3,events[2])
            if mutation=="result":events[2]["details"]="0 1"
            if mutation=="action":events[-1]["details"]=events[-1]["details"][:-1]+"0"
            with self.subTest(mutation=mutation),self.assertRaises(ValueError):
                trend_mt5.audit(events,rows,stats,pattern)

    def test_native_keeps_guard_and_position_checks(self):
        with TemporaryDirectory() as tmp:
            p=trend_mt5.build(Path(tmp)/"src")/"WickPattern"/mt5.EA
            code=p.read_text("utf-8-sig")
            self.assertIn("if(!tester)return INIT_FAILED;",code)
            self.assertLess(code.index("if(!OrderCheck(req"),code.index("if(!TWAllow"))
            self.assertLess(code.index("if(!TWAllow"),code.index("if(!OrderSend(req"))
            self.assertIn("TWCollect(true);",code)
            self.assertIn("TWRemember(twContext",code)
