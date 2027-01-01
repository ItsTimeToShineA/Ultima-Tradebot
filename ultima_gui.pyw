"""Ultima desktop dashboard. Offline research only."""
import csv, datetime as dt, math, os, subprocess, sys, tempfile
import time
import calendar
from SnowLab import lab, ticks, desk, studio, catalog
MT={ticks.PROFILES[key]:key for key in catalog.ORDER}
CPP={"SNOW5 V202 · C++":"202","SNOW5 V203 · C++":"203"}
import tkinter as tk
from tkinter import ttk, messagebox
from pathlib import Path


ROOT=Path(__file__).resolve().parent
G=lab.PROJECT/'BotLab'
R=ROOT/'RiskModerate'
MOD='SNOW5 R12 · Moderate (MT5)'
BOTS={'Snow5':'SNOW5 · 5 Module (Replay)','R2':'SNOW5 R2 · Signal-Replay','V16':'V16 · Snowball','Hybrid':'V20 · Hybrid','Turbo':'V20 · Turbo','Gold':'GoldWF · 96 Varianten'}
if not (G/'run.py').is_file():BOTS.clear()
BG='#09121f'; PANEL='#101f31'; LINE='#223750'; TEXT='#eff4fc'
MUTE='#a2b3c9'; GREEN='#48dfba'; RED='#ff8993'; GOLD='#f6c56a'
def num(x):
    return f'{float(x):,.2f}'.translate(str.maketrans(',.','.,'))
def eur(x): return num(x)+' €'
def rows(folder,name):
    with (folder/(name+'.csv')).open(encoding='utf-8-sig',newline='') as f:
        return list(csv.DictReader(f))

class App(tk.Tk):
    def __init__(self, profile='K9'):
        super().__init__()
        self.title('Ultima Tradebot   |   SNOW5 R12 · V202 · V203 · V205')
        self.geometry(f'{min(1350,self.winfo_screenwidth()-40)}x{min(855,self.winfo_screenheight()-90)}+16+10')
        self.minsize(1060,640)
        self.configure(bg=BG)
        self.proc=None
        self.protocol('WM_DELETE_WINDOW',self.close)
        self.icon=tk.PhotoImage(width=32,height=32)
        self.icon.put(PANEL,to=(0,0,32,32))
        for x,y in [(5,16),(13,9),(21,4)]:
            self.icon.put(GREEN,to=(x,y,x+5,27))
        self.iconphoto(True,self.icon)
        style=ttk.Style(self);style.theme_use('clam')
        style.configure('Treeview',background=PANEL,foreground=TEXT,fieldbackground=PANEL,borderwidth=0,rowheight=27,font=('Segoe UI',10))
        style.configure('Treeview.Heading',background=LINE,foreground=MUTE,relief='flat',font=('Segoe UI',9,'bold'))
        style.map('Treeview',background=[('selected','#29465b')])
        style.map('Treeview.Heading',background=[('active',LINE)])
        style.configure('Vertical.TScrollbar',background=LINE,troughcolor=PANEL,arrowcolor=MUTE,borderwidth=0)
        style.configure('TCombobox',fieldbackground=LINE,foreground=TEXT,background=LINE,arrowcolor=GREEN,borderwidth=0,padding=3)
        style.map('TCombobox',fieldbackground=[('readonly',LINE)],foreground=[('readonly',TEXT)],selectbackground=[('readonly',LINE)],selectforeground=[('readonly',TEXT)])
        style.configure('TEntry',fieldbackground=LINE,foreground=TEXT,insertcolor=TEXT,borderwidth=0,padding=4)
        head=self.bar(BG,8)
        self.art=tk.PhotoImage(file=str(ROOT/'SnowLab/ultima.png'))
        self.avatar=self.art.subsample(23)
        self.portrait=self.art.subsample(10)
        tk.Label(head,image=self.avatar,bg=BG,bd=0).pack(side='left')
        self.label(head,'  ULTIMA',TEXT,17,True).pack(side='left')
        self.label(head,'   ✦   Research','#bdb8ff',11).pack(side='left')
        self.label(head,'  ●   SIMULATION  ',GOLD,9,True).pack(side='right')
        self.button(head,'Sparplan',lambda:studio.plan(self),True).pack(side='right',padx=5)
        self.button(head,'Risikoarchiv',lambda:studio.overview(self)).pack(side='right')
        self.button(head,'Archiv 100 €',self.small_account).pack(side='right',padx=5)
        self.button(head,'Forschung',self.research).pack(side='right')
        self.button(head,'Vergleich',self.compare).pack(side='right',padx=8)
        controls=self.bar(PANEL,0)
        self.label(controls,'Start  €',MUTE).pack(side='left',padx=12)
        self.cap=tk.StringVar(value='1500')
        self.field=tk.Entry(controls,textvariable=self.cap,bg=BG,fg=TEXT,insertbackground=TEXT,relief='flat',font=('Segoe UI',12),width=10,justify='center')
        self.field.pack(side='left',ipady=5)
        self.field.bind('<Return>',lambda e:self.run() if self.proc is None else None)
        self.go=self.button(controls,'Laden / testen',self.run,True)
        self.go.pack(side='left',padx=12,pady=10)
        self.catalog=list(catalog.entries(BOTS,MOD,CPP))
        self.pick=catalog.ArchivePicker(controls,self.catalog)
        self.pick.current(0)
        self.pick.pack(side='left',padx=5,ipady=4)
        self.pick.bind('<<ComboboxSelected>>',self.pick_archive)
        self.native=False
        self.modfolder=R/'archive'
        self.iscpp=False
        self.init_history()
        self.stress=tk.BooleanVar();self.guard=tk.BooleanVar()
        for title,var in [('Kostenstress',self.stress),]:
            self.stressbox=tk.Checkbutton(controls,text=title,variable=var,command=self.render,bg=PANEL,fg=TEXT,activebackground=PANEL,activeforeground=GREEN,selectcolor=BG,font=('Segoe UI',10),cursor='hand2')
            self.stressbox.pack(side='left',padx=6)
        self.guardbtn=tk.Checkbutton(controls,text='Profitfilter',variable=self.guard,command=self.render,bg=PANEL,fg=TEXT,activebackground=PANEL,activeforeground=GREEN,selectcolor=BG,font=('Segoe UI',10))
        self.button(controls,'Strategien',lambda:catalog.library(self),True).pack(side='left',padx=5)
        self.button(controls,'Wochencheck',lambda:catalog.weekly(self)).pack(side='left',padx=3)
        self.button(controls,'Dateien ↗',lambda:os.startfile(self.shown or ROOT)).pack(side='right',padx=10)
        cards=self.bar(BG,8)
        self.values=[]
        for i,k in enumerate(['Endkapital','Nettoergebnis','Trades','Trefferquote','Aktive Monate']):
            cards.columnconfigure(i,weight=1,uniform='cards')
            box=tk.Frame(cards,bg=PANEL);box.grid(row=0,column=i,sticky='ew',padx=(0,9 if i<4 else 0))
            self.label(box,k,MUTE,9).pack(anchor='w',padx=14,pady=(8,0))
            v=self.label(box,'–',TEXT,16,True);v.pack(anchor='w',padx=14,pady=(0,8));self.values.append(v)
        risk=self.bar(BG,1)
        self.riskinfo=self.label(risk,'',MUTE,10,True)
        self.riskinfo.pack(side='left',pady=3)
        self.button(risk,'Zeiträume',self.period_tests).pack(side='right',padx=4)
        self.journalbtn=self.button(risk,'Trade-Chart  ↗',self.open_journal)
        self.journalbtn.pack(side='right',padx=4)
        chart=self.bar(PANEL,0)
        top=tk.Frame(chart,bg=PANEL);top.pack(fill='x',padx=14,pady=(7,0))
        self.label(top,'Kontoverlauf',TEXT,11,True).pack(side='left')
        self.subtitle=self.label(top,'',MUTE,9);self.subtitle.pack(side='right')
        self.canvas=tk.Canvas(chart,bg=PANEL,height=158,highlightthickness=0)
        self.canvas.pack(fill='x',padx=10)
        self.canvas.bind('<Configure>',self.plot)
        self.canvas.bind('<Motion>',self.hover)
        self.canvas.bind('<Leave>',lambda e:self.canvas.delete('cursor'))
        nav=self.bar(BG,7)
        self.tabs=[]
        for i,k in enumerate(['Monate','Trades','Vergleich','GoldWF 96','Archiv 458,79 %','MT5-Ticks']):
            b=self.button(nav,k,lambda j=i:self.table(j));b.pack(side='left',padx=(0,6));self.tabs.append(b)
        self.shorttabs=[]
        for j,title in enumerate(('Tage','Wochen'),6):
            self.shorttabs.append(self.button(nav,title,lambda j=j:self.table(j)))
        self.audit_buttons=[self.button(nav,'Diagnose',self.diagnose),self.button(nav,'MT5-Bericht',self.mt_report)]
        self.tab=2
        self.hint=self.label(nav,'',MUTE,9);self.hint.pack(side='right')
        foot=tk.Frame(self,bg=BG);foot.pack(side='bottom',fill='x',padx=22,pady=6)
        self.status=self.label(foot,'',MUTE,9);self.status.pack(side='left')
        self.period=self.label(foot,'DEZ 2025 – OKT 2026    /    EUR',GOLD,9,True)
        self.period.pack(side='right')
        pane=tk.Frame(self,bg=PANEL);pane.pack(fill='both',expand=True,padx=22)
        self.tree=ttk.Treeview(pane,show='headings',height=4)
        scroll=ttk.Scrollbar(pane,orient='vertical',command=self.tree.yview)
        scroll.pack(side='right',fill='y');self.tree.configure(yscrollcommand=scroll.set)
        self.tree.bind('<Double-1>', self.choose_row)
        self.tree.pack(fill='both',expand=True)
        for tag,color in [('loss',RED),('profit',GREEN)]:self.tree.tag_configure(tag,foreground=color)
        dirs=[catalog.series.path('Lab')]
        for folder in [] if not BOTS else sorted(dirs,key=lambda d:(d/'folds.csv').stat().st_mtime if (d/'folds.csv').exists() else 0,reverse=True)+[G/'reference']:
            try:
                self.load(folder);break
            except (OSError,ValueError,KeyError,IndexError):continue
        self.cap.set('1500')
        self.pick.set(ticks.PROFILES[profile])
        for (_,v),day in zip(self.dates,catalog.series.WEEK):v.set(day)
        self.select_bot()
        self.lift_job=self.after(350,self.lift)
    def pick_archive(self,event=None):
        name=self.pick.get()
        for item in self.catalog:
            if item[0]==name:
                self.cap.set('1500')
                self.set_dates(*item[3])
                self.stress.set(False)
                self.guard.set(False)
                self.select_bot(True)
                if self.model()=='Lab':self.load(catalog.series.path('Lab'))
                return

    def open_journal(self,index=-1):
        if self.model() not in ticks.PROFILES or self.preview or not self.shown:return
        try:
            if index!=-1:
                selected=self.trades[index]
                trades=desk.load(self.shown)[1]
                index=next(i for i,t in enumerate(trades) if all(t[k]==selected[k] for k in ('entry','exit','symbol','module')) and abs(t['net']-float(selected['net']))<.005)
            studio.journal(self,self.shown,index)
        except (ValueError,KeyError,OSError,StopIteration) as exc:
            messagebox.showerror('Trade-Chart',str(exc) or 'Keine passende Ausführung gefunden')
    def choose_row(self,event):
        item=self.tree.identify_row(event.y)
        if item and self.tab==1:
            return self.open_journal(len(self.trades)-1-self.tree.index(item))
        if item and self.tab==2 and not self.native and not self.proc:
            self.pick.current(self.tree.index(item))
            self.tab=0
            self.select_bot()
    def bar(self,bg,y):
        f=tk.Frame(self,bg=bg);f.pack(fill='x',padx=22,pady=y);return f
    def label(self,parent,text,color,size=10,bold=False):
        return tk.Label(parent,text=text,bg=parent['bg'],fg=color,font=('Segoe UI',size,'bold' if bold else 'normal'))
    def button(self,parent,text,fn,primary=False):
        return tk.Button(parent,text=text,command=fn,bg=GREEN if primary else LINE,fg=BG if primary else TEXT,relief='flat',activebackground=GOLD,activeforeground=BG,font=('Segoe UI',10,'bold'),cursor='hand2',padx=9,pady=4)
    def load(self,folder):
        if folder!=G/'reference' and not (folder/'summary.csv').is_file():raise ValueError('Unvollständige Ausgabe')
        data={k:rows(folder,k) for k in ('folds','trades','training')}
        gold=folder/'gold' if (folder/'gold').is_dir() else lab.PROJECT/'GoldWF'/'reference'
        data['variants']=rows(gold,'variants')
        if len(data['folds'])!=110 or len(data['variants'])!=192:raise ValueError('Unvollständige Ausgabe')
        for r in rows(gold,'folds'):
            if r['policy'] in ('best','guarded'):
                data['folds'].append(dict(r,bot='Gold',option=r['id'],dd=r['dd_pct']))
        for r in rows(gold,'trades'):
            if r['policy'] in ('best','guarded'):
                data['trades'].append(dict(r,bot='Gold',net=r['net_eur']))
        self.data=data;self.folder=folder
        self.cap.set(str(float(data['folds'][0]['start'])).replace('.',','))
        self.render()
        self.period.config(text='01.12.2025 – 31.10.2026')
        self.status.config(text='Python-Simulation   •   '+folder.name+'   •   SNOW5 mit fünf Modulen ist eine Annäherung.',fg=MUTE)
    def small_account(self):
        from SnowLab import small
        win=tk.Toplevel(self,bg=BG)
        win.title('Ultima · 100 € · Profilvergleich')
        win.geometry('995x715')
        self.label(win,'Profilvergleich   /   100 € Start   /   EUR-Hedging   /   MT5',TEXT,15,True).pack(anchor='w',padx=18,pady=10)
        self.label(win,'01.09.2025 – 11.12.2026   ·   Historische Brokerticks   ·   Keine Kontoverbindung oder Einzahlungen über Ultima',GOLD).pack(anchor='w',padx=18)
        bar=tk.Frame(win,bg=BG)
        bar.pack(fill='x',padx=16,pady=10)
        profile=ttk.Combobox(bar,state='readonly',values=['Close10',*small.monthly_models()],width=12)
        profile.current(0)
        profile.pack(side='left',padx=5)
        pick=ttk.Combobox(bar,state='readonly',values=['100 € monatlich ab Folgemonat','Nur 100 € Startkapital'],width=30)
        pick.current(0)
        pick.pack(side='left')
        lev=ttk.Combobox(bar,state='readonly',values=['MT5 1:100','MT5 1:20'],width=13)
        lev.current(0)
        lev.pack(side='left',padx=8)
        headline=self.label(win,'',GREEN,12,True)
        headline.pack(anchor='w',padx=18)
        details=self.label(win,'',MUTE,10)
        details.pack(anchor='w',padx=18,pady=6)
        body=tk.Frame(win,bg=PANEL)
        body.pack(fill='both',expand=True,padx=16)
        cols=['Monat','Einzahlung','Eingezahlt','Handel netto','Saldo','Trades','Gewinner']
        tree=ttk.Treeview(body,columns=cols,show='headings',height=16)
        scroll=ttk.Scrollbar(body,orient='vertical',command=tree.yview)
        scroll.pack(side='right',fill='y')
        tree.configure(yscrollcommand=scroll.set)
        tree.pack(fill='both',expand=True)
        for k in cols:
            tree.column(k,width=124,anchor='center')
            tree.heading(k,text=k)
        def folder():
            if profile.get()!='Close10':return small.ROOT/'L100'/profile.get()
            return small.ROOT/('L100' if lev.current()==0 else 'L20')/('Monatlich' if pick.current()==0 else 'Einmalig')
        def refresh(event=None):
            limited=profile.get()!='Close10'
            if limited:
                lev.current(0)
                pick.current(0)
            for box in (lev,pick):box.config(state='disabled' if limited else 'readonly')
            p=folder()
            tree.delete(*tree.get_children())
            a=lab.read(p/'Ergebnis.csv')[0]
            headline.config(text=f"Eingezahlt {eur(a['capital'])}    ·    Handel {eur(a['net'])}    ·    Saldo {eur(a['balance'])}    ·    Max. Equity-DD {num(a['dd'])} %")
            details.config(text=f"Gold-Margin Ø {num(a['margin'])} %   ·   {a['wins']} von {a['trades']} im Plus   ·   {a['skips']} Größenablehnungen   ·   {a['locks']} Sperren   ·   {a['breaches']} unklare oder überschrittene Risikogrenzen")
            for r in ticks.diagnostics(p,'Monatsplan')[1:]:
                tree.insert('','end',values=[r[0],*map(eur,r[1:5]),*r[5:]])
        def check():
            path=Path(os.environ['APPDATA'])/'MetaQuotes/Common/Files/Ultima_Kontocheck.csv'
            if not path.exists():
                messagebox.showinfo('Kontocheck','MT5 → Navigator → Skripte → Ultima_Kontocheck. Bei geöffnetem Markt auf dem gewünschten Konto ausführen. Das Skript sendet keine Orders.',parent=win)
                return
            with path.open(encoding='utf-8-sig',newline='') as fp:
                data=list(csv.reader(fp,delimiter=';'))
            text='Letzte lokale Momentaufnahme. Konto und Zeit in MT5 prüfen.\n\n'
            messagebox.showinfo('Kontocheck · keine Handelsfreigabe',text+'\n'.join('   '.join(r) for r in data[1:]),parent=win)
        profile.bind('<<ComboboxSelected>>',refresh)
        lev.bind('<<ComboboxSelected>>',refresh)
        pick.bind('<<ComboboxSelected>>',refresh)
        self.button(bar,'Kontocheck',check).pack(side='right')
        self.button(bar,'MT5-Bericht',lambda:os.startfile(folder()/((folder()/'tag.txt').read_text().strip()+'.htm'))).pack(side='right',padx=8)
        self.button(bar,'Dateien',lambda:os.startfile(folder())).pack(side='right')
        self.label(win,'MT5-Hebel ist eine Testeinstellung. Gold-Margin im Zielkonto prüfen. Einzahlungen sind im Saldo enthalten. Keine Prognose.',MUTE,10).pack(anchor='w',padx=18,pady=10)
        refresh()
        return win

    def period_tests(self):
        if self.proc:return
        from SnowLab import periods
        win=tk.Toplevel(self,bg=BG)
        win.title('Fade und Confirm9 · MT5-Zeiträume')
        self.label(win,'Fade und Confirm9   /   Je 5.000 € Start   /   MT5 1:100   /   Echte Brokerticks',TEXT,14,True).pack(anchor='w',padx=18,pady=12)
        self.label(win,'Getrennte Läufe mit neuem Konto. Angezeigt sind erster und letzter beobachteter Tag. Doppelklick öffnet das Archiv.',MUTE).pack(anchor='w',padx=18)
        cols=['Profil','Zeitfenster','Erster Tick','Letzter Tick','Saldo €','Rendite %','Max. DD %','Trades','Gewinner','K9','Sperren']
        tree=ttk.Treeview(win,columns=cols,show='headings',height=12)
        for k,w in zip(cols,[92,135,102,102,112,96,92,68,82,60,74]):
            tree.column(k,width=w,anchor='center')
            tree.heading(k,text=k)
        for model in periods.PROFILES:
            for name,a,b,c,r,d,n,w,k,l in periods.results(model):
                tree.insert('','end',iid=model+'/'+name,values=[model,name,a,b,num(c),num(r),num(d),n,w,k,l])
        tree.pack(fill='both',expand=True,padx=16,pady=12)
        self.label(win,'Die Sperre vom 22.05.2025 erklärt die identischen Trades in Vorperiode und verschobenem Lauf. Beide Halbjahre liegen in der Referenz.',GOLD).pack(anchor='w',padx=18)
        self.label(win,'Sommer 2025 mit neuem Konto. K9 erst ab 2026 verfügbar. Zwei Tage nach der Referenz ohne K9-Trades reichen zur Prüfung nicht aus.',GOLD).pack(anchor='w',padx=18,pady=10)
        def select(event):
            name=tree.identify_row(event.y)
            if not name or self.proc:return
            win.destroy()
            model,name=name.split('/')
            self.pick.set(ticks.PROFILES[model])
            self.cap.set('5000')
            self.set_dates(*periods.WINDOWS.get(name,lab.FULL))
            self.select_bot(True)
            archive=periods.ROOT.parent/'archive'/model if name=='Referenz' else periods.ROOT/model/name
            for i,(_,folder,_,_) in enumerate(self.records):
                if folder==archive:
                    self.show_record(i)
                    break
        tree.bind('<Double-1>',select)
        return win

    def research(self):
        if self.proc:return
        win=tk.Toplevel(self,bg=BG)
        win.title('V203 · Vergleich mit C++')
        win.geometry('1250x670')
        head=tk.Frame(win,bg=BG);head.pack(fill='x',padx=16,pady=14)
        self.label(head,'V203  /  5.000 €  /  01.09.2025 – 11.12.2026',TEXT,13,True).pack(side='left')
        from SnowLab.V205 import view as learning_view
        self.button(head,'V205 Lernlabor',lambda:learning_view.open_view(self),True).pack(side='right',padx=5)
        self.button(head,'Zeiträume',self.period_tests).pack(side='right',padx=5)
        self.button(head,'Versuchsbericht',lambda:os.startfile(ROOT/'SnowLab/Forschung.html')).pack(side='right',padx=6)
        self.button(head,'Studie zu K9 und K7',lambda:os.startfile(ROOT/'SnowLab/SNOW5-Bericht.html')).pack(side='right')
        entries=tk.Frame(win,bg=BG);entries.pack(fill='x',padx=16,pady=4)
        self.button(entries,'Perfect Entry V3',lambda:os.startfile(ROOT/'SnowLab/PerfectEntry/phase.html')).pack(side='left',padx=4)
        self.button(entries,'Perfect Entry V2',lambda:os.startfile(ROOT/'SnowLab/PerfectEntry/impulse.html')).pack(side='left',padx=4)
        self.button(entries,'Perfect Entry V1',lambda:os.startfile(ROOT/'SnowLab/PerfectEntry/report.html')).pack(side='left',padx=4)
        self.label(win,'C++ mit M1-Daten   ·   MT5 mit echten Ticks und getrennten Hebelprofilen   ·   Archivierte Läufe   ·   Doppelklick öffnet das Profil',MUTE).pack(anchor='w',padx=18)
        cols=['Profil','Hebel','Faktor','Endsaldo €','Rendite %','Max. DD %','PF','Trades','Gewinner','Quote %','Paare','Nur C++','Nur MT5','Sperren']
        table=tk.Frame(win,bg=BG)
        table.pack(fill='both',expand=True,padx=16,pady=14)
        tree=ttk.Treeview(table,columns=cols,show='headings',height=14)
        horizontal=ttk.Scrollbar(table,orient='horizontal',command=tree.xview)
        horizontal.pack(side='bottom',fill='x')
        tree.configure(xscrollcommand=horizontal.set)
        scroll=ttk.Scrollbar(table,orient='vertical',command=tree.yview)
        scroll.pack(side='right',fill='y')
        tree.configure(yscrollcommand=scroll.set)
        tree.pack(fill='both',expand=True)
        for k,w in zip(cols,[218,59,61,103,92,81,56,60,76,71,62,70,70,64]):
            tree.column(k,width=w,anchor='w' if k=='Profil' else 'center')
            tree.heading(k,text=k)
        lookup={}
        tree.tag_configure('ref',foreground=GOLD)
        tree.tag_configure('best',foreground=GREEN)
        records=[]
        for m,name in [('203','SNOW5 V203 · C++'),*[(k,ticks.PROFILES[k]) for k in catalog.ORDER]]:
            folder=lab.DATA/'saved'/'203-job0_1756684800_1797033600-1-5000' if m=='203' else ROOT/'SnowLab/archive'/m
            if not (folder/'summary.csv').is_file():continue
            summary=lab.read(folder/'summary.csv')[0]
            profit=float(summary['profit'])
            records.append((m,name,folder,summary,profit))
        target=records[0][4]
        best=max(rec[4] for rec in records if rec[0]!='203')
        for m,name,folder,a,profit in records:
            tag='ref' if m=='203' else 'best' if profit==best else ''
            trades=lab.read(folder/'trades.csv')
            wins=sum(float(t['net'])>0 for t in trades)
            pair_counts=['–']*3
            if m!='203' and (folder/'Abweichungen.csv').exists():
                diff=ticks.diagnostics(folder,'Abweichungen')[1:]
                missing,extra=[sum(int(r[5]) for r in diff if r[4]==side) for side in ('Nur C++','Nur MT5')]
                pair_counts=[int(float(a['total_trades']))-extra,missing,extra]
            row=tree.insert('','end',tags=(tag,),values=[name.removeprefix('V203 MT5 · '),'1:'+str(int(float(a['leverage']))) if 'leverage' in a else '–',
                num(a.get('risk_scale',1)),num(5000+profit),num(lab.return_pct(profit)),num(a['equity_dd_pct']),
                num(a['profit_factor']),len(trades),wins,num(100*wins/len(trades)) if trades else '–',*pair_counts,int(float(a.get('entry_locks',a.get('halt',0))))])
            lookup[row]=(name,folder)
        self.label(win,'Höchster MT5-Endsaldo   '+eur(5000+best)+'     ·     Differenz zur C++-Referenz   '+eur(best-target),GREEN,12,True).pack(anchor='w',padx=18)
        self.label(win,'Paare = gleiche Minute, Richtung, Symbol und Modul einschließlich US100. Diagnose → Abweichungen zeigt die einzelnen Einstiege.',MUTE,9).pack(anchor='w',padx=18,pady=10)
        def open_run(event):
            row=tree.identify_row(event.y)
            if row not in lookup or self.proc:return
            name,folder=lookup[row]
            win.destroy()
            self.pick.set(name)
            self.select_bot()
            for i,rec in enumerate(self.records):
                if rec[1]==folder:return self.show_record(i)
        tree.bind('<Double-1>',open_run)

    def mt_report(self):
        if not self.preview and self.shown and self.model() in ticks.PROFILES:
            tag=(self.shown/'tag.txt').read_text().strip()
            if tag.isalnum():os.startfile(self.shown/(tag+'.htm'))

    def diagnose(self):
        if self.preview or not self.shown:return
        sensitivity=self.iscpp
        if not sensitivity and self.model() not in ticks.PROFILES:return
        folder=lab.DATA/'Sensitivitaet' if sensitivity else self.shown
        win=tk.Toplevel(self,bg=BG)
        win.title('V203 · 12 C++-Gegenproben · 5.000 € · 01.09.2025 bis 11.12.2026' if sensitivity else self.pick.get()+'  ·  '+folder.name)
        win.geometry('1050x570')
        bar=tk.Frame(win,bg=BG);bar.pack(fill='x',padx=12,pady=10)
        names=['Vergleich'] if sensitivity else ['Module','Abweichungen','Wiedereinstiege','Monatsvergleich','Gewinnvergleich','Handelszeiten','KI-Signale','K9','Referenzdiagnose','Tradepaare','Wachstum','Ereignisse','Richtungsvergleich','Monate','Effekt_K7']
        selector=ttk.Combobox(bar,state='readonly',values=[n for n in names if (folder/(n+'.csv')).exists()],width=24)
        selector.current(0);selector.pack(side='left')
        self.label(bar,'  Filtern  ',MUTE).pack(side='left')
        search=ttk.Entry(bar,width=26);search.pack(side='left')
        count=self.label(bar,'',GREEN);count.pack(side='left',padx=12)
        self.button(bar,'CSV öffnen',lambda:os.startfile(folder/(selector.get()+'.csv'))).pack(side='right')
        table=ttk.Treeview(win,show='headings')
        for side,axis in [('bottom','x'),('right','y')]:
            scroll=ttk.Scrollbar(win,orient='horizontal' if axis=='x' else 'vertical',command=getattr(table,axis+'view'))
            scroll.pack(side=side,fill=axis)
            table.configure(**{axis+'scrollcommand':scroll.set})
        table.pack(fill='both',expand=True)
        def refresh(event=None):
            data=ticks.diagnostics(folder,selector.get())
            table.delete(*table.get_children())
            cols=list(range(len(data[0])))
            table.configure(columns=cols)
            for i,h in enumerate(data[0]):
                table.heading(i,text=h)
                table.column(i,width=max(118,len(h)*9+20),anchor='center')
            query=search.get().casefold()
            for row in data[1:]:
                if query in ' '.join(row).casefold():table.insert('','end',values=row)
            count.config(text=str(len(table.get_children()))+' Zeilen')
        search.bind('<KeyRelease>',refresh)
        selector.bind('<<ComboboxSelected>>',refresh)
        refresh()

    def compare(self):
        if self.proc:return
        try:q=self.query()
        except (ValueError,ArithmeticError,OverflowError) as exc:
            messagebox.showerror('Zeitraum',str(exc));return
        window=tk.Toplevel(self)
        window.title('Gespeicherte Tests · '+q['start']+' bis '+q['end'])
        tk.Label(window,text='Doppelklick öffnet den Test. MT5-Ticktests und C++-Modelle mit identischem Zeitraum.').pack(pady=8)
        cols=['Bot','Start €','Kosten','Regel','Ende €','Rendite %','Max. DD %','PF','Trades','Quelle']
        tree=ttk.Treeview(window,columns=cols,show='headings',height=18)
        bar=ttk.Scrollbar(window,command=tree.yview)
        bar.pack(side='right',fill='y')
        tree.configure(yscrollcommand=bar.set)
        tree.pack(fill='both',expand=True)
        for k,w in zip(cols,[78,96,60,210,115,98,94,65,65,120]):
            tree.column(k,width=w,anchor='center')
            tree.heading(k,text=k)
        lookup={}
        for name,m in [*MT.items(),(MOD,'12'),*CPP.items()]:
            for _,p,item,source in sorted(lab.history(m),key=lambda rec:(float(rec[2]['capital']),rec[2]['cost'],rec[2]['rule'])):
                if any(q[k]!=item[k] for k in ('start','end')):continue
                a=lab.read(p/'summary.csv')[0]
                start=float(item['capital'])
                net=float(a['profit'])
                row=tree.insert('','end',values=['V203' if m in ticks.PROFILES else 'R12' if m=='12' else 'V'+m,num(start),item['cost'] if name in CPP else 'MT5',
                    name.split(' · ')[-1] if m in ticks.PROFILES else 'Moderate' if m=='12' else lab.RULES[item['rule']],num(start+net),num(lab.return_pct(net,start)),num(a['equity_dd_pct']),num(a['profit_factor']),int(float(a['total_trades'])),source])
                lookup[row]=(name,p)
        def open_row(event):
            row=tree.identify_row(event.y)
            if not row or self.proc:return
            name,p=lookup[row]
            window.destroy()
            self.pick.set(name)
            self.select_bot()
            for i,rec in enumerate(self.records):
                if rec[1]==p:return self.show_record(i)
        tree.bind('<Double-1>',open_row)
        if not lookup:tk.Label(window,text='Keine gespeicherten Läufe für diesen Zeitraum').pack()

    preview=False
    date_buttons=()

    def calendar_popup(self,index):
        if self.proc or not self.native:return
        entry,value=self.dates[index]
        try:
            raw=value.get().strip()
            day=dt.datetime.strptime(raw,'%d.%m.%Y' if '.' in raw else '%Y-%m-%d').date()
        except ValueError:day=dt.date.fromisoformat(lab.FULL[index])
        win=tk.Toplevel(self,bg=PANEL)
        win.title('Von' if index==0 else 'Bis einschließlich')
        win.transient(self)
        win.resizable(False,False)
        win.bind('<Escape>',lambda e:win.destroy())
        def choose(d):
            value.set(d.strftime('%d.%m.%Y'))
            win.destroy()
        def paint(month):
            for widget in win.winfo_children():widget.destroy()
            label='Januar Februar März April Mai Juni Juli August September Oktober November Dezember'.split()[month.month-1]
            self.label(win,label+' '+str(month.year),TEXT,11,True).grid(row=0,column=1,columnspan=5,pady=10)
            for column,step,caption in [(0,-1,'‹'),(6,1,'›')]:
                def shift(delta=step):
                    y,m=divmod(month.year*12+month.month-1+delta,12)
                    if 1<=y<=9999:paint(dt.date(y,m+1,1))
                self.button(win,caption,shift).grid(row=0,column=column,padx=3)
            for col,name in enumerate('Mo Di Mi Do Fr Sa So'.split()):
                self.label(win,name,MUTE,9).grid(row=1,column=col,pady=4)
            for row,week in enumerate(calendar.monthcalendar(month.year,month.month),2):
                for col,n in enumerate(week):
                    if not n:continue
                    d=month.replace(day=n)
                    b=self.button(win,str(n),lambda date=d:choose(date),d==day)
                    b.grid(row=row,column=col,padx=1,pady=1,sticky='ew')
            self.button(win,'Ganzer Monat',lambda:self.set_dates(month,month.replace(day=calendar.monthrange(month.year,month.month)[1]),win)).grid(row=8,column=0,columnspan=4,pady=6)
            if self.model() in ticks.PROFILES or self.iscpp:
                self.button(win,'Referenz',lambda:self.set_dates(*lab.FULL,win)).grid(row=8,column=4,columnspan=3,pady=6)
        paint(day.replace(day=1))
        win.update_idletasks()
        x=max(0,min(entry.winfo_rootx(),win.winfo_screenwidth()-win.winfo_reqwidth()-12))
        y=max(0,min(entry.winfo_rooty()+entry.winfo_height(),win.winfo_screenheight()-win.winfo_reqheight()-65))
        win.geometry(f'+{x}+{y}')
        win.grab_set()
        return win

    def set_dates(self,start,end,win=None):
        for (_,v),d in zip(self.dates,(start,end)):v.set(str(d))
        if win:win.destroy()
        self.changed()

    def init_history(self):
        row=self.bar(PANEL,3)
        self.dates=[]
        self.date_buttons=[]
        for title,day in zip(('Von','Bis inkl.'),lab.DEFAULT):
            self.label(row,title,MUTE,9).pack(side='left',padx=6)
            v=tk.StringVar(value=day)
            e=ttk.Entry(row,width=12,textvariable=v)
            e.pack(side='left')
            b=self.button(row,'▾',lambda i=len(self.dates):self.calendar_popup(i))
            b.pack(side='left')
            self.date_buttons.append(b)
            e.bind('<Down>',lambda event,i=len(self.dates):self.calendar_popup(i))
            e.bind('<Return>',lambda event:self.match())
            self.dates.append((e,v))
        self.cost=ttk.Combobox(row,width=6,values=['KP 1','KP 2','KP 3','KP 5'],state='readonly')
        self.rule=ttk.Combobox(row,width=21,values=lab.RULES,state='readonly')
        for widget in (self.cost,self.rule):
            widget.current(0)
            widget.pack(side='left',padx=4)
            widget.bind('<<ComboboxSelected>>',self.changed)
        self.reset_period=self.button(row,'Gesamt',lambda:self.set_dates(*lab.FULL))
        self.reset_period.pack(side='left',padx=4)
        self.new=self.button(row,'Neu testen',lambda:self.run(True))
        self.new.pack(side='right',padx=6)
        self.past=ttk.Combobox(row,state='readonly',width=35)
        self.past.pack(side='left',fill='x',expand=True,padx=6)
        self.past.bind('<<ComboboxSelected>>',self.open_saved)
        self.timer_id=None
        self.busy=False
        self.shown=None
        self.records=[]
        for v in [self.cap,*[v for e,v in self.dates]]:
            v.trace_add('write',self.changed)
    def model(self):
        return MT.get(self.pick.get()) or CPP.get(self.pick.get(),'12' if self.pick.get()==MOD else 'Lab')
    def fields(self,locked=False):
        if 'reset_period' in self.__dict__:
            self.reset_period.config(state='normal' if not locked and (self.model() in ticks.PROFILES or self.iscpp) else 'disabled')
        for e in self.date_buttons:e.config(state="disabled" if locked or not self.native else "normal")
        for e,v in self.dates:e.config(state='disabled' if locked or not self.native else 'normal')
        for e in (self.cost,self.rule):e.config(state='readonly' if self.iscpp and not locked else 'disabled')
        for e in (self.pick,self.past):e.config(state='disabled' if locked else 'readonly')
        for e in (self.go,self.new,self.field):e.config(state='disabled' if locked else 'normal')
    def query(self):
        def iso(s):
            s=s.strip()
            return dt.datetime.strptime(s,'%d.%m.%Y' if '.' in s else '%Y-%m-%d').date().isoformat()
        return lab.key(self.model(),self.cap.get(),*[iso(v.get()) for e,v in self.dates],
                       int(self.cost.get()[-1]) if self.iscpp else 1,self.rule.current() if self.iscpp else 0)
    def changed(self,*args):
        if self.busy or self.proc:return
        if self.timer_id:self.after_cancel(self.timer_id)
        self.timer_id=self.after(450,self.match)
    def match(self):
        if self.__dict__.get('timer_id'):self.after_cancel(self.timer_id)
        self.timer_id=None
        if self.proc or self.busy:return
        try:q=self.query()
        except (ValueError,ArithmeticError,OverflowError):
            self.status.config(text='Betrag oder Datum prüfen (TT.MM.JJJJ). Anzeige bleibt beim letzten Lauf.',fg=GOLD)
            return
        hit=self.find(q)
        if hit is not None:
            if self.preview or self.shown!=self.records[hit][1]:self.show_record(hit)
            else:self.status.config(text='Gespeicherter Test · kein neuer Abruf',fg=GREEN)
        elif self.preview_range(q):return
        else:
            self.past.set('Gespeicherte Tests ('+str(len(self.records))+')')
            self.status.config(text='Kein passender Lauf. Angezeigt bleibt der letzte Test. Mit „Laden / testen“ starten.',fg=GOLD)
    def preview_range_if_valid(self):
        try:return self.preview_range(self.query())
        except (ValueError,ArithmeticError,OverflowError):return False

    def preview_range(self,q):
        if not self.native:return False
        candidates=[(source!='MT5 Referenz',item['start'],i) for i,(_,folder,item,source) in enumerate(self.records)
                    if source!='Älterer Stand' and all(item[k]==q[k] for k in ('model','capital','rule','cost'))
                    and item['start']<=q['start']<=q['end']<=item['end']]
        if not candidates:return False
        _,_,index=min(candidates)
        _,folder,item,_=self.records[index]
        try:stats,trades=lab.validate(folder,item)
        except (OSError,ValueError,KeyError,IndexError):
            self.status.config(text='Archiv nicht mehr verfügbar. Profil erneut auswählen.',fg=RED)
            return True
        start=float(stats['initial_deposit'])+sum(float(t['net']) for t in trades if t['exit'][:10]<q['start'])
        if start<=0:return False
        deals=[t for t in trades if q['start']<=t['exit'][:10]<=q['end']]
        cash=peak=start
        dd=0
        for t in deals:
            cash+=float(t['net'])
            peak=max(peak,cash)
            dd=max(dd,100*(1-cash/peak))
        self.preview=True
        self.display=q
        self.shown=self.modfolder=folder
        self.deals=deals
        self.modstats=dict(initial_deposit=start,profit=cash-start,balance_dd=dd)
        self.past.set('Ausschnitt · '+item['start']+' – '+item['end'])
        self.period.config(text=q['start']+' – '+q['end']+'  /  EUR')
        self.render()
        self.status.config(text='Archiv · Abschlüsse im Zeitraum mit fortgeführtem Saldo. Neu testen startet mit dem eingegebenen Kapital.',fg=GOLD)
        for b in self.audit_buttons:b.config(state='disabled')
        return True

    def find(self,q):
        return next((i for i,(_,p,item,source) in enumerate(self.records) if item==q and source!='Älterer Stand'),None)
    def refresh(self):
        self.records=lab.history(self.model())
        labels=[]
        for time_,p,q,source in self.records:
            extra=f" · KP{q['cost']} · R{q['rule']}" if self.iscpp else ''
            labels.append(f"{eur(q['capital'])} · {q['start']} – {q['end']}{extra} · {source} · "+dt.datetime.fromtimestamp(time_).strftime('%d.%m. %H:%M:%S'))
        self.past.config(values=labels)
        self.past.set('Gespeicherte Tests ('+str(len(labels))+')')
    def open_saved(self,event):
        if self.past.current()>=0:self.show_record(self.past.current())
    def show_record(self,i):
        _,p,q,source=self.records[i]
        self.busy=True
        try:
            self.tab=0
            self.preview=False
            for b in self.__dict__.get('audit_buttons',[]):b.config(state='normal')
            self.display=q
            self.period.config(text=q['start']+' – '+q['end']+'  /  EUR')
            for (e,v),k in zip(self.dates,['start','end']):v.set(q[k])
            self.cap.set(q['capital'].replace('.',','))
            self.cost.set('KP '+str(q['cost']))
            self.rule.current(q['rule'])
            if self.native:
                self.modstats,self.deals=lab.validate(p,q)
                self.modfolder=p
                self.render()
            else:self.load(p)
            self.shown=p
            self.past.current(i)
            self.status.config(text=source+' · lokal gespeichert · '+p.name,fg=GREEN)
        except Exception as exc:
            self.clear_result()
            messagebox.showerror('Laden',str(exc))
        finally:self.busy=False
    def clear_result(self):
        self.preview=False
        for b in self.__dict__.get('audit_buttons',[]):b.config(state='normal')
        self.shown=None
        self.folds=[];self.points=[];self.trades=[]
        self.canvas.delete('all')
        self.tree.delete(*self.tree.get_children())
        for v in self.values:v.config(text='–')
        self.subtitle.config(text='Kein Lauf geladen')
        self.period.config(text='');self.hint.config(text='')
    def select_bot(self,event=None):
        self.busy=True
        self.native=self.model()!='Lab'
        self.iscpp=self.pick.get() in CPP
        self.tab=0
        self.fields()
        self.stressbox.pack_forget();self.guardbtn.pack_forget()
        if not self.native:self.stressbox.pack(side='left',padx=6)
        for button in self.__dict__.get('audit_buttons',[]):
            button.pack_forget()
            if button==self.audit_buttons[0]:
                button.config(text='V203-Gegenproben' if self.iscpp else 'Diagnose')
            if self.model() in ticks.PROFILES or (button==self.audit_buttons[0] and self.iscpp):button.pack(side='left',padx=3)
        self.tabs[2].config(text='Testdetails' if self.iscpp or self.model() in ticks.PROFILES else 'R12-Regel' if self.native else 'Vergleich')
        for b in self.tabs[3:]:
            if self.native:b.pack_forget()
            elif not b.winfo_manager():b.pack(side='left',padx=(0,6))
        for b in self.shorttabs:
            if self.native:b.pack(side='left',padx=(0,6))
            else:b.pack_forget()
        self.refresh()
        self.clear_result()
        if not self.native:
            for (e,v),day in zip(self.dates,lab.DEFAULT):v.set(day)
        self.busy=False
        try:idx=self.find(self.query())
        except (ValueError,ArithmeticError,OverflowError):idx=None
        if idx is not None:self.show_record(idx)
        elif self.records and self.model() in ticks.PROFILES and self.preview_range_if_valid():return
        elif self.records and self.iscpp:
            self.show_record(next((i for i,rec in enumerate(self.records) if rec[2]==lab.key(self.model(),5000,*lab.FULL)),0))
        elif self.records and self.model() in ticks.PROFILES:
            self.show_record(next((i for i,rec in enumerate(self.records) if rec[3]=='MT5 Referenz'),0))
        elif self.records and (event is None or self.native):
            idx=next((i for i,(_,p,q,s) in enumerate(self.records) if s!='C++ Referenz' or (q['capital']=='5000.00' and q['rule']==0 and q['cost']==1 and q['start']==lab.DEFAULT[0])),0)
            self.show_record(idx)
        elif not self.native and hasattr(self,'data'):
            self.display=lab.key('Lab',self.data['folds'][0]['start'],*lab.DEFAULT)
            self.load(self.folder)
            self.shown=self.folder
        else:self.status.config(text='Kein passender Test. Gespeicherten Lauf auswählen oder neu testen.',fg=GOLD)
    def moderate(self):
        self.bot='Moderate'
        a=self.modstats
        start=cash=float(a['initial_deposit'])
        self.trades=[]
        self.folds=[]
        deals=self.deals
        months=[]
        day=dt.date.fromisoformat(self.display['start']).replace(day=1)
        while day.isoformat()<=self.display['end']:
            months.append(day.strftime('%Y-%m'))
            day=(day.replace(day=28)+dt.timedelta(days=4)).replace(day=1)
        label=('V'+self.display['model']+' KP'+str(self.display['cost'])+' R'+str(self.display['rule'])) if self.iscpp else ticks.PROFILES.get(self.display['model'],'R12 Moderate')
        for m in months:
            first=peak=cash
            dd=0
            trades=[r for r in deals if r['exit'][:7]==m]
            for r in trades:
                cash+=float(r['net'])
                self.trades.append(dict(r,balance=cash))
                peak=max(cash,peak)
                dd=max(dd,100*(1-cash/peak)) if peak>0 else 100
            self.folds.append(dict(month=m,option=label,start=first,end=cash,trades=len(trades),dd=dd))
        n=len(deals)
        if abs(start+float(a['profit'])-cash)>.02:raise ValueError('Unvollständige Monatsdaten')
        hit=num(100*sum(float(r['net'])>0 for r in deals)/n)+' %' if n else '–'
        for i,(v,x) in enumerate(zip(self.values,[eur(cash),eur(cash-start),str(n),hit,str(sum(bool(r['trades']) for r in self.folds))+' / '+str(len(months))])):
            v.config(text=x,fg=(RED if cash<start else GREEN if cash>start else TEXT) if i==1 else TEXT)
        metric='Saldo-DD '+num(a['balance_dd']) if self.preview else 'Equity-Drawdown '+num(a['equity_dd_pct'])
        self.subtitle.config(text=label+'   ·   Start '+eur(start)+'   ·   Rendite '+num(lab.return_pct(a['profit'],start))+' %   ·   '+metric+' %')
        w,l=desk.streaks(float(t['net']) for t in self.trades)
        self.riskinfo.config(text=f'{metric} %      /      Max. Gewinnserie   {w}      /      Max. Verlustserie   {l}')
        self.journalbtn.config(state='normal' if self.model() in ticks.PROFILES and not self.preview and n else 'disabled')
        self.plot();self.table(self.tab)

    def subset(self,key,bot):
        return [r for r in self.data[key] if r['bot']==bot and r['stress']==str(self.stress.get()) and (bot!='Gold' or r['policy']==('guarded' if self.guard.get() else 'best'))]
    def render(self):
        if self.native:return self.moderate()
        if not hasattr(self,'data'):return
        self.riskinfo.config(text='')
        self.journalbtn.config(state='disabled')
        self.bot=list(BOTS)[self.pick.current()]

        if self.bot=='Gold':
            self.guardbtn.pack(side='left')
        else:
            self.guard.set(False)
            self.guardbtn.pack_forget()
        self.folds=self.subset('folds',self.bot)
        start=float(self.folds[0]['start']);end=float(self.folds[-1]['end']);net=end-start
        cash=start;self.trades=[]
        for r in self.subset('trades',self.bot):
            cash+=float(r['net'])
            self.trades.append(dict(r,balance=cash))
        wins=sum(float(t['net'])>0 for t in self.trades)
        active=sum(float(r['trades'])>0 for r in self.folds)
        for i,(v,x) in enumerate(zip(self.values,[eur(end),eur(net),str(len(self.trades)),num(100*wins/len(self.trades))+' %' if self.trades else '–',f'{active} / 11'])):
            v.config(text=x,fg=(RED if net<0 else GREEN if net>0 else TEXT) if i==1 else TEXT)
        self.subtitle.config(text=BOTS[self.bot]+'     ·     Start '+eur(start)+'     ·     '+('Keine Trades' if not self.trades else 'Saldo nach Abschlüssen')+'    ·    '+(('Kosten 3×' if self.stress.get() else 'Kosten 2×') if self.bot=='Snow5' else ('Stress' if self.stress.get() else 'Basiskosten')))
        self.plot();self.table(self.tab)
    def plot(self,event=None):
        c=self.canvas;c.delete('all');w=c.winfo_width()
        if w<150:return
        if not getattr(self,'folds',None):return
        q=self.display if self.native else dict(zip(('start','end'),lab.DEFAULT))
        first=dt.datetime.fromisoformat(q['start'])
        last=dt.datetime.fromisoformat(q['end'])+dt.timedelta(days=1)
        def x(t):return 80+(w-102)*(t-first)/(last-first)
        values=[(first,float(self.folds[0]['start']))]+[(dt.datetime.fromisoformat(r['exit']),float(r['balance'])) for r in self.trades]
        values.append((last,float(self.folds[-1]['end'])))
        low=min(v for _,v in values);high=max(v for _,v in values);pad=max(.05*(high-low),.01*high,.01)
        low-=pad;high+=pad
        def y(v):return 10+121*(high-v)/(high-low)
        for i in range(5):
            v=high-(high-low)*i/4
            c.create_line(80,y(v),w-22,y(v),fill=LINE)
            c.create_text(71,y(v),text=num(v),anchor='e',fill=MUTE,font=('Segoe UI',9))
        for r in self.folds:
            t=dt.datetime.strptime(r['month'],'%Y-%m')
            name='Jan Feb Mär Apr Mai Jun Jul Aug Sep Okt Nov Dez'.split()[t.month-1]
            c.create_text(x(max(t,first)),148,text=name,fill=MUTE,font=('Segoe UI',9))
        self.points=[(x(t),y(v),t,v) for t,v in values]
        coords=[a for p in self.points for a in p[:2]]
        c.create_polygon(80,132,*coords,w-22,132,fill='#193940')
        c.create_line(*coords,fill=GREEN,width=2)
        for r in self.folds:
            if not float(r['trades']):continue
            t=dt.datetime.strptime(r['month'],'%Y-%m')
            yy=y(float(r['end']))
            xx=x(min(last,(t.replace(day=28)+dt.timedelta(days=4)).replace(day=1)))
            c.create_oval(xx-3,yy-3,xx+3,yy+3,fill=GREEN,outline=PANEL)
    def hover(self,e):
        if not getattr(self,'points',None):return
        c=self.canvas;c.delete('cursor')
        pts=[p for p in self.points if p[0]<=e.x]
        _,yy,t,v=pts[-1] if pts else self.points[0]
        c.create_line(e.x,6,e.x,132,fill=MUTE,dash=(3,3),tags='cursor')
        c.create_text(e.x+8 if e.x<600 else e.x-8,20,text=t.strftime('%d.%m.%Y')+'   '+eur(v),anchor='w' if e.x<600 else 'e',fill=TEXT,font=('Segoe UI',10,'bold'),tags='cursor')
    def table(self,j):
        if not getattr(self,'folds',None):return
        self.tab=j
        for i,b in enumerate(self.tabs+self.shorttabs):b.config(bg=GREEN if i==j else LINE,fg=BG if i==j else TEXT)
        tr=self.tree;tr.delete(*tr.get_children())
        headers=['Monat|Option|Start|Ende|Netto|Trades|Monats-DD','Einstieg|Ausstieg|Netto|Saldo','Modell|Start|Ende|Rendite|Trades|Gewinner|Aktive Monate','ID|Minuten|Dynamisch|Zusatz|Phase|News|Trades|Ende|DD','Historische Angabe|Wert|Einordnung','R2-Maske|Signale|Zulässig|Unter Mindestlot|Trades|Saldo|Risikolimit']
        if self.native:
            headers[1]='Einstieg|Ausstieg|Symbol|Strategie|Menge|Netto|Saldo'
            headers[2]='Kennzahl|Wert|Bedeutung'
        headers+=['Tag|Start|Ende|Netto|Trades|Gewinner','Wochenbeginn|Start|Ende|Netto|Trades|Gewinner']
        cols=headers[j].split('|')
        tr.configure(columns=cols)
        for i,k in enumerate(cols):
            tr.column(k,width=190 if k=='Strategie' else 390 if self.native and j==2 and i==2 else 220 if j==2 and i==0 else 420 if j==4 and i==2 else 95,anchor='center',minwidth=55)
            tr.heading(k,text=k)
        def add(vals,net=0):
            tr.insert('','end',values=vals,tags=('loss' if net<0 else 'profit' if net>0 else 'neutral',))
        if j in (6,7):
            self.hint.config(text='Abschlüsse · Brokerzeit')
            buckets={}
            for r in self.trades:
                day=dt.date.fromisoformat(r['exit'][:10])
                if j==7:day-=dt.timedelta(days=day.weekday())
                buckets.setdefault(day,[]).append(float(r['net']))
            cash=float(self.folds[0]['start'])
            for day,entries in sorted(buckets.items()):
                net=sum(entries)
                add([day.strftime('%d.%m.%Y'),eur(cash),eur(cash+net),eur(net),len(entries),sum(x>0 for x in entries)],net)
                cash+=net
            return
        self.hint.config(text=['DD je Testmonat · SNOW5 nur geschlossene Trades','Neueste Ausführung zuerst','Doppelklick öffnet das Modell','GoldWF · feste Regeln','Historischer Bericht · keine Reproduktion','Separate MT5-Prüfung · fest 100 €'][j])
        if j==0:
            self.hint.config(text={'Moderate':'Saldo-DD je Monat','Snow5':'Option = Risikoteil · DD nach Abschlüssen','R2':'Risikoanteil · Signal-Replay','V16':'Option = Filter-Nr.','Hybrid':'Option = Risikofaktor','Turbo':'6 mit Schutz · 0 ohne Schutz','Gold':'Option = Varianten-ID'}[self.bot])
            for r in self.folds:
                d=float(r['end'])-float(r['start'])
                add([r['month'],r['option'],eur(r['start']),eur(r['end']),eur(d),int(float(r['trades'])),num(r['dd'])+' %'],d)
        elif j==1:
            if self.model() in ticks.PROFILES and not self.preview:self.hint.config(text='Doppelklick für Trade-Chart')
            for r in reversed(self.trades):
                extra=[r['symbol'],desk.strategy(r['module']) if self.model() in ticks.PROFILES else 'K'+r['module'],r['lots']] if self.native else []
                add([r['entry'][:16],r['exit'][:16],*extra,eur(r['net']),eur(r['balance'])],float(r['net']))
        elif j==2 and self.preview:
            self.hint.config(text='Archiv · nach Abschlusszeit')
            add(['Anfangssaldo',eur(self.modstats['initial_deposit']),'Inklusive früherer Abschlüsse'])
            add(['Saldo-DD',num(self.modstats['balance_dd'])+' %','Nur gebuchte Ergebnisse im Zeitraum'])
            add(['Quelle',self.shown.name,'Neu testen für einen unabhängigen Lauf'])
        elif j==2 and self.iscpp:
            self.hint.config(text='M1-Modell · kein Ticktest')
            q=self.display
            add(['Version','V'+q['model'],'Phase 77 Wave 2 · Kostenprofil '+str(q['cost'])])
            add(['Regel',lab.RULES[q['rule']],'Experiment' if q['rule'] else 'Original'])
            add(['Profitfaktor',num(self.modstats['profit_factor']),'Gesamter Testzeitraum'])
            add(['DD-Sperre',self.modstats['halt'],'1 = Einstiegssperre ausgelöst'])
        elif j==2 and self.model() in ticks.PROFILES:
            a=self.modstats
            self.hint.config(text='Echte Ticks · 1:'+str(int(float(self.modstats['leverage'])))+' · EUR')
            for label,key,note in [
                ('Profitfaktor','profit_factor','Bruttogewinn geteilt durch Bruttoverlust'),
                ('Risikofaktor','risk_scale','Anteil am Forschungsrisiko'),
                ('Gold-Margin %','gold_margin_pct','Mittlere Margin in Prozent des Gold-Nominalwerts'),
                ('Margin begrenzend','gold_margin_binding','Positive Größenlimits vor Lotrundung'),
                ('Modulmaske','module_mask','8191 = alle Module aktiv'),
                ('Filterprofil','gate_modules',self.pick.get()),
                ('KI-Modus','k9_mode','1 Spielraum, 2 Modellmix, 3 Bestätigung, 4 nur Long erweitert'),
                ('KI-Vergleiche','k9_compared','K9-Kandidaten mit Vor- und aktuellem Monatsmodell'),
                ('KI zusätzlich','k9_added','Zusätzliche K9-Freigaben vor Positionsprüfung'),
                ('KI entfallen','k9_removed','Verworfene K9-Freigaben vor Positionsprüfung'),
                ('K11 Trendprüfung','fade_locks','Zusätzliche K11-Sicherung nach 90 Minuten bei fehlender Trendbestätigung'),
                ('K7 zweite Stufe','step_locks','Auf 0,75 R nachgezogene Stopps nach Bestätigung von 1,5 R'),
                ('Trendziel','extended_targets','Einmal verlängerte Kursziele mit engerem Stopp bei Gold'),
                ('K4/K5 Gegentrend','turn_locks','Nachgezogene Stopps bei negativer Trendbewertung nach 1,5 R'),
                ('K10 Long','long_locks','Gewinnsicherungen bei K10-Käufen nach Bestätigung von 1 R'),
                ('K4/K5 Sicherung','swing_locks','Nachgezogene Stopps nach Bestätigung von 1,5 R'),
                ('Halbe Haltedauer','half_locks','Zusätzliche Sicherungen ab der Hälfte der regulären Haltedauer'),
                ('Frühe Sicherung','fast_locks','K7-Stopps schon zwischen 0,5 und 0,75 R nachgezogen'),
                ('K7 Frühhandel','day_skips','Ausgelassene K7-Käufe ab 08 Uhr Brokerzeit'),
                ('K7 Aufwärtstrend','momentum_skips','Ausgelassene K7-Käufe bei positiver M15/H1-Bewertung'),
                ('K7 Gegentrend','countertrend_skips','Ausgelassene K7-Käufe bei negativer M15/H1-Bewertung'),
                ('K10 Bestätigung','wait_k10','Prüfungen mit aufgeschobener Gewinnsicherung bei K10 Short'),
                ('K7 Bestätigung','wait_k7','Prüfungen mit aufgeschobener Gewinnsicherung bei K7'),
                ('Frühe Signale','early_signals','Zusätzliche K6-, K8-, K9- und K11-Signale nach Handelspausen'),
                ('Signalkurs','anchor_count','Goldpositionen mit Ausstiegsschwellen auf Signalbasis'),
                ('Minutenwechsel','clock_count','Auswertungen mit dem letzten Tick der Vorminute'),
                ('Spreadfenster','waited_windows','Fünfminutengrenzen mit Wartezeit vor der Signalprüfung'),
                ('Spread erreicht','spread_recovered','Gewünschter Spread beim nächsten akzeptierten Tick'),
                ('Zeitgrenze','window_timeout','Prüfungen nach Wartezeit ohne besseren Spread'),
                ('Offenes Risiko','open_risk_checks','Risikoprüfungen mit einem verbleibenden Ausführungspuffer'),
                ('K7-Abstand','extension_skips','Abgelehnte Long-Signale über 1,5 ATR Abstand zum EMA20'),
                ('Tickverlauf','quote_minutes','Ausgewertete Positionsintervalle mit Geld- und Briefkursen'),
                ('Fehlende Kurse','quote_gaps','Intervalle ohne verwertbare Ticks'),
                ('Rangänderungen','rank_changes','Andere erste Wahl bei mehreren Goldsignalen'),
                ('K9-Sicherung','k9_locks','Angepasste Stopps nach mindestens 1,5 R'),
                ('Wiedereinstiege','second_fills','Bestätigte zweite Einstiege nach Verlust am Stop'),
                ('Positionsregel','slot_rejected','Abgelehnte zusätzliche Einstiege außerhalb von K0'),
                ('Zusatzsignale','session_signals','Minuten mit Signal ohne aktuelle M30/H4-Kerze'),
                ('Spread-Abfragen','gate_samples','Vor dem Portfolioabgleich'),
                ('Davon Ersatzwerte','gate_fallbacks','Keine gültigen Kurse in der Vorminute'),
                ('K7-Kostenprofil','research_cost_gate','1 = 7 % für Short, 0 = 5 %'),
                ('Verletzungen nach Einstieg','postfill_unknown_or_breach','Offenes Risiko, Margin oder Nominalwert'),
                ('Goldpaare','matches','C++ · gleiche Minute, Modul und Richtung'),
                ('Gleiche Ausstiegsminute','same_exit','Unter den gemeinsamen Einstiegen'),
                ('Einstiegssperren','entry_locks','Dauerhafte Sperren im Test'),
                ('Tick-Spread','fallback_count','Gold-Minuten mit Ersatz für fehlenden Balkenspread'),
                ('K9-Kandidaten','enabled_k9','An das Modell übergeben'),
                ('Laufkennung','tag','Eindeutige Zuordnung zum MT5-Bericht')]:
                value=a.get(key,'–')
                if value!='–' and key!='tag':value=num(value) if key in ('profit_factor','risk_scale','gold_margin_pct') else int(float(value))
                add([label,value,note])
        elif j==2 and self.native:
            self.hint.config(text='Originalprofil RiskModLong · Hebel 1:20')
            a=self.modstats
            for line in [
                ('Richtungsfaktor','50 % → 75 %','Nur bei weniger als 5 % Equity-Drawdown'),
                ('Vergleichspaare','Mindestens 16','Nur abgeschlossene Paare aus demselben Modul und derselben Richtung'),
                ('Freigabe','Mindestens ein Wert positiv','Ergebnis in Signalrichtung oder Vorsprung zur Gegenrichtung'),
                ('Regel aktiv',a.get('moderate_signals','–'),'Anhebungen vor Lotrundung und Portfoliogrenzen'),
                ('Mindestlot',a.get('minlot_rejects','–'),'Abgelehnte Einstiege'),
                ('Gebuchte Gebühren',eur(a.get('booked_fees',0)),'Provisionen und Gebühren laut Tester'),
                ('Swap',eur(a.get('booked_swap',0)),'Finanzierung laut Tester'),
                ('Archiv 5.000 €','+456,60 %','Sep 2025 bis 11. Dez 2026 · anderer Zeitraum und Startbetrag')]:
                add(line)
        elif j==2:
            for bot,name in BOTS.items():
                g=self.subset('folds',bot)
                a=float(g[0]['start']);b=float(g[-1]['end'])
                add([name,eur(a),eur(b),num(100*(b/a-1))+' %',int(sum(float(r['trades']) for r in g)),int(sum(float(r['wins']) for r in g)),sum(float(r['trades'])>0 for r in g)],b-a)
        elif j==3:
            for r in sorted(self.data['variants'],key=lambda a:-float(a['end'])):
                if r['stress']==str(self.stress.get()):
                    add([r['id'],r['minutes'],*['Ja' if r[k]=='1' else '–' for k in ('dynamic','add','regime','news')],int(float(r['trades'])),eur(r['end']),num(r['dd_pct'])+' %'],float(r['end'])-float(self.folds[0]['start']))
        elif j==4:
            for line in [('SNOW5 mit Puffer','+458,79 %','Archivwert, kein Ergebnis des aktuellen Tests'),('Kapital','6.000 → 33.527,65 USD','26.06.2025 bis 20.11.2026'),('Trades','336','Doppelte modellierte Kosten'),('Max. Drawdown','11,77 %','Vier Risikoüberschreitungen'),('Quelle','Wochenbericht','history_buffer.csv und Original-Engine fehlen')]:
                add(line)
        else:
            for r in rows(G,'mt5'):
                add([r['profile'],r['signals'],r['eligible'],r['minlot'],r['trades'],eur(r['end']),'0,25 %'])
        tr.yview_moveto(0)
    def cancel_wait(self):
        if self.proc!='queued':return
        self.after_cancel(self.wait_job)
        self.proc=None
        self.fields()
        self.go.config(text='Laden / testen',command=self.run)
        self.status.config(text='Warten beendet. MT5 bleibt unverändert.',fg=MUTE)

    def resume_wait(self,force):
        self.proc=None
        self.fields()
        self.go.config(text='Laden / testen',command=self.run)
        self.refresh()
        self.run(force)

    def run(self,force=False):
        if getattr(self,"v205_portfolio",False) and getattr(self,"v205_proc",None) is not None and self.v205_proc.poll() is None:
            self.status.config(text='V205-MT5-Portfoliotest läuft bereits.',fg=GOLD)
            return
        if self.proc:return
        try:
            q=self.query()
            hit=self.find(q)
            if hit is not None and not force:return self.show_record(hit)
            if not force and self.preview_range(q):return
            if (self.model() in ticks.PROFILES or self.model()=='12') and ticks.tester.terminal_open():
                self.proc='queued'
                self.fields(True)
                self.go.config(text='Warten abbrechen',state='normal',command=self.cancel_wait)
                self.status.config(text='MT5 ist geöffnet. Ultima wartet, bis das Terminal geschlossen ist. Laufende Trades beachten.',fg=GOLD)
                self.wait_job=self.after(4000,lambda:self.resume_wait(force))
                return
            lab.HOME.mkdir(exist_ok=True)
            self.dest=Path(tempfile.mkdtemp(prefix='run-',dir=lab.HOME))
            (self.dest/'request.json').write_text(lab.json.dumps(q))
            with (self.dest/'run.log').open('w') as f:
                self.proc=subprocess.Popen([sys.executable,'-m','SnowLab.lab',str(self.dest)],cwd=ROOT,stdout=f,stderr=f,env=dict(os.environ,PYTHONIOENCODING='utf-8'),creationflags=getattr(subprocess,'CREATE_NO_WINDOW',0))
        except Exception as exc:
            messagebox.showerror('Backtest',str(exc));return
        self.fields(True);self.timer=time.monotonic()
        self.status.config(text='Test läuft. Bisherige Ergebnisse bleiben sichtbar.',fg=GOLD)
        self.after(250,self.poll)
    def poll(self):
        rc=self.proc.poll()
        if rc is None:
            self.go.config(text=f'Test · {int(time.monotonic()-self.timer)} s')
            self.after(350,self.poll);return
        self.proc=None;self.fields();self.go.config(text='Laden / testen')
        self.refresh()
        for i,(_,p,q,source) in enumerate(self.records):
            if not rc and p==self.dest:return self.show_record(i)
        self.status.config(text='Test fehlgeschlagen. Kein neuer Eintrag.',fg=RED)
        tail=(self.dest/'run.log').read_text(encoding='utf8',errors='replace')[-650:]
        if 'MT5 ist geöffnet' in tail:
            self.status.config(text='MT5 wurde inzwischen geöffnet. Einen freien Tester abwarten oder den gespeicherten Test laden.',fg=GOLD)
            return
        messagebox.showerror('Backtest',tail+'\n'+str(self.dest))
    def destroy(self):
        for key in ('timer_id','lift_job','wait_job'):
            job=self.__dict__.get(key)
            if job:self.after_cancel(job)
        super().destroy()
    def close(self):
        if self.proc=='queued':self.cancel_wait()
        if self.proc and not messagebox.askyesno('Laufender Test','Der Test läuft im Hintergrund weiter. Fenster schließen?'):return
        self.destroy()

if __name__=='__main__':
    import argparse
    parser=argparse.ArgumentParser(description='Ultima mit einem gespeicherten MT5-Profil öffnen')
    parser.add_argument('profil',nargs='?',choices=[*ticks.PROFILES,'Konto100','Zeitraeume','Schutz','Adaptiv','Selektiv','Dynamik','Quartale','Kapital','Sparplan','Strategien','Balance','Wochencheck','Einstiege','Jahrescheck','V205','PerfectEntry'],default='Strategien')
    profile=parser.parse_args().profil
    app=App({'PerfectEntry':'Confirm9','V205':'Confirm9','Jahrescheck':'Confirm9','Einstiege':'Confirm9','Strategien':'Confirm9','Wochencheck':'Confirm9','Balance':'Confirm9','Kapital':'Confirm9','Dynamik':'Confirm9','Quartale':'Confirm9','Adaptiv':'Confirm9','Selektiv':'Confirm9','Schutz':'Confirm9','Sparplan':'Confirm9','Konto100':'Close10','Zeitraeume':'Fade'}.get(profile,profile))
    if profile not in ticks.PROFILES:app.after_cancel(app.lift_job)
    if profile=='PerfectEntry':app.after_idle(lambda:os.startfile(ROOT/'SnowLab/PerfectEntry/report.html'))
    if profile=='V205':
        from SnowLab.V205 import view as learning_view
        app.after_idle(lambda:learning_view.open_view(app))
    if profile=='Jahrescheck':
        from SnowLab import phase_view
        app.after_idle(lambda:phase_view.open_view(app))
    if profile=='Einstiege':
        from SnowLab import compass_view
        app.after_idle(lambda:compass_view.open_view(app))
    if profile=='Strategien':app.after_idle(lambda:catalog.library(app))
    if profile in ('Balance','Wochencheck'):app.after_idle(lambda:catalog.weekly(app))
    if profile=='Kapital':app.after_idle(lambda:studio.capital_view(app))
    if profile=='Quartale':app.after_idle(lambda:studio.quarters(app))
    if profile in ('Schutz','Adaptiv','Selektiv','Dynamik'):app.after_idle(lambda:studio.overview(app))
    if profile=='Sparplan':app.after_idle(lambda:studio.plan(app))
    if profile=='Zeitraeume':app.after_idle(app.period_tests)
    if profile=='Konto100':
        app.set_dates(*lab.FULL)
        app.cap.set('100')
        app.match()
        app.after_idle(app.small_account)
    app.mainloop()
