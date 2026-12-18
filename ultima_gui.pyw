"""Ultima desktop dashboard. Offline research only."""
import csv, datetime as dt, math, os, subprocess, sys, tempfile
import time
import tkinter as tk
from tkinter import ttk, messagebox
from pathlib import Path


ROOT=Path(__file__).resolve().parent
G=ROOT/'BotLab'
R=ROOT/'RiskModerate'
MOD='SNOW5 R12 · Moderate (MT5)'
BOTS={'Snow5':'SNOW5 · 5 Module (Replay)','R2':'SNOW5 R2 · Signal-Replay','V16':'V16 · Snowball','Hybrid':'V20 · Hybrid','Turbo':'V20 · Turbo','Gold':'GoldWF · 96 Varianten'}
BG='#0c131d'; PANEL='#141f2e'; LINE='#27364a'; TEXT='#eff4fc'
MUTE='#a2b3c9'; GREEN='#5ae2bb'; RED='#ff8993'; GOLD='#f6c56a'
def num(x):
    return f'{float(x):,.2f}'.translate(str.maketrans(',.','.,'))
def eur(x): return num(x)+' €'
def rows(folder,name):
    with (folder/(name+'.csv')).open(encoding='utf-8-sig',newline='') as f:
        return list(csv.DictReader(f))

class App(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title('Ultima Tradebot   |   R12 Moderate · Bot-Labor')
        self.geometry('1160x684+40+12')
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
        head=self.bar(BG,13)
        self.label(head,'▟',GREEN,20).pack(side='left')
        self.label(head,'  ULTIMA',TEXT,17,True).pack(side='left')
        self.label(head,'    /    Bot-Labor   /   Strategieprüfung',MUTE,11).pack(side='left')
        self.label(head,'  ●   SIMULATION   ·   KEIN ECHTGELD  ',GOLD,9,True).pack(side='right')
        controls=self.bar(PANEL,0)
        self.label(controls,'Start  €',MUTE).pack(side='left',padx=12)
        self.cap=tk.StringVar(value='100')
        self.field=tk.Entry(controls,textvariable=self.cap,bg=BG,fg=TEXT,insertbackground=TEXT,relief='flat',font=('Segoe UI',12),width=10,justify='center')
        self.field.pack(side='left',ipady=5)
        self.field.bind('<Return>',lambda e:self.run() if self.proc is None else None)
        self.go=self.button(controls,'6 Bots testen',self.run,True)
        self.go.pack(side='left',padx=12,pady=10)
        self.pick=ttk.Combobox(controls,values=[*BOTS.values(),MOD],state='readonly',width=28,font=('Segoe UI',10))
        self.pick.current(0)
        self.pick.pack(side='left',padx=5,ipady=4)
        self.pick.bind('<<ComboboxSelected>>',self.select_bot)
        self.native=False
        self.modfolder=R/'archive'
        self.archive=tk.BooleanVar()
        self.archivebtn=tk.Checkbutton(controls,text='Archiv 5.000 €',variable=self.archive,command=self.select_bot,bg=PANEL,fg=TEXT,activebackground=PANEL,activeforeground=GREEN,selectcolor=BG,font=('Segoe UI',10),cursor='hand2')
        self.stress=tk.BooleanVar();self.guard=tk.BooleanVar()
        for title,var in [('Kostenstress',self.stress),]:
            self.stressbox=tk.Checkbutton(controls,text=title,variable=var,command=self.render,bg=PANEL,fg=TEXT,activebackground=PANEL,activeforeground=GREEN,selectcolor=BG,font=('Segoe UI',10),cursor='hand2')
            self.stressbox.pack(side='left',padx=6)
        self.guardbtn=tk.Checkbutton(controls,text='Profitfilter',variable=self.guard,command=self.render,bg=PANEL,fg=TEXT,activebackground=PANEL,activeforeground=GREEN,selectcolor=BG,font=('Segoe UI',10))
        self.button(controls,'Dateien ↗',lambda:os.startfile(self.modfolder if self.native else self.folder)).pack(side='right',padx=10)
        cards=self.bar(BG,11)
        self.values=[]
        for i,k in enumerate(['Endkapital','Nettoergebnis','Trades','Trefferquote','Aktive Monate']):
            cards.columnconfigure(i,weight=1,uniform='cards')
            box=tk.Frame(cards,bg=PANEL);box.grid(row=0,column=i,sticky='ew',padx=(0,9 if i<4 else 0))
            self.label(box,k,MUTE,9).pack(anchor='w',padx=14,pady=(8,0))
            v=self.label(box,'–',TEXT,16,True);v.pack(anchor='w',padx=14,pady=(0,8));self.values.append(v)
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
        dirs=[G/'local',*(G/'local').glob('gui-*')]
        for folder in sorted(dirs,key=lambda d:(d/'folds.csv').stat().st_mtime if (d/'folds.csv').exists() else 0,reverse=True)+[G/'reference']:
            try:
                self.load(folder);break
            except (OSError,ValueError,KeyError,IndexError):continue
        candidates=[d for d in [R/'reference',*(R/'local').glob('gui-*')] if (d/'summary.csv').is_file()]
        self.latest=R/'archive'
        if candidates:
            self.latest=max(candidates,key=lambda d:(d/'summary.csv').stat().st_mtime)
        if (self.latest/'summary.csv').is_file():
            self.pick.current(len(BOTS))
            self.select_bot()
        self.after(350,self.lift)
    def choose_row(self,event):
        item=self.tree.identify_row(event.y)
        if item and self.tab==2 and not self.native:
            self.pick.current(self.tree.index(item))
            self.tab=0
            self.render()
    def bar(self,bg,y):
        f=tk.Frame(self,bg=bg);f.pack(fill='x',padx=22,pady=y);return f
    def label(self,parent,text,color,size=10,bold=False):
        return tk.Label(parent,text=text,bg=parent['bg'],fg=color,font=('Segoe UI',size,'bold' if bold else 'normal'))
    def button(self,parent,text,fn,primary=False):
        return tk.Button(parent,text=text,command=fn,bg=GREEN if primary else LINE,fg=BG if primary else TEXT,relief='flat',activebackground=GOLD,activeforeground=BG,font=('Segoe UI',10,'bold'),cursor='hand2',padx=12,pady=4)
    def load(self,folder):
        if folder!=G/'reference' and not (folder/'summary.csv').is_file():raise ValueError('Unvollständige Ausgabe')
        data={k:rows(folder,k) for k in ('folds','trades','training')}
        gold=folder/'gold' if (folder/'gold').is_dir() else ROOT/'GoldWF'/'reference'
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
        self.status.config(text='Python-Simulation   •   '+str(folder.relative_to(ROOT))+'   •   SNOW5 mit fünf Modulen ist eine Annäherung.',fg=MUTE)
    def select_bot(self,event=None):
        self.native=self.pick.get()==MOD
        self.tab=0
        self.go.config(text='MT5 testen' if self.native else '6 Bots testen')
        if not self.native:
            self.archive.set(False)
            self.archivebtn.pack_forget()
            self.stressbox.pack(side='left',padx=6)
        else:
            self.stressbox.pack_forget()
            self.archivebtn.pack(side='left',padx=6)
            if self.latest==R/'archive':self.archive.set(True)
            self.modfolder=R/'archive' if self.archive.get() else self.latest
        self.period.config(text='SEP 2025 – 11. DEZ 2026    /    EUR' if self.archive.get() else 'DEZ 2025 – OKT 2026    /    EUR')
        for j,title in enumerate(['Monate','Trades','R12-Regel','GoldWF 96','Archiv 458,79 %','MT5-Ticks'] if self.native else ['Monate','Trades','Vergleich','GoldWF 96','Archiv 458,79 %','MT5-Ticks']):
            self.tabs[j].config(text=title)
            if self.native and j>=3:self.tabs[j].pack_forget()
            elif not self.tabs[j].winfo_manager():self.tabs[j].pack(side='left',padx=(0,6))
        if self.native:
            self.guardbtn.pack_forget()
            self.modstats=rows(self.modfolder,'summary')[0]
            self.cap.set(str(float(self.modstats['initial_deposit'])).replace('.',','))
            self.status.config(text=('Archiv 5.000 €   •   Testzeitraum bei Neustart per MT5-Taste = Dez 2025 – Okt 2026' if self.archive.get() else 'Original R12 RiskModerate   •   MT5-Strategietest   •   Kein Livehandel   •   Fester Zeitraum'),fg=MUTE)
        else:
            self.cap.set(str(float(self.data['folds'][0]['start'])).replace('.',','))
            self.status.config(text='Python-Simulation   •   Walk-Forward   •   SNOW5 mit fünf Modulen ist eine Annäherung.',fg=MUTE)
        self.render()

    def moderate(self):
        self.bot='Moderate'
        a=self.modstats
        start=cash=float(a['initial_deposit'])
        self.trades=[]
        self.folds=[]
        deals=rows(self.modfolder,'trades')
        months=(['2025-%02d'%i for i in range(9,13)]+['2026-%02d'%i for i in range(1,13)]) if self.archive.get() else ['2025-12']+['2026-%02d'%i for i in range(1,11)]
        for m in months:
            first=peak=cash
            dd=0
            trades=[r for r in deals if r['exit'][:7]==m]
            for r in trades:
                cash+=float(r['net'])
                self.trades.append(dict(r,balance=cash))
                peak=max(cash,peak)
                dd=max(dd,100*(1-cash/peak))
            self.folds.append(dict(month=m,option='Moderat',start=first,end=cash,trades=len(trades),dd=dd))
        n=len(deals)
        if abs(start+float(a['profit'])-cash)>.02:raise ValueError('Unvollständige Monatsdaten')
        hit=num(100*sum(float(r['net'])>0 for r in deals)/n)+' %' if n else '–'
        for i,(v,x) in enumerate(zip(self.values,[eur(cash),eur(cash-start),str(n),hit,str(sum(bool(r['trades']) for r in self.folds))+' / '+str(len(months))])):
            v.config(text=x,fg=(RED if cash<start else GREEN if cash>start else TEXT) if i==1 else TEXT)
        self.subtitle.config(text='R12 Moderate   ·   Start '+eur(start)+'   ·   Rendite '+num(100*(cash/start-1))+' %   ·   Equity-Drawdown '+num(a['equity_dd_pct'])+' %')
        self.plot();self.table(self.tab)

    def subset(self,key,bot):
        return [r for r in self.data[key] if r['bot']==bot and r['stress']==str(self.stress.get()) and (bot!='Gold' or r['policy']==('guarded' if self.guard.get() else 'best'))]
    def render(self):
        if self.native:return self.moderate()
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
        first=dt.datetime.strptime(self.folds[0]['month'],'%Y-%m')
        last=dt.datetime(2026,12,12) if self.archive.get() else dt.datetime(2026,11,1)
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
            c.create_text(x(t),148,text=name,fill=MUTE,font=('Segoe UI',9))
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
        if not hasattr(self,'points'):return
        c=self.canvas;c.delete('cursor')
        pts=[p for p in self.points if p[0]<=e.x]
        _,yy,t,v=pts[-1] if pts else self.points[0]
        c.create_line(e.x,6,e.x,132,fill=MUTE,dash=(3,3),tags='cursor')
        c.create_text(e.x+8 if e.x<600 else e.x-8,20,text=t.strftime('%d.%m.%Y')+'   '+eur(v),anchor='w' if e.x<600 else 'e',fill=TEXT,font=('Segoe UI',10,'bold'),tags='cursor')
    def table(self,j):
        self.tab=j
        for i,b in enumerate(self.tabs):b.config(bg=GREEN if i==j else LINE,fg=BG if i==j else TEXT)
        tr=self.tree;tr.delete(*tr.get_children())
        headers=['Monat|Option|Start|Ende|Netto|Trades|Monats-DD','Einstieg|Ausstieg|Netto|Saldo','Modell|Start|Ende|Rendite|Trades|Gewinner|Aktive Monate','ID|Minuten|Dynamisch|Zusatz|Phase|News|Trades|Ende|DD','Historische Angabe|Wert|Einordnung','R2-Maske|Signale|Zulässig|Unter Mindestlot|Trades|Saldo|Risikolimit']
        if self.native:
            headers[1]='Einstieg|Ausstieg|Symbol|Modul|Lot|Netto|Saldo'
            headers[2]='Kennzahl|Wert|Bedeutung'
        cols=headers[j].split('|')
        tr.configure(columns=cols)
        for i,k in enumerate(cols):
            tr.column(k,width=390 if self.native and j==2 and i==2 else 220 if j==2 and i==0 else 420 if j==4 and i==2 else 95,anchor='center',minwidth=55)
            tr.heading(k,text=k)
        def add(vals,net=0):
            tr.insert('','end',values=vals,tags=('loss' if net<0 else 'profit' if net>0 else 'neutral',))
        self.hint.config(text=['DD je Testmonat · SNOW5 nur geschlossene Trades','Neueste Ausführung zuerst','Doppelklick öffnet das Modell','GoldWF · feste Regeln','Historischer Bericht · keine Reproduktion','Separate MT5-Prüfung · fest 100 €'][j])
        if j==0:
            self.hint.config(text={'Moderate':'Monats-DD nach Abschlüssen','Snow5':'Option = Risikoteil · DD nach Abschlüssen','R2':'Risikoanteil · Signal-Replay','V16':'Option = Filter-Nr.','Hybrid':'Option = Risikofaktor','Turbo':'6 mit Schutz · 0 ohne Schutz','Gold':'Option = Varianten-ID'}[self.bot])
            for r in self.folds:
                d=float(r['end'])-float(r['start'])
                add([r['month'],r['option'],eur(r['start']),eur(r['end']),eur(d),int(float(r['trades'])),num(r['dd'])+' %'],d)
        elif j==1:
            for r in reversed(self.trades):
                extra=[r['symbol'],'K'+r['module'],r['lots']] if self.native else []
                add([r['entry'][:16],r['exit'][:16],*extra,eur(r['net']),eur(r['balance'])],float(r['net']))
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
    def run(self):
        if self.proc:
            if not self.native:
                self.proc.terminate();self.cancelled=True
            return
        try:
            cap=float(self.cap.get().strip().replace(',','.'))
            if not math.isfinite(cap) or cap<=0:raise ValueError
        except ValueError:
            messagebox.showerror('Startkapital','Bitte einen positiven Eurobetrag eingeben.');return
        engine=R if self.native else G
        if self.native and round(cap,2)!=cap:
            messagebox.showerror('Startkapital','Bitte höchstens zwei Nachkommastellen eingeben.');return
        (engine/'local').mkdir(exist_ok=True)
        self.dest=Path(tempfile.mkdtemp(prefix='gui-',dir=engine/'local'))
        self.timer=time.monotonic()
        self.cancelled=False
        with (self.dest/'run.log').open('w') as f:
            self.proc=subprocess.Popen([sys.executable,str(engine/'run.py'),'--capital',str(cap),'--out',str(self.dest)],cwd=ROOT,stdout=f,stderr=f,env=dict(os.environ,PYTHONIOENCODING='utf-8'),creationflags=subprocess.CREATE_NO_WINDOW)
        self.archivebtn.config(state='disabled')
        self.pick.config(state='disabled')
        self.go.config(text='MT5 läuft …' if self.native else 'Abbrechen',bg=GOLD,state='disabled' if self.native else 'normal')
        self.field.config(state='disabled')
        self.status.config(text=('MT5-Ticktest läuft für ' if self.native else 'Teste sechs Python-Modelle für ')+eur(cap)+' … Bisherige Ergebnisse bleiben sichtbar.',fg=GOLD)
        self.after(200,self.poll)
    def poll(self):
        rc=self.proc.poll()
        if rc is None:
            elapsed=int(time.monotonic()-self.timer)
            if self.native:self.go.config(text=f'MT5   {elapsed//60:02d}:{elapsed%60:02d}')
            self.after(350,self.poll)
            return
        self.archivebtn.config(state='normal')
        self.proc=None;self.pick.config(state='readonly');self.go.config(text='MT5 testen' if self.native else '6 Bots testen',bg=GREEN,state='normal');self.field.config(state='normal')
        if self.cancelled:self.status.config(text='Abgebrochen. Bisherige Ergebnisse bleiben sichtbar.');return
        try:
            if rc:
                tail=(self.dest/'run.log').read_text(encoding='utf8',errors='replace').strip().splitlines()
                raise ValueError((tail[-1] if tail else 'Test wurde nicht abgeschlossen.')+'\n\nProtokoll: '+str(self.dest/'run.log'))
            if self.native:
                self.latest=self.dest
                self.archive.set(False)
                self.select_bot()
            else:self.load(self.dest)
        except Exception as e:
            self.status.config(text='Fehler beim Test. Bisherige Ergebnisse bleiben sichtbar.',fg=RED)
            messagebox.showerror('Backtest',str(e))
    def close(self):
        if self.proc and self.native and not messagebox.askyesno('MT5-Test läuft','Das Schließen lässt den lokalen Test im Hintergrund weiterlaufen. Fenster schließen?'):return
        if self.proc and not self.native:self.proc.terminate()
        self.destroy()

if __name__=='__main__':
    App().mainloop()
