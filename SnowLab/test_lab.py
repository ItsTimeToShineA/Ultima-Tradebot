import runpy, unittest, tempfile, shutil
from unittest.mock import Mock, patch
from pathlib import Path
from SnowLab import lab
gui=runpy.run_path(str(lab.ROOT/'ultima_gui.pyw'))
App=gui['App']
class Tests(unittest.TestCase):
    def test_bad(self):
        for c in ['0','-1','1.001','NaN']:
            with self.assertRaises((ValueError,ArithmeticError)):lab.key('203',c,*lab.DEFAULT)
        for t in [('2025-08-31','2026-01-01'),lab.DEFAULT[::-1]]:
            with self.assertRaises(ValueError):lab.key('203',5000,*t)
    def test_histories(self):
        for m in ['202','203']:
            self.assertEqual(len([s for _,_,q,s in lab.history(m) if s=='C++ Referenz']),88)
        self.assertGreaterEqual(len(lab.history('12')),6)
    def test_independent(self):
        with tempfile.TemporaryDirectory() as h,patch.object(lab,'HOME',Path(h)):
            p=Path(h)/'run-a'
            shutil.copytree(lab.ROOT/'RiskModerate/archive',p)
            q=lab.key('12',5000,*lab.FULL)
            self.assertFalse(any(x[1]==p for x in lab.history('12')))
            lab.save(p,q,'MT5')
            self.assertTrue(any(x[1]==p for x in lab.history('12')))
            (p/'trades.csv').write_text('entry,exit,net\n')
            self.assertFalse(any(x[1]==p for x in lab.history('12')))
    @patch('subprocess.Popen')
    @patch('tkinter.messagebox.showerror',side_effect=AssertionError)
    def test_offline(self,error,popen):
        a=App.__new__(App)
        for k in 'pick past cap cost rule go new field stressbox guardbtn period canvas tree status subtitle hint riskinfo journalbtn'.split():setattr(a,k,Mock())
        a.dates=[(Mock(),Mock()) for _ in range(2)]
        a.tabs=[Mock() for _ in range(6)]
        a.shorttabs=[Mock(),Mock()]
        a.values=[Mock() for _ in range(5)]
        a.tree.get_children.return_value=[]
        a.canvas.winfo_width.return_value=1100
        a.proc=None
        a.cost.get.return_value='KP 1'
        a.rule.current.return_value=0
        for model,c in [(gui['MOD'],'5000'),(gui['MOD'],'500'),*[(n,'1500,00') for n in gui['CPP']]]:
            a.pick.get.return_value=model
            a.cap.get.return_value=c
            for (_,v),d in zip(a.dates,['01.12.2025','31.10.2026']):v.get.return_value=d
            a.select_bot()
            self.assertIsNotNone(a.shown)
            a.match()
            a.run()
            for j in [0,1,2,6,7]:a.table(j)
            self.assertEqual(a.display,a.query())
        popen.assert_not_called()
if __name__=='__main__':unittest.main()
