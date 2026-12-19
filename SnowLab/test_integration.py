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

    @patch('tkinter.messagebox.showerror',side_effect=AssertionError)
    @patch('subprocess.Popen',side_effect=AssertionError)
    def test_views(self,process,errors):
        gui=runpy.run_path(str(lab.ROOT/'ultima_gui.pyw'))
        app=gui['App']()
        self.addCleanup(app.destroy)
        app.withdraw()
        self.assertEqual(app.model(),'K9')
        self.assertEqual(len(app.pick['values']),13)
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
