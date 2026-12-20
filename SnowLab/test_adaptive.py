"""Cross-check the risk phases in the MT5 logs against the journal and reports."""
import unittest
from . import lab,desk,shield,forward

class Adaptive(unittest.TestCase):
    def check_run(self,p,dates,selective,monthly=False,capital=5000):
        a,t,m,c,b=desk.load(p)
        tag=(p/'tag.txt').read_text().strip()
        cfg=(p/'test.ini').read_text('utf16').splitlines()
        html=(p/(tag+'.htm')).read_text('utf16')
        self.assertIn('100% echter Ticks',html)
        for key in ['AuditTag='+tag,'K9Mode=3','RecoveryBrake=true','RiskScale=1.0']:
            self.assertIn(key,cfg)
            self.assertIn(key+'</b>',html)
        self.assertIn('Model=4',cfg)
        self.assertIn('Currency='+('USD' if dates==shield.WINDOWS['Kontrolle'] else 'EUR'),cfg)
        self.assertEqual(a['module_mask'],4088 if dates==shield.WINDOWS['Kontrolle'] else 8191)
        self.assertEqual(a.get('depth_only',0),int('Dynamik' in p.parts or 'Aufbau' in p.parts or 'Dynamik250' in p.parts))
        self.assertEqual(a['leverage'],100)
        self.assertEqual(a['recovery_brake'],1)
        self.assertEqual(a.get('selective_brake',0),int(selective))
        self.assertEqual(a['postfill_unknown_or_breach'],0)
        self.assertEqual(a['quote_gaps'],0)
        self.assertEqual(a['monthly_payments'],15 if monthly else 0)
        self.assertEqual(c,(3850 if p.name=='Dynamik250' else 1600) if monthly else capital)
        self.assertEqual(tuple(lab.stamp(a[k+'_observed_epoch'])[:10] for k in ('first','last')),dates)
        on=False
        starts=0
        since=None
        for e in desk.audit(p,'events'):
            if e['stage']=='BRAKE_ON':
                self.assertFalse(on)
                on=True
                since=int(e['now'])
                starts+=1
            if e['stage']=='BRAKE_OFF':
                self.assertTrue(on)
                on=False
            if e['stage']=='REBUILD_FILL':
                self.assertTrue(on)
                self.assertGreaterEqual(int(e['now'])-since,7*86400)
            if selective and on and e['stage']=='FILL':
                self.assertNotIn(e['module'],('4','5'))
        self.assertEqual(starts,a['brake_starts'])
        self.assertEqual(sum(r['mode'] in ('Reduziert','Aufbau') for r in t),a['braked_trades'])

        self.assertEqual(sum(r['mode']=='Aufbau' for r in t),a.get('rebuild_trades',0))

    def test_small_strategies(self):
        for model in ('Selektiv','Aufbau'):
            for name,dates in shield.QUARTERS.items():
                with self.subTest(model=model,name=name):
                    p=desk.ROOT/model/'100'/name
                    self.check_run(p,dates,True,capital=100)
                    self.assertEqual(desk.load(p)[0].get('rebuild_mode',0),int(model=='Aufbau'))

    def test_runs(self):
        for model in ('Adaptiv','Selektiv','Dynamik'):
            for name,dates in shield.WINDOWS.items():
                with self.subTest(model=model,name=name):
                    self.check_run(desk.ROOT/model/name,dates,model!='Adaptiv')
            if model!='Adaptiv':self.check_run(desk.ROOT/model/'Durchlauf',shield.LONG,True)

    def test_capitals(self):
        from . import capital
        for amount in capital.AMOUNTS[:-1]:
            for name,dates in shield.QUARTERS.items():
                with self.subTest(amount=amount,quarter=name):
                    p=capital.path(amount,name)
                    self.assertEqual(p,desk.cached(desk.request('Dynamik',amount,0,*dates)))
                    self.check_run(p,dates,True,capital=amount)

    def test_quarters(self):
        for name,dates in shield.QUARTERS.items():
            with self.subTest(quarter=name):
                for model in ('Selektiv','Dynamik'):self.check_run(desk.ROOT/model/name,dates,True)

    def test_funding(self):
        for model in ('Selektiv','Dynamik'):
            p=desk.cached(desk.request(model,100,100,*lab.FULL))
            self.check_run(p,lab.FULL,True,True)
        p=desk.cached(desk.request('Dynamik',100,250,*lab.FULL))
        self.check_run(p,lab.FULL,True,True)
        self.assertEqual([x[1] for x in desk.load(p)[2].values()],[100]+[250]*15)
        self.assertEqual(desk.cached(desk.request('Selektiv',5000,0,*shield.LONG)),desk.ROOT/'Selektiv/Durchlauf')

    def test_rolling(self):
        rows=desk.rolling('Dynamik')
        self.assertEqual(len(rows),9)
        self.assertEqual(rows[0][2],5000)
        self.assertEqual(rows[-1][:2],lab.FULL)
        self.assertAlmostEqual(rows[-1][3],float(desk.load(desk.ROOT/'Dynamik/Durchlauf')[4]),places=2)
        for a,b,*_ in rows:
            self.assertEqual(lab.epoch(b)-lab.epoch(a),lab.epoch(lab.FULL[1])-lab.epoch(lab.FULL[0]))

    def test_chart_keeps_brakes_disabled(self):
        source=forward.render()
        for name in ('RecoveryBrake','SelectiveBrake','DepthOnly','RebuildMode'):
            self.assertIn('const bool '+name+'=false;',source)
