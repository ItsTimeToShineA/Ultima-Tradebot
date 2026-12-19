import hashlib
import runpy
import tkinter as tk
import unittest
from unittest.mock import patch
from SnowLab import lab, ticks

class Integration(unittest.TestCase):
    def test_manifest(self):
        for line in (lab.DATA/'manifest.txt').read_text().splitlines():
            sha,name=line.split('  ',1)
            self.assertEqual(hashlib.sha256((lab.DATA/name).read_bytes()).hexdigest(),sha,name)

    def test_archive(self):
        seen=set()
        for model,n,profit in [('K9',1320,4985.79),('K7',1351,4975.92),('Basis',139,517.76),('Retry',1246,4155.79)]:
            p=lab.ROOT/'SnowLab/archive'/model
            row=next(row for row in lab.history(model) if row[1]==p)
            self.assertEqual(row[-1],'MT5 Referenz')
            stats,orders=lab.validate(p,row[2])
            self.assertEqual(len(orders),n)
            self.assertAlmostEqual(float(stats['profit']),profit)
            tag=stats['tag']
            self.assertNotIn(tag,seen)
            self.assertIn('AuditTag='+tag,(p/(tag+'.htm')).read_text('utf-16'))
            seen.add(tag)
            self.assertEqual(len(ticks.diagnostics(p,'Tradepaare'))-1,int(stats['matches']))

    def test_research_profiles(self):
        for model in ticks.PROFILES:
            folder=lab.ROOT/'SnowLab/archive'/model
            stats=lab.read(folder/'summary.csv')[0]
            options=ticks.settings(model)
            for column,key in [('leverage','leverage'),('risk_scale','scale'),
                               ('module_mask','mask'),('research_cost_gate','gate')]:
                self.assertEqual(float(stats[column]),options[key],(model,key))
            report=(folder/(stats['tag']+'.htm')).read_text('utf-16')
            self.assertIn('100% echter Ticks',report)
            self.assertIn('<b>1:'+str(options['leverage'])+'</b>',report)
            self.assertIn('EnabledModuleMask='+str(options['mask'])+'</b>',report)
            self.assertEqual(lab.stamp(float(stats['first_observed_epoch']))[:10],lab.FULL[0])
            self.assertEqual(lab.stamp(float(stats['last_observed_epoch']))[:10],lab.FULL[1])
            self.assertEqual(lab.history(model)[-1][2]['model'],model)
            self.assertTrue(any(p==folder and src=='MT5 Referenz' for _,p,_,src in lab.history(model)))
            self.assertTrue((folder/'Wachstum.csv').is_file())
            self.assertIn(stats['tag'],(lab.ROOT/'SnowLab/Forschung.html').read_text('utf-8'))
            if model in ('Broker','Aligned','Priority','F100'):
                expected={'Broker':79157.16,'Aligned':19501.04,'Priority':12996.16,'F100':16166.56}
                self.assertAlmostEqual(float(stats['profit']),expected[model])
                self.assertEqual(float(stats['entry_locks']),0)
                self.assertEqual(float(stats['postfill_unknown_or_breach']),0)

    def test_k7_k10(self):
        for model, mask in ticks.GATES.items():
            folder = lab.ROOT/'SnowLab/archive'/model
            stats, trades = lab.validate(folder,lab.key(model,5000,*lab.FULL))
            report = (folder/(stats['tag']+'.htm')).read_text('utf-16')
            self.assertIn(f'GateModules={mask}</b>', report)
            self.assertEqual(float(stats['gate_modules']),mask)
            self.assertGreater(float(stats['gate_samples']),0)
            self.assertEqual(float(stats['gate_fallbacks']),0)
            self.assertEqual(float(stats['postfill_unknown_or_breach']),0)
            self.assertEqual(float(stats['entry_locks']),0)
            pairs = ticks.diagnostics(folder,'Tradepaare')[1:]
            self.assertEqual(len(pairs),int(stats['matches']))
            self.assertEqual({r['module'] for r in trades} & {'7','10'}, {'7','10'})
            self.assertEqual(ticks.settings(model)['leverage'],100)
            if model == 'Session':
                self.assertGreater(float(stats['session_signals']),0)
                self.assertAlmostEqual(float(stats['profit']),119050.02)
                self.assertEqual(int(stats['matches']),1064)

    @patch('tkinter.messagebox.showerror',side_effect=AssertionError)
    @patch('subprocess.Popen',side_effect=AssertionError)
    def test_views(self,process,errors):
        gui=runpy.run_path(str(lab.ROOT/'ultima_gui.pyw'))
        app=gui['App']()
        self.addCleanup(app.destroy)
        app.withdraw()
        self.assertEqual(app.model(),'K9')
        self.assertEqual(len(app.pick['values']),9+len(ticks.PROFILES))
        app.research()
        app.compare()
        for name in app.pick['values']:
            app.pick.set(name)
            app.select_bot(True)
            self.assertTrue(app.shown,name)
            if app.model() in ticks.PROFILES or app.iscpp:
                app.diagnose()
                app.run()
            for tab in ([0,1,2,6,7] if app.native else range(6)):
                app.table(tab)
            for win in app.winfo_children():
                if isinstance(win,tk.Toplevel):win.destroy()
        process.assert_not_called()
