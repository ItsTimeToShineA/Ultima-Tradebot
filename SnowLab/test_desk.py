import unittest,runpy
from unittest.mock import patch
from . import lab,desk,shield,studio

class Desk(unittest.TestCase):
    def test_streaks(self):
        self.assertEqual(desk.streaks([1,1,0,1,-1,-1,-1,1]),(2,3))
        self.assertEqual(desk.streaks([]),(0,0))

    def test_shield(self):
        for name in [*shield.WINDOWS,'GoldBasis']:
            p=shield.ROOT/name
            stats,t,m,c,b=desk.load(p)
            self.assertEqual(c,5000)
            tag=(p/'tag.txt').read_text().strip()
            html=(p/(tag+'.htm')).read_text('utf16')
            self.assertIn('100% echter Ticks',html)
            self.assertIn('AuditTag='+tag+'</b>',html)
            self.assertEqual(stats['postfill_unknown_or_breach'],0)
            self.assertEqual(stats['quote_gaps'],0)
            self.assertEqual(stats['risk_scale'],1 if name=='GoldBasis' else .35)
            gold=name in ('GoldBasis','Kontrolle')
            self.assertEqual(stats['module_mask'],(8191 if name=='GoldBasis' else 8143)&(~4103 if gold else 8191))
            self.assertIn('Currency='+('USD' if gold else 'EUR'),(p/'test.ini').read_text('utf16').splitlines())
            self.assertEqual(tuple(lab.stamp(stats[k+'_observed_epoch'])[:10] for k in ('first','last')),shield.WINDOWS['Kontrolle' if gold else name])
            self.assertTrue(all(x['symbol']=='GOLD.pro' for x in t) if gold else True)
            self.assertAlmostEqual(sum(x['net'] for x in t),float(b-c),places=2)
            if name in ('Winter','Sommer'):self.assertEqual(stats['entry_locks'],0)

    def test_candles(self):
        for sym in ['GOLD.pro','US100.pro']:
            times,rows=desk.candles(sym)
            self.assertGreater(len(rows),100000)
            self.assertEqual(times,sorted(set(times)))
            self.assertTrue(all(l<=min(o,c)<=max(o,c)<=h for t,o,h,l,c in rows))
        t=desk.load(desk.ROOT/'archive/Confirm9')[1][300]
        data,a,b,levels=desk.window(t)
        self.assertTrue(data[a][0]<=t['t']<data[a][0]+300)
        self.assertTrue(data[b][0]<=t['u']<data[b][0]+300)
        self.assertEqual(levels,(max(r[2] for r in data[a-24:a]),min(r[3] for r in data[a-24:a])))
        self.assertAlmostEqual(data[a][5],sum(r[4] for r in data[a-19:a+1])/20)

    def test_plan(self):
        args=desk.request('Schutz',100,'100,00',*lab.FULL)
        p=desk.cached(args)
        s,t,m,c,b=desk.load(p)
        self.assertEqual(s['monthly_payments'],15)
        self.assertEqual(c,1600)
        self.assertAlmostEqual(float(b),3294.35)
        self.assertTrue(all(a+flow+profit==end and flow==100 for a,flow,profit,end in m.values()))
        self.assertEqual(desk.request('Schutz',100,'37,50',*lab.FULL)[2],'37.50')
        with self.assertRaises(ValueError):desk.request('Schutz',100,-1,*lab.FULL)

    @patch('subprocess.Popen',side_effect=AssertionError)
    def test_windows(self,proc):
        app=runpy.run_path(str(lab.ROOT/'ultima_gui.pyw'))['App']('Confirm9')
        self.addCleanup(app.destroy)
        errors=[]
        app.report_callback_exception=lambda t,v,tb:errors.append(str(v))
        app.table(1)
        studio.overview(app)
        studio.rolling_view(app)
        studio.quarters(app)
        studio.capital_view(app)
        studio.plan(app)
        studio.journal(app,shield.ROOT/'Sommer')
        app.update()
        self.assertFalse(errors)
        proc.assert_not_called()
