import unittest
from dataclasses import replace
from .resilience import perturb,run,SCENARIOS
from .meta import Pair

class ResilienceTests(unittest.TestCase):
    def fixture(self):
        return [Pair(i,i//2*10,i//2*10,i//2*10+5,i//2*10+6,("0","1"),1.,-1.) for i in range(100)]

    def test_scenario_conservation(self):
        rows=self.fixture()
        reverse=perturb(rows,"Gleiche Sekunde umgekehrt")
        self.assertEqual(len(reverse),len(rows))
        self.assertEqual(sorted(x.entry for x in reverse),sorted(x.entry for x in rows))
        self.assertEqual([x.uid for x in reverse[:2]],[0,-1])
        lag=perturb(rows,"60 Sekunden Verzögerung")
        for a,b in zip(rows,lag):
            self.assertEqual(b.exit_a-a.exit_a,60)
            self.assertEqual(b.exit_b-a.exit_b,60)
            self.assertEqual(a.a,b.a)
        cost=perturb(rows,"Zusatzkosten 0,10 R")
        self.assertAlmostEqual(cost[0].a,.9)
        self.assertAlmostEqual(cost[0].b,-1.1)

    def test_reproducibility_and_outcome_independence(self):
        rows=self.fixture()
        for s in SCENARIOS:
            a=perturb(rows,s)
            b=perturb(list(reversed(rows)),s)
            self.assertEqual(a,b)
            self.assertEqual(len(set(x.uid for x in a)),len(a))
            different=[replace(x,a=-100*x.a,b=100*x.b) for x in rows]
            self.assertEqual([x.uid for x in a],[x.uid for x in perturb(different,s)])
        self.assertLess(len(perturb(rows,"10% Signalausfall S1")),len(rows))

    def test_archives(self):
        d=run()
        s=d["aggregate"]["Selektiv3"]
        self.assertEqual((s["positive_cases"],s["total_cases"]),(155,156))
        self.assertAlmostEqual(s["worst"],-.68)
        self.assertAlmostEqual(s["combined_worst"],19.8558)
        self.assertAlmostEqual(s["min_2026"],59.8287)
        self.assertEqual(d["summary"]["Originaldaten"]["Selektiv3"]["positive"],12)

if __name__=="__main__":
    unittest.main()
