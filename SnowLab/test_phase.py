import bisect,csv,runpy,unittest
from datetime import datetime,timezone
from tkinter import ttk
from unittest.mock import patch
from . import lab,desk,phase,phase_view

class Radar(unittest.TestCase):
    def test_heritage(self):
        from . import heritage
        samples=list(heritage.samples())
        self.assertEqual(heritage.stability((0,))[:4],(12,12,12,12))
        self.assertEqual(heritage.stability((7,))[:4],(12,9,0,0))
        self.assertEqual(heritage.matches(range(13)),1120)
        self.assertEqual(heritage.matches(heritage.GROUPS['Kern']),109)
        for (_,rows),expected in zip(samples,[512949.70,328938.04,68.40,644.03,381.50]):
            self.assertTrue(all(risk>0 for _,_,risk in rows))
            self.assertAlmostEqual(sum(v for _,v,risk in rows),expected,places=2)
            self.assertEqual(sum(heritage.metrics(rows,[k])[0] for k in range(13)),len(rows))

    def test_completed_candles(self):
        # Reconstruct the 16-bar efficiency ratio independently of the EA.
        times,bars=desk.candles('GOLD.pro')
        closes={}
        for stamp,o,h,l,c in bars:
            closes[(stamp//900+1)*900]=c
        ends=sorted(closes)
        for key in phase.WINDOWS:
            for r in phase.decisions(key):
                if r.phase=='NAS':
                    self.assertEqual(r.module,'12')
                    continue
                stamp=int(datetime.fromisoformat(r.time).replace(tzinfo=timezone.utc).timestamp())
                j=bisect.bisect_right(ends,stamp)
                window=[closes[t] for t in ends[j-17:j]]
                travel=sum(abs(a-b) for a,b in zip(window,window[1:]))
                er=abs(window[0]-window[-1])/travel if travel else 0
                self.assertAlmostEqual(r.data['er'],er,places=7,msg=(key,r.time))
                direction=1 if r.side=='Long' else -1
                self.assertAlmostEqual(r.data['move'],direction*(window[-1]-window[0]),places=6)
                i=bisect.bisect_right(times,stamp-300)-1
                turn=times[i]-times[i-1]==300 and direction*(bars[i][4]-bars[i][1])>0 and direction*(bars[i][4]-bars[i-1][4])>0
                self.assertEqual(turn,bool(r.data['turn']))
                if er<=.2:
                    self.assertEqual(r.phase,'RANGE')
                    ok=int(r.module) in (3,4,5,6,7,10,11) and r.data['loc']<=.33 and turn
                elif er>=.35:
                    self.assertEqual(r.phase,'TREND')
                    ok=r.data['grade']>0 and r.data['move']>0 and r.data['atr']>1.5
                else:
                    self.assertEqual(r.phase,'MIXED')
                    ok=True
                self.assertEqual(ok,r.passed,(key,r.time))

    def test_reconcile(self):
        for key in phase.WINDOWS:
            rows=list(phase.breakdown(key))
            stats,trades,_,_,cash=desk.load(phase.folder(key))
            self.assertEqual(sum(r[4] for r in rows),len(trades))
            self.assertAlmostEqual(sum(r[-1] for r in rows),float(cash)-1500,places=2)
            for r in phase.decisions(key):
                if r.index is not None:
                    self.assertTrue(r.passed)
                    t=trades[r.index]
                    self.assertEqual((r.module,r.side,r.net),(t['module'],t['side'],t['net']))

    def test_pause(self):
        for key in (*phase.CONTROLS,'Woche'):
            rows=phase.decisions(key,'RadarPause')
            self.assertTrue(any(r.phase=='RANGE' for r in rows))
            self.assertFalse(any(r.passed for r in rows if r.phase=='RANGE'))
            self.assertEqual(desk.load(phase.folder(key,'RadarPause'))[0]['phase_router'],2)

    def test_core(self):
        for key in (*phase.CONTROLS,'Woche'):
            rows=phase.decisions(key,'Kern')
            for r in rows:
                if int(r.module) in (0,1,2,8):self.assertTrue(r.passed)
                elif r.phase=='RANGE':self.assertFalse(r.passed)
            self.assertEqual(desk.load(phase.folder(key,'Kern'))[0]['phase_router'],3)

    def test_prospective(self):
        from . import blind
        from datetime import date
        blind.verify()
        with patch.object(blind,'date',wraps=date) as clock, patch.object(phase,'execute') as run:
            clock.today.return_value=date(2026,12,21)
            for period in blind.PERIODS:
                with self.assertRaises(ValueError):blind.run(period)
            run.assert_not_called()

    def test_momentum(self):
        results=phase.snapshot()
        for key in (*phase.CONTROLS,'Woche'):
            p=phase.folder(key,'Momentum20')
            stats=desk.load(p)[0]
            self.assertEqual(stats['momentum20'],1)
            self.assertEqual(stats['initial_deposit'],1500)
            self.assertEqual(stats['leverage'],20)
            self.assertEqual(stats['monthly_payments'],0)
            self.assertEqual(stats['quote_gaps'],0)
            tag=(p/'tag.txt').read_text().strip()
            self.assertIn('100% echter Ticks',(p/(tag+'.htm')).read_text('utf16'))
            if key!='Woche':
                self.assertEqual(results[key,'Momentum20'],phase.result(key,'Momentum20'))
            events=[e for e in desk.audit(p,'events') if e['stage'].startswith('MOM_')]
            self.assertTrue(events)
            for e in events:
                self.assertEqual(e['module'],'7')
                self.assertIn(e['stage'],('MOM_HALF','MOM_NORMAL'))
                self.assertEqual(e['stage']=='MOM_HALF',float(e['details'])*int(e['signal_side'])<0)

    def test_excursions(self):
        bars=[(0,100,200,1,100),(300,100,104,97,101),(600,101,300,0,101)]
        t=dict(symbol='GOLD.pro',t=3,u=610,price=100,close=101,sl=98,side='Long')
        with patch.object(desk,'candles',return_value=([0,300,600],bars)):
            self.assertEqual(desk.excursions(t),(2,-1.5,.5,1.5))
            self.assertEqual(desk.excursions(dict(t,side='Short',sl=102)),(1.5,-2,-.5,2))
            self.assertIsNone(desk.excursions(dict(t,u=590)))

    def test_protect(self):
        from . import exits
        results=phase.snapshot()
        for key in (*phase.CONTROLS,'Woche'):
            p=phase.folder(key,'Sichern')
            stats=desk.load(p)[0]
            self.assertEqual(stats['protect_early'],1)
            self.assertEqual(stats['initial_deposit'],1500)
            self.assertEqual(stats['leverage'],20)
            self.assertEqual(stats['monthly_payments'],0)
            tag=(p/'tag.txt').read_text().strip()
            self.assertIn('100% echter Ticks',(p/(tag+'.htm')).read_text('utf16'))
            changes=[e for e in desk.audit(p,'events') if e['stage']=='PROTECT_EARLY']
            if key!='Woche':
                self.assertEqual(results[key,'Sichern'],phase.result(key,'Sichern'))
                self.assertTrue(changes)
            for e in changes:
                self.assertIn(int(e['module']),(7,10,11))
                self.assertGreater(int(e['signal_side'])*(float(e['sl'])-float(e['entry'])),0)
        for key,model in results:
            p=phase.folder(key,model)
            rows=list(exits.summary(p))
            self.assertEqual(sum(r[1] for r in rows),results[key,model][2])
            self.assertAlmostEqual(sum(r[-1] for r in rows),float(results[key,model][5])-1500,places=2)
    def test_breakouts(self):
        from . import averages,breakout
        for key in (*phase.CONTROLS,'Woche'):
            p=phase.folder(key,'Ausbruch')
            stats=desk.load(p)[0]
            self.assertEqual(stats['breakout20'],1)
            self.assertEqual(stats['leverage'],20)
            self.assertEqual(stats['initial_deposit'],1500)
            self.assertEqual(stats['monthly_payments'],0)
            tag=(p/'tag.txt').read_text().strip()
            self.assertIn('100% echter Ticks',(p/(tag+'.htm')).read_text('utf16'))
            rows=list(breakout.events(key))
            self.assertTrue(rows)
            for row in rows:
                if row[8]:self.assertTrue(all(row[4:8]))
                if row[11] is not None:self.assertTrue(row[8])
                self.assertEqual(row[9] is None,row[10] is None)
            for e in desk.audit(p,'events'):
                if e['stage']=='BREAK_RUN':
                    self.assertIn(e['module'],('0','2'))
                    self.assertGreater(int(e['signal_side'])*(float(e['sl'])-float(e['entry'])),0)
        t=desk.load(phase.folder('01'))[1][10]['t']
        values=list(averages.snapshot('GOLD.pro',t))
        self.assertEqual(len(values),30)
        self.assertTrue(all(row[1]<=t for row in values))

    def test_trail(self):
        results=phase.snapshot()
        for key in (*phase.CONTROLS,'Woche'):
            p=phase.folder(key,'Trail')
            stats=desk.load(p)[0]
            self.assertEqual(stats['atr_trail'],1)
            self.assertEqual(stats['initial_deposit'],1500)
            self.assertEqual(stats['leverage'],20)
            self.assertEqual(stats['monthly_payments'],0)
            tag=(p/'tag.txt').read_text().strip()
            self.assertIn('100% echter Ticks',(p/(tag+'.htm')).read_text('utf16'))
            changes=[e for e in desk.audit(p,'events') if e['stage']=='ATR_TRAIL']
            if key!='Woche':
                self.assertEqual(results[key,'Trail'],phase.result(key,'Trail'))
                self.assertTrue(changes)
            stops={}
            for e in changes:
                self.assertIn(int(e['module']),(0,1,2,8))
                d=int(e['signal_side'])
                old=stops.get(e['details'],float(e['entry']))
                stops[e['details']]=float(e['sl'])
                self.assertGreater(d*(float(e['sl'])-old),0)
    def test_annual(self):
        tags=set()
        results=phase.snapshot()
        self.assertEqual(len(phase.YEARS),12)
        for key,(a,b) in phase.YEARS.items():
            self.assertEqual(a.day,1)
            self.assertEqual((b-a).days,364)
            for model in (phase.MODELS if key in phase.CONTROLS else phase.MODELS[:2]):
                p=phase.folder(key,model)
                s,t,months,paid,cash=desk.load(p)
                self.assertEqual(paid,1500)
                self.assertEqual(s['monthly_payments'],0)
                self.assertEqual(s['leverage'],20)
                self.assertEqual(s['quote_gaps'],0)
                self.assertEqual(s['postfill_unknown_or_breach'],0)
                self.assertEqual(s.get('phase_router',0),phase.MODELS.index(model))
                self.assertEqual(len(months),12)
                r,*_,hit=phase.result(key,model)
                self.assertEqual(results[key,model],phase.result(key,model))
                self.assertEqual(hit,cash>=19500)
                self.assertEqual(r,lab.return_pct(cash-1500,1500))
                tag=(p/'tag.txt').read_text().strip()
                self.assertNotIn(tag,tags)
                tags.add(tag)
                self.assertIn('100% echter Ticks',(p/(tag+'.htm')).read_text('utf16'))
                config=(p/'test.ini').read_text('utf16').splitlines()
                for line in ['Model=4','Currency=EUR',f'FromDate={a:%Y.%m.%d}',f'ToDate={a.year+1}.{a.month:02}.01']:
                    self.assertIn(line,config)
        for name,count in [('Jahre',39),('Phasen',48)]:
            with (phase.ROOT/(name+'.csv')).open(encoding='utf-8-sig') as f:
                self.assertEqual(len(list(csv.DictReader(f,delimiter=';'))),count)

    @patch('subprocess.Popen',side_effect=AssertionError)
    def test_view(self,proc):
        app=runpy.run_path(str(lab.ROOT/'ultima_gui.pyw'))['App']('Confirm9')
        self.addCleanup(app.destroy)
        failures=[]
        app.report_callback_exception=lambda t,v,tb:failures.append(str(v))
        phase_view.legacy(app)
        phase_view.controls(app)
        phase_view.exit_view(app)
        phase_view.break_view(app)
        win=phase_view.open_view(app)
        annual,detail=[w for f in win.winfo_children() for w in f.winfo_children() if isinstance(w,ttk.Treeview)]
        self.assertEqual(len(annual.get_children()),12)
        for key in phase.YEARS:
            annual.selection_set(key)
            app.update()
            self.assertEqual(len(detail.get_children()),4)
        diag=phase_view.signals(app,'01','Seitwärts')
        grid=next(w for f in diag.winfo_children() for w in f.winfo_children() if isinstance(w,ttk.Treeview))
        self.assertEqual(len(grid.get_children()),sum(r.phase=='RANGE' for r in phase.decisions('01')))
        self.assertEqual(failures,[])
        proc.assert_not_called()
