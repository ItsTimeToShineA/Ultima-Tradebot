import unittest,runpy
from unittest.mock import patch
from tkinter import ttk
from . import lab,desk,compass,compass_view,robust

class EntryTests(unittest.TestCase):
    def test_runs(self):
        tags=set()
        for key,lev in compass.CHECKS:
            for mode,(name,p) in enumerate(compass.models(key,lev)):
                with self.subTest(key=key,leverage=lev,model=name):
                    stats,trades,_,capital,end=desk.load(p)
                    self.assertEqual(stats.get('kompass',0),mode)
                    self.assertEqual(stats['leverage'],lev)
                    self.assertEqual(capital,1500)
                    self.assertEqual(stats['monthly_payments'],0)
                    self.assertEqual(stats['postfill_unknown_or_breach'],0)
                    self.assertEqual(stats['quote_gaps'],0)
                    self.assertEqual(tuple(lab.stamp(stats[k+'_observed_epoch'])[:10] for k in ('first','last')),robust.WINDOWS[key])
                    tag=(p/'tag.txt').read_text().strip()
                    self.assertNotIn(tag,tags)
                    tags.add(tag)
                    self.assertIn('100% echter Ticks',(p/(tag+'.htm')).read_text('utf16'))
                    self.assertIn('Model=4',(p/'test.ini').read_text('utf16').splitlines())
                    ret,dd,n,w,loss,cost,trim=compass.summary(p)
                    self.assertEqual(n,len(trades))
                    self.assertEqual(w,sum(t['net']>0 for t in trades))
                    self.assertAlmostEqual(trim,float(end-capital)-sum(sorted([x['net'] for x in trades if x['net']>0])[-2:]),places=2)
        self.assertEqual(len(tags),24)

    def test_rolling(self):
        for lev in (20,100):
            windows=list(compass.rolling(lev))
            self.assertEqual(len(windows),31)
            for column,(_,p) in enumerate(compass.models('StartEUR25',lev),2):
                weeks=robust.weeks(p)
                for i,row in enumerate(windows):
                    self.assertEqual(row[0],weeks[i][0])
                    end=weeks[i+3][1]+weeks[i+3][2]
                    self.assertAlmostEqual(row[column],100*(end/weeks[i][1]-1))

    def test_decisions(self):
        for key,lev in compass.CHECKS:
            base=compass.pair(key,lev)[0]
            for mode in (1,2):
                p=compass.target(key,lev,mode)
                rows=list(compass.decisions(base,p))
                self.assertTrue(rows)
                for time,k,d,reason,grade,turn,atr,i,net in rows:
                    self.assertIn(grade,range(-2,3))
                    trend=k in ('K0','K1','K2','K8')
                    if abs(atr-1.5)>0.00001:
                        expected='TREND' if trend and grade<0 else 'TURN' if grade<0 and not turn else 'LATE' if grade>0 and atr>1.5 else 'PASS'
                        if mode==2:expected='PASS' if expected=='LATE' else 'QUIET'
                        self.assertEqual(reason,expected)
                    if i is not None:
                        t=desk.load(base)[1][i]
                        self.assertEqual((k,d,net),('K'+t['module'],t['side'],t['net']))
                allowed=set()
                for e in desk.audit(p,'events'):
                    if e['stage']=='COMPASS_PASS':allowed.add(compass.identity(e))
                    if e['stage']=='FILL' and e['module']!='12':
                        self.assertIn(compass.identity(e),allowed)

    @patch('subprocess.Popen',side_effect=AssertionError)
    def test_screen(self,process):
        gui=runpy.run_path(str(lab.ROOT/'ultima_gui.pyw'))
        app=gui['App']('Confirm9')
        self.addCleanup(app.destroy)
        errors=[]
        app.report_callback_exception=lambda t,v,tb:errors.append(str(v))
        win=compass_view.open_view(app)
        app.update()
        widgets=[w for f in win.winfo_children() for w in f.winfo_children()]
        stats,detail=[w for w in widgets if isinstance(w,ttk.Treeview)]
        dates,mode,filtering=[w for w in widgets if isinstance(w,ttk.Combobox)]
        for idx in range(len(compass.CHECKS)):
            dates.current(idx)
            mode.current(idx%2)
            filtering.current(idx%3)
            dates.event_generate('<<ComboboxSelected>>')
            self.assertEqual(len(stats.get_children()),3)
            self.assertTrue(detail.get_children())
        self.assertFalse(errors,errors)
        process.assert_not_called()
