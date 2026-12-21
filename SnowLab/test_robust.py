import runpy,unittest
from datetime import date
from tkinter import ttk
from unittest.mock import patch
from . import lab,ticks,desk,robust,catalog,series

class Robust(unittest.TestCase):
    def test_pairs(self):
        cases=list(robust.cases())
        self.assertEqual(len(cases),2*len(robust.WINDOWS))
        tags=set()
        for model,key,p,metrics in cases:
            with self.subTest(model=model,key=key):
                a,t,_,paid,b=desk.load(p)
                cfg=robust.settings(model,key.startswith('Gold'))
                self.assertEqual(a['risk_scale'],cfg['scale'])
                self.assertEqual(a['module_mask'],cfg['mask'])
                self.assertEqual(a['gate_modules'],cfg['modules'])
                self.assertEqual(a['k9_mode'],3)
                self.assertEqual(a['depth_only'],1)
                self.assertEqual(a.get('rebuild_mode',0),int(model=='Balance'))
                self.assertEqual(a['monthly_payments'],0)
                self.assertEqual(a['postfill_unknown_or_breach'],0)
                self.assertEqual(a['quote_gaps'],0)
                self.assertEqual(a['leverage'],100)
                self.assertEqual(paid,1500 if key.startswith('Start') else 100 if key=='Klein' else 5000)
                self.assertEqual(tuple(lab.stamp(a[k+'_observed_epoch'])[:10] for k in ('first','last')),robust.WINDOWS[key])
                tag=(p/'tag.txt').read_text().strip()
                self.assertNotIn(tag,tags)
                tags.add(tag)
                html=(p/(tag+'.htm')).read_text('utf16')
                self.assertIn('100% echter Ticks',html)
                self.assertIn('AuditTag='+tag+'</b>',html)
                ini=(p/'test.ini').read_text('utf16').splitlines()
                self.assertIn('Model=4',ini)
                self.assertIn('Currency='+('USD' if key.startswith('Gold') else 'EUR'),ini)
                if not key.startswith('Gold'):
                    self.assertEqual(p,desk.cached(desk.request(model,paid,0,*robust.WINDOWS[key])))
                for x in t:
                    self.assertNotEqual(x['module'],'9')
                    if model=='Balance':self.assertNotIn(x['module'],('4','5'))
                self.assertEqual(metrics[-1],0)

    def test_costs(self):
        for model,key,p,metrics in robust.cases(primary=True):
            count,net,risk,one,two,five,limit,low,a,high,b=robust.stress(p)
            self.assertEqual(low+high,count)
            self.assertAlmostEqual(a+b,net)
            self.assertAlmostEqual(two,net-.02*risk)
            self.assertGreater(one,two)
            self.assertGreater(two,five)
            if limit:self.assertAlmostEqual(net-risk*limit/100,0)

    def test_plans(self):
        for model in robust.MODELS:
            p=desk.cached(desk.request(model,1500,250,*robust.WINDOWS['EUR25']))
            self.assertEqual(p,series.ROOT/('Plan'+model))
            a,t,m,c,b=desk.load(p)
            self.assertEqual(c,3250)
            self.assertEqual([x[1] for x in m.values()],[1500]+[250]*7)
            self.assertEqual(a['monthly_payments'],7)
            self.assertAlmostEqual(float(b-c),2.62 if model=='Dynamik' else -32.49,places=2)

    def test_weekly_catalog(self):
        for key in ['12',*ticks.PROFILES,*catalog.EXTRA]:
            with self.subTest(key=key):
                p=series.path(key)
                if key in catalog.EXTRA:a=desk.load(p)[0]
                else:a,_=lab.validate(p,lab.key(key,1500,*series.WEEK))
                self.assertEqual(float(a['initial_deposit']),1500)
                self.assertEqual(tuple(lab.stamp(float(a[k+'_observed_epoch']))[:10] for k in ('first','last')),series.WEEK)
                if key!='12':
                    tag=(p/'tag.txt').read_text().strip()
                    self.assertIn('100% echter Ticks',(p/(tag+'.htm')).read_text('utf16'))

    def test_weeks(self):
        for model,key,p,values in robust.cases():
            rows=robust.weeks(p)
            start,end=map(date.fromisoformat,robust.WINDOWS[key])
            from datetime import timedelta
            mondays=[start+timedelta(days=i) for i in range((end-start).days-3) if (start.weekday()+i)%7==0]
            self.assertEqual([r[0] for r in rows],[d.isoformat() for d in mondays])
            if key=='Woche':self.assertAlmostEqual(rows[0][3],float(values[0]),places=2)
            for i,(start,cash,profit,r) in enumerate(rows):
                self.assertEqual(date.fromisoformat(start).weekday(),0)
                self.assertAlmostEqual(r,profit*100/cash)
                if i:self.assertAlmostEqual(cash,rows[i-1][1]+rows[i-1][2])
            if key=='Klein' and model=='Dynamik':self.assertTrue(all(x[2]==0 for x in rows[-10:]))

    @patch('subprocess.Popen',side_effect=AssertionError)
    def test_catalog(self,proc):
        gui=runpy.run_path(str(lab.ROOT/'ultima_gui.pyw'))
        app=gui['App']('Confirm9')
        self.addCleanup(app.destroy)
        self.assertEqual(set(catalog.ORDER),set(ticks.PROFILES))
        self.assertEqual(len(app.catalog),71)
        self.assertTrue(all('%' in name for name in app.pick['values']))
        self.assertEqual(app.model(),'Confirm9')
        win=catalog.library(app)
        weekly=catalog.weekly(app)
        catalog.cost_view(app)
        app.update()
        children=[c for f in win.winfo_children() for c in f.winfo_children()]
        search=next(x for x in children if isinstance(x,ttk.Entry))
        tree=next(x for x in children if isinstance(x,ttk.Treeview))
        self.assertEqual(len(tree.get_children()),71)
        self.assertEqual(tree.item(tree.selection()[0],'values')[1],'Ausbruch')
        search.insert(0,'Confirm9')
        self.assertEqual(len(tree.get_children()),1)
        expected=lab.read(catalog.series.path('Confirm9')/'summary.csv')[0]
        self.assertEqual(tree.item(tree.selection()[0],'values')[-1],catalog.pct(lab.return_pct(expected['profit'],1500)))
        self.assertTrue(all(item[4]==1500 and item[5] is not None for item in app.catalog))
        self.assertEqual(float(app.cap.get().replace(',','.')),1500)
        for name,key,source,dates,start,r,p in app.catalog:
            if key in catalog.EXTRA:continue
            with self.subTest(key=key):
                app.pick.set(name)
                app.pick_archive()
                self.assertEqual(app.display,lab.key(app.model(),1500,*dates))
                if p:self.assertEqual(app.shown,p)
        proc.assert_not_called()
