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

    def test_entry_comparison(self):
        for model in ['Session', *ticks.ENTRIES]:
            folder = lab.ROOT/'SnowLab/archive'/model
            stats, trades = lab.validate(folder,lab.key(model,5000,*lab.FULL))
            differences = ticks.diagnostics(folder,'Abweichungen')[1:]
            missing,extra = [sum(int(r[5]) for r in differences if r[4]==side)
                             for side in ('Nur C++','Nur MT5')]
            self.assertEqual(1327-missing,len(trades)-extra)
            self.assertGreaterEqual(1327-missing,int(stats['matches']))
            self.assertFalse(any(r[1]=='US100.pro' and r[2]!='K12' for r in differences))
            if model=='Session':
                self.assertEqual((missing, extra),(252,296))
                continue
            mask=ticks.ENTRIES[model]
            self.assertEqual(int(float(stats['gate_modules'])),mask)
            report=(folder/(stats['tag']+'.htm')).read_text('utf-16')
            self.assertIn(f'GateModules={mask}</b>',report)
            self.assertEqual(float(stats['slot_rejected'])>0,bool(mask & 8))
            self.assertEqual(float(stats['entry_locks']),0)
            self.assertEqual(float(stats['postfill_unknown_or_breach']),0)

    def test_month_comparison(self):
        from .research import STUDY,PRO_STUDY,CLOCK_STUDY,CLOSE_STUDY,AI_STUDY
        comparisons = {m:group[0] for group in (STUDY,PRO_STUDY,CLOCK_STUDY,CLOSE_STUDY,AI_STUDY) for m in group[1:]}
        for model,baseline in comparisons.items():
            folder = lab.ROOT/'SnowLab/archive'/model
            stats = lab.read(folder/'summary.csv')[0]
            rows = ticks.diagnostics(folder,'Monatsvergleich')[1:]
            self.assertEqual(len(rows),16)
            self.assertEqual(ticks.diagnostics(folder,'Monatsvergleich')[0][1],baseline+' %')
            base = lab.read(folder.parent/baseline/'summary.csv')[0]
            total = (5000+float(stats['profit']))/(5000+float(base['profit']))
            for _,a,b,diff,relative in rows:
                self.assertAlmostEqual(float(b)-float(a),float(diff),delta=.002)
                self.assertAlmostEqual(100*(total*(100+float(a))/(100+float(b))-1),
                                       float(relative),delta=.01)
            if ticks.ENTRIES[model]&256:
                self.assertGreater(float(stats['extension_skips']),0)
            if ticks.ENTRIES[model]&512:
                self.assertGreater(float(stats['quote_minutes']),0)

    def test_pro_variants(self):
        from .research import PRO_STUDY
        for model in PRO_STUDY[1:]:
            p=lab.ROOT/'SnowLab/archive'/model
            stats=lab.read(p/'summary.csv')[0]
            options=ticks.ENTRIES[model]
            for bit,k in [(2048,'anchor_count'),(4096,'clock_count'),(8192,'waited_windows'),(16384,'open_risk_checks'),(32768,'early_signals')]:
                self.assertEqual(float(stats.get(k,0))>0,bool(options&bit),(model,k))
            self.assertEqual(ticks.diagnostics(p,'Monatsvergleich')[0][1],'Pro %')
            self.assertEqual(float(stats['leverage']),100)
            self.assertEqual(float(stats['risk_scale']),1)

    def test_sessions(self):
        from .research import CLOCK_STUDY
        for model in [*CLOCK_STUDY,*ticks.CLOSE_FLAGS,*ticks.K9_MODES]:
            folder=lab.ROOT/'SnowLab/archive'/model
            rows=ticks.diagnostics(folder,'Handelszeiten')[1:]
            growth=ticks.diagnostics(folder,'Wachstum')[1:]
            self.assertEqual(len(rows),8)
            for module in ('K7','K10'):
                group=[r for r in rows if r[0]==module]
                reference=[r for r in growth if r[0]==module]
                self.assertEqual(sum(int(r[3]) for r in group),sum(int(r[3]) for r in reference))
                self.assertAlmostEqual(sum(float(r[5]) for r in group),
                                       sum(float(r[5]) for r in reference),delta=.0031)

    def test_k9_decisions(self):
        def decisions(model):
            folder=lab.ROOT/'SnowLab/archive'/model
            stats,trades=lab.validate(folder,lab.key(model,5000,*lab.FULL))
            rows=ticks.diagnostics(folder,'KI-Signale')[1:]
            actual=[r for r in trades if r['module']=='9']
            self.assertEqual(len(actual),sum(r[6]=='Ja' for r in rows))
            self.assertAlmostEqual(sum(float(r['net']) for r in actual),
                                   sum(float(r[7] or 0) for r in rows),places=2)
            for r in rows:
                self.assertGreaterEqual(r[0],'2026-01')
                self.assertEqual(float(r[2])>=float(r[3]),r[5]=='Ja')
                if r[6]=='Ja':self.assertEqual(r[5],'Ja')
            return stats,{(r[0],r[1]):r for r in rows}
        _,base=decisions('Fade')
        for model,mode in ticks.K9_MODES.items():
            stats,actual=decisions(model)
            self.assertEqual(float(stats['k9_mode']),mode)
            self.assertEqual(float(stats['risk_scale']),1)
            self.assertEqual(float(stats['leverage']),100)
            self.assertEqual(float(stats['quote_gaps']),0)
            self.assertEqual(base.keys(),actual.keys())
            self.assertEqual(float(stats['k9_added']),sum(actual[k][5]=='Ja' and base[k][5]=='Nein' for k in base))
            self.assertEqual(float(stats['k9_removed']),sum(actual[k][5]=='Nein' and base[k][5]=='Ja' for k in base))
            for k,r in actual.items():
                if mode in (1,4):
                    shift=.05 if mode==1 or k[1]=='Long' else 0
                    self.assertAlmostEqual(float(r[3]),float(base[k][3])-shift)
                if mode in (2,3) and k[0].startswith('2026-01'):
                    self.assertEqual(r[2:6],base[k][2:6])
                if mode==3:
                    self.assertEqual(r[2],base[k][2])
                    self.assertIn(round(float(base[k][3])-float(r[3]),5),(0,.05))

    def test_close_variants(self):
        for model,flags in ticks.CLOSE_FLAGS.items():
            folder=lab.ROOT/'SnowLab/archive'/model
            stats,trades=lab.validate(folder,lab.key(model,5000,*lab.FULL))
            self.assertEqual(int(float(stats['gate_modules'])),ticks.ENTRIES['Close10']|flags)
            for bit,key in [(4194304,'long_locks'),(8388608,'swing_locks'),(16777216,'half_locks'),(33554432,'turn_locks'),(67108864,'extended_targets'),(134217728,'step_locks'),(536870912,'fade_locks')]:
                self.assertEqual(float(stats.get(key,0))>0,bool(flags & bit),(model,key))
            self.assertEqual(float(stats['quote_gaps']),0)
            self.assertEqual(float(stats['risk_scale']),1)
            self.assertEqual(float(stats['leverage']),100)
            self.assertIn('Model=4',(folder/'test.ini').read_text('utf-16').splitlines())
            rows=ticks.diagnostics(folder,'Gewinnvergleich')[1:]
            self.assertTrue(all((float(r[4] or 0)>0)!=(float(r[5] or 0)>0) for r in rows))
            self.assertEqual(sum(float(r['net'])>0 for r in trades),
                             712+sum(1 if float(r[5] or 0)>0 else -1 for r in rows))

    def test_stop_changes(self):
        for model,flags in ticks.CLOSE_FLAGS.items():
            folder=lab.ROOT/'SnowLab/archive'/model
            stats=lab.read(folder/'summary.csv')[0]
            fills={}
            extended=set()
            for r in lab.read(folder/('SNOW5_R1_'+stats['tag']+'_events.csv')):
                key=r['details']
                if r['stage']=='FILL':
                    fills[key]=r
                if r['stage']!='STOP_TIGHTENED':
                    continue
                prev=fills[key]
                side=int(r['signal_side'])
                self.assertGreater(side*(float(r['sl'])-float(prev['sl'])),0)
                if float(r['tp'])!=float(prev['tp']):
                    self.assertTrue(flags & 67108864)
                    self.assertNotIn(key,extended)
                    extended.add(key)
                    entry=float(r['entry'])
                    span=float(prev['tp'])-entry
                    self.assertAlmostEqual(float(r['tp']),entry+1.25*span,delta=.011)
                    self.assertAlmostEqual(float(r['sl']),entry+.6*span,delta=.011)
                fills[key]=r
            self.assertEqual(len(extended),int(float(stats.get('extended_targets',0))))

    def test_periods(self):
        from . import periods
        import datetime as dt
        results=periods.results()
        self.assertEqual(len(results),1+len(periods.WINDOWS))
        days=lambda pair:dt.date.fromisoformat(pair[1])-dt.date.fromisoformat(pair[0])
        self.assertEqual(days(lab.FULL),days(periods.WINDOWS['Verschoben']))
        before=periods.ROOT/'Fade'/'Vorperiode'
        self.assertEqual(lab.read(before/'trades.csv'),lab.read(periods.ROOT/'Fade'/'Verschoben'/'trades.csv'))
        self.assertEqual(float(lab.read(before/'summary.csv')[0]['entry_locks']),1)
        tags=set()
        for model in periods.PROFILES:
            for name,(start,end) in periods.windows(model).items():
                folder=periods.ROOT/model/name
                q=lab.key(model,5000,start,end)
                stats,trades=lab.validate(folder,q)
                first=lab.stamp(float(stats['first_observed_epoch']))[:10]
                self.assertEqual(first,'2026-01-02' if start=='2026-01-01' else start)
                self.assertEqual(lab.stamp(float(stats['last_observed_epoch']))[:10],end)
                self.assertTrue(any(p==folder and item==q and source!='Älterer Stand'
                                    for _,p,item,source in lab.history(model)))
                self.assertEqual(float(stats['leverage']),100)
                self.assertEqual(float(stats['risk_scale']),1)
                self.assertEqual(float(stats['gate_modules']),ticks.ENTRIES['Fade'])
                self.assertEqual(float(stats['k9_mode']),ticks.K9_MODES.get(model,0))
                self.assertEqual(float(stats['monthly_payments']),0)
                self.assertEqual(float(stats['postfill_unknown_or_breach']),0)
                tag=stats['tag']
                self.assertNotIn(tag,tags)
                tags.add(tag)
                report=(folder/(tag+'.htm')).read_text('utf-16')
                self.assertIn('100% echter Ticks',report)
                self.assertIn('AuditTag='+tag+'</b>',report)
                self.assertIn('Model=4',(folder/'test.ini').read_text('utf-16').splitlines())
                self.assertFalse(any(t['module']=='9' and t['entry']<'2026-01' for t in trades))

    def test_ai_monthly(self):
        from . import small
        from tempfile import TemporaryDirectory
        import shutil
        models=small.monthly_models()
        self.assertIn('Fade',models)
        self.assertTrue(set(models)&set(ticks.K9_MODES))
        for model in models:
            src=small.ROOT/'L100'/model
            with TemporaryDirectory() as work:
                out=shutil.copytree(src,lab.Path(work)/'test')
                info=small.analyse(out,model,True,100)
                self.assertEqual(info['capital'],1600)
                self.assertEqual(info['breaches'],0)
                self.assertEqual(lab.read(src/'Ergebnis.csv'),lab.read(out/'Ergebnis.csv'))

    def test_small_account(self):
        from . import small
        from tempfile import TemporaryDirectory
        import shutil
        for lev in (20,100):
            for monthly in (False,True):
                src=small.ROOT/('L'+str(lev))/('Monatlich' if monthly else 'Einmalig')
                with TemporaryDirectory() as work:
                    out=shutil.copytree(src,lab.Path(work)/'test')
                    info=small.analyse(out,'Close10',monthly,lev)
                    self.assertEqual(info['capital'],1600 if monthly else 100)
                    self.assertEqual(info['balance'],info['capital']+info['net'])
                    self.assertEqual(info['breaches'],0)
                    self.assertEqual(info['locks'],0)
                    self.assertEqual(ticks.diagnostics(src,'Monatsplan'),ticks.diagnostics(out,'Monatsplan'))
                    self.assertEqual(lab.read(src/'Ergebnis.csv'),lab.read(out/'Ergebnis.csv'))
                    self.assertEqual(len(ticks.diagnostics(out,'Monatsplan')),17)

    @patch('subprocess.Popen',side_effect=AssertionError)
    @patch('SnowLab.V203.tester.terminal_open',return_value=True)
    def test_open_terminal(self,opened,process):
        gui=runpy.run_path(str(lab.ROOT/'ultima_gui.pyw'))
        app=gui['App']('Close10')
        self.addCleanup(app.destroy)
        app.withdraw()
        app.set_dates(*lab.FULL)
        app.cap.set('100')
        app.match()
        app.run()
        self.assertEqual(app.display,lab.key('Close10',100,*lab.FULL))
        self.assertAlmostEqual(float(app.modstats['profit']),1301.43)
        opened.assert_not_called()
        app.run(force=True)
        self.assertEqual(app.proc,'queued')
        app.cancel_wait()
        self.assertIsNone(app.proc)
        process.assert_not_called()

    def test_chart_separation(self):
        from . import forward
        source=forward.SOURCE.read_text('utf8')
        self.assertIn('if(!tester)return INIT_FAILED;',source)
        chart=forward.render()
        for item in ['TesterDeposit','OnTester()','EnableTesterOrders']:
            self.assertNotIn(item,chart)
        for item in ['if(!BindAccount())return INIT_FAILED;', 'if(!CanEnter())return;',
                     'const int GateModules=137151;', 'if(!BoundAccount()']:
            self.assertIn(item,chart)
        guard=(forward.ROOT/'Forward.mqh').read_text('utf8')
        for item in ['Mode=Off;', 'ConfirmRealMoney=false;', 'ManageOnly=true;', 'ExpectedLogin=0;',
                     'ACCOUNT_TRADE_MODE_DEMO','ACCOUNT_TRADE_MODE_REAL','ACCOUNT_MARGIN_MODE_RETAIL_HEDGING']:
            self.assertIn(item,guard)
        check=(forward.ROOT/'Ultima_Kontocheck.mq5').read_text('utf8')
        for item in ['OrderSend','CTrade','ACCOUNT_LOGIN']:
            self.assertNotIn(item,check)

    def test_clock_variants(self):
        for model,flags in ticks.CLOCK_FLAGS.items():
            folder=lab.ROOT/'SnowLab/archive'/model
            stats=lab.read(folder/'summary.csv')[0]
            self.assertEqual(int(float(stats['gate_modules'])),ticks.ENTRIES['Clock']|flags)
            for bit,key in [(65536,'countertrend_skips'),(131072,'wait_k10'),(262144,'wait_k7'),(524288,'momentum_skips'),(1048576,'day_skips'),(2097152,'fast_locks')]:
                self.assertEqual(float(stats.get(key,0))>0,bool(flags & bit),(model,key))
            if flags & 1048576:
                buys = [r for r in lab.read(folder/'trades.csv') if r['module']=='7' and r['side']=='0']
                self.assertTrue(buys)
                self.assertTrue(all(int(r['entry'][11:13])<8 for r in buys))
            self.assertEqual(float(stats['quote_gaps']),0)
            self.assertEqual(float(stats['risk_scale']),1)
            self.assertEqual(float(stats['leverage']),100)
            self.assertIn('Model=4',(folder/'test.ini').read_text('utf-16').splitlines())

    def test_second_budget(self):
        for model in tuple(m for m,mask in ticks.ENTRIES.items() if mask&32):
            folder = lab.ROOT/'SnowLab/archive'/model
            stats = lab.read(folder/'summary.csv')[0]
            prefix = 'SNOW5_R1_'+stats['tag']
            deals = lab.read(folder/(prefix+'_deals.csv'))
            events = lab.read(folder/(prefix+'_events.csv'))
            exits = {r['position_id']:r for r in deals if r['entry_type']=='1'}
            net = {}
            for r in deals:
                key = r['position_id']
                net[key] = net.get(key,0)+sum(float(r[k]) for k in ('profit','swap','commission','fee'))
            prior = {}
            count = 0
            second = {r['details'] for r in events if r['stage']=='SECOND_ENTRY'}
            for r in events:
                if r['stage']!='FILL':
                    continue
                k = r['module']
                if r['details'] in second:
                    first = prior[k]
                    key = first['details']
                    self.assertNotIn(key,second)
                    self.assertEqual(exits[key]['reason'],'4')
                    self.assertEqual(first['signal_side'],r['signal_side'])
                    self.assertLess(net[key],0)
                    budget=float(first['planned_risk_cash'])
                    self.assertLessEqual(float(r['planned_risk_cash']),min(budget/2,budget+net[key])+1e-6)
                    count += 1
                prior[k]=r
            self.assertGreater(count,0)
            self.assertEqual(count,int(float(stats['second_fills'])))

    @patch('subprocess.Popen',side_effect=AssertionError)
    def test_profile_start(self,process):
        gui=runpy.run_path(str(lab.ROOT/'ultima_gui.pyw'))
        for profile in tuple(m for m,mask in ticks.ENTRIES.items() if mask&32):
            app=gui['App'](profile)
            try:
                self.assertEqual(app.model(),profile)
                from .research import fmt
                from . import series
                self.assertEqual(app.display,lab.key(profile,1500,*series.WEEK))
                weekly=lab.read(series.path(profile)/'summary.csv')[0]
                self.assertIn(fmt(lab.return_pct(weekly['profit'],1500))+' %',app.subtitle.cget('text'))
                app.cap.set('5000')
                app.set_dates(*lab.FULL)
                app.match()
                stats=lab.read(lab.ROOT/'SnowLab/archive'/profile/'summary.csv')[0]
                value=fmt(lab.return_pct(stats['profit']))+' %'
                self.assertIn(value,app.subtitle.cget('text'))
                self.assertIn(value,(lab.ROOT/'SnowLab/Forschung.html').read_text('utf-8'))
                self.assertTrue(app.shown)
                self.assertEqual(app.display,lab.key(profile,5000,*lab.FULL))
            finally:
                app.destroy()
        process.assert_not_called()

    @patch('subprocess.Popen',side_effect=AssertionError)
    def test_calendar_archive(self,process):
        gui=runpy.run_path(str(lab.ROOT/'ultima_gui.pyw'))
        app=gui['App']('Combined')
        self.addCleanup(app.destroy)
        app.withdraw()
        app.cap.set('5000')
        app.set_dates(*lab.FULL)
        app.match()
        rows=list(app.deals)
        win=app.calendar_popup(0)
        self.assertTrue(win.winfo_exists())
        win.destroy()
        app.set_dates('01.02.2026','28.02.2026')
        app.match()
        self.assertTrue(app.preview)
        self.assertEqual(len(app.trades),92)
        self.assertAlmostEqual(app.folds[0]['start'],17532.40)
        self.assertAlmostEqual(app.folds[0]['end'],5000+sum(float(t['net']) for t in rows if t['exit'][:10]<'2026-03-01'))
        for tab in (0,1,2,6,7):
            app.table(tab)
        app.run()
        self.assertTrue(app.preview)
        app.set_dates('2026-02-02','2026-02-02')
        app.match()
        self.assertTrue(app.trades)
        self.assertTrue(all(t['exit'][:10]=='2026-02-02' for t in app.trades))
        app.set_dates('2026-02-07','2026-02-07')
        app.match()
        self.assertEqual(len(app.trades),0)
        self.assertAlmostEqual(app.folds[0]['start'],app.folds[0]['end'])
        app.pick.set(ticks.PROFILES['Second'])
        app.select_bot(True)
        self.assertTrue(app.preview)
        self.assertEqual(app.display['start'],'2026-02-07')
        app.set_dates(*lab.FULL)
        app.match()
        self.assertFalse(app.preview)
        self.assertAlmostEqual(float(app.modstats['profit']),224564.53)
        process.assert_not_called()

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
        app.period_tests()
        app.small_account()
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
