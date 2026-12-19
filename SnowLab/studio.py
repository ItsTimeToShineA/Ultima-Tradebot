"""Views for the MT5 trade journal and monthly funding simulator."""
import tkinter as tk
from tkinter import ttk,messagebox
import subprocess,sys,os
from . import lab,desk,shield
BG='#09121f';CARD='#101f31';LINE='#223750';INK='#eaf2ff';SUB='#a2b7ce'
UP='#48dfba';DOWN='#ff798b';BLUE='#77b6ff';AMBER='#ffc574'

def fmt(v):return f'{float(v):,.2f}'.translate(str.maketrans(',.','.,'))
def band(parent):
    f=tk.Frame(parent,bg=CARD)
    f.pack(fill='x',padx=18,pady=5)
    return f
def text(f,s,color=INK,size=10):
    l=tk.Label(f,text=s,bg=f['bg'],fg=color,font=('Segoe UI',size,'bold' if size>10 else 'normal'))
    l.pack(side='left',padx=7,pady=6)
    return l

def journal(app,p,index=-1,unit='€'):
    stats,trades,months,paid,balance=desk.load(p)
    if not trades:return messagebox.showinfo('Journal','Keine abgeschlossenen Trades.')
    win=tk.Toplevel(app,bg=BG)
    win.geometry('1160x740')
    win.minsize(910,610)
    win.title('Ultima   /   Trade-Journal   ·   '+p.name)
    bar=band(win)
    current=tk.IntVar(value=index%len(trades))
    title=text(bar,'',INK,12)
    def step(n):
        current.set((current.get()+n)%len(trades))
        draw()
    for caption,n in [('Weiter  →',1),('←  Zurück',-1)]:
        app.button(bar,caption,lambda n=n:step(n)).pack(side='right',padx=4)
    win.bind('<Left>',lambda e:step(-1))
    win.bind('<Right>',lambda e:step(1))
    detail=text(band(win),'')
    legend=band(win)
    for label,color in [('M5   ·   Brokerzeit',INK),('SMA 20',BLUE),('SMA 50',AMBER),('Widerstand / Unterstützung · 24 vorherige Kerzen',SUB),('SL / TP beim Einstieg',SUB)]:text(legend,label,color,9)
    c=tk.Canvas(win,bg=CARD,highlightthickness=0)
    c.pack(fill='both',expand=True,padx=18,pady=4)
    hover=text(band(win),'',SUB)
    foot=band(win)
    w,l=desk.streaks(t['net'] for t in trades)
    text(foot,f"Max. Equity-DD   {fmt(stats['equity_dd_pct'])} %",DOWN)
    text(foot,f'Längste Gewinnserie   {w}',UP)
    text(foot,f'Längste Verlustserie   {l}',DOWN)
    text(foot,'Mausrad zum Zoomen   ·   Linien dienen der Analyse',SUB,9)
    span=48
    def draw(event=None):
        c.delete('all')
        i=current.get()
        t=trades[i]
        title.config(text=f"{i+1} / {len(trades)}     {t['symbol']}   {t['side']}    ·    {desk.strategy(t['module'])}    ·    {fmt(t['net'])} {unit}",fg=UP if t['net']>0 else DOWN)
        detail.config(text=f"Entry   {t['entry']}   @ {fmt(t['price'])}      →      Exit   {t['exit']}   @ {fmt(t['close'])}       ·       {t['lots']} Lot       ·       SL {fmt(t['sl']) if t['sl'] else '–'}    TP {fmt(t['tp']) if t['tp'] else '–'}")
        data,a,b,levels=desk.window(t,span)
        c.unbind('<Motion>')
        hover.config(text='Maus über eine Kerze bewegen für Zeit und Kurswerte')
        if not data:
            c.create_text(35,60,anchor='w',text='Keine archivierten M5-Kerzen für diese Ausführung.',fill=SUB)
            return
        if data[b][1] is None:
            hover.config(text='Letzte M5-Kerze fehlt. Exit separat aus dem Ausführungsbericht.')
            c.create_text(18,12,anchor='w',text='Exit ohne M5-Kerze',fill=AMBER)
        width=c.winfo_width()-140
        height=c.winfo_height()-86
        if width<100 or height<60:return
        dx=width/len(data)
        vals=[v for r in data for v in r[1:] if v is not None]+[t['price'],t['close']]+[t[k] for k in ('sl','tp') if t[k]]
        if levels:vals.extend(levels)
        hi,lo=max(vals),min(vals)
        x=lambda j:20+(j+.5)*dx
        y=lambda price:40+height*(hi-price)/max(.01,hi-lo)
        c.create_rectangle(x(a)-dx/2,23,x(b)+dx/2,height+54,fill='#182e44',outline='')
        for j in range(6):
            v=lo+(hi-lo)*j/5
            c.create_line(16,y(v),width+22,y(v),fill=LINE)
            c.create_text(width+32,y(v),text=fmt(v),anchor='w',fill=SUB)
        for j,r in enumerate(data):
            stamp,o,h,l,close,*_=r
            if o is None:continue
            color=UP if close>=o else DOWN
            c.create_line(x(j),y(h),x(j),y(l),fill=color)
            c.create_line(x(j),y(o),x(j),y(close)+(.7 if o==close else 0),width=max(1,dx*.64),fill=color)
            if j%max(1,len(data)//7)==0 and j<len(data)-3:
                c.create_text(x(j)+12,height+68,text=lab.stamp(stamp)[5:16],fill=SUB,font=('Segoe UI',8))
        for col,color in [(5,BLUE),(6,AMBER)]:
            pts=[v for j,r in enumerate(data) if r[col]!=None for v in (x(j),y(r[col]))]
            if len(pts)>=4:c.create_line(*pts,fill=color,width=1.6)
        for name,v,color,start,end in [('Widerstand',levels[0] if levels else 0,AMBER,16,x(a)),('Unterstützung',levels[1] if levels else 0,BLUE,16,x(a)),('SL',t['sl'],DOWN,x(a),width+20),('TP',t['tp'],UP,x(a),width+20)]:
            if v:
                c.create_line(start,y(v),end,y(v),dash=(5,4),fill=color)
                c.create_text(start+4,y(v)-9,anchor='w',text=name+'  '+fmt(v),fill=color)
        for name,j,v,color,yy in [('ENTRY',a,t['price'],BLUE,12),('EXIT',b,t['close'],AMBER,height+53)]:
            xx=x(j)
            c.create_line(xx,yy,xx,y(v),fill=color,dash=(3,3))
            c.create_oval(xx-5,y(v)-5,xx+5,y(v)+5,fill=color,outline=BG)
            c.create_text(min(width+24,max(29,xx)),yy,text=name,fill=color,font=('Segoe UI',9,'bold'))
        def move(e):
            j=max(0,min(len(data)-1,int((e.x-20)/dx)))
            r=data[j]
            c.delete('cursor')
            c.create_line(x(j),22,x(j),height+48,fill=SUB,dash=(2,4),tags='cursor')
            hover.config(text=lab.stamp(r[0])+'      '+'      '.join(k+'  '+fmt(v) for k,v in zip(('Open','High','Low','Close','SMA 20','SMA 50'),r[1:]) if v!=None))
        c.bind('<Motion>',move)
    def zoom(e):
        nonlocal span
        span=max(15,min(180,span+(-10 if e.delta>0 else 10)))
        draw()
    c.bind('<Configure>',draw)
    c.bind('<MouseWheel>',zoom)
    return win


def overview(app):
    win=tk.Toplevel(app,bg=BG)
    win.title('Ultima   /   Risikoprüfung')
    win.geometry('1110x540')
    text(band(win),'V203    /    Schutzvariante     ·     35 % Risikoanteil    ·    K4 und K5 aus    ·    K9 Bestätigung',INK,13)
    text(band(win),'Je 5.000 Startkapital   ·   MT5 1:100   ·   100 % echte Ticks   ·   Doppelklick öffnet das Journal',SUB)
    cols=['Profil','Von','Bis','Saldo','Rendite','Max. DD','Trades','Win-Serie','Loss-Serie','Sperren']
    tree=ttk.Treeview(win,columns=cols,show='headings',height=8)
    tree.pack(fill='x',padx=18,pady=8)
    for k in cols:
        tree.heading(k,text=k)
        tree.column(k,width=132 if k in ('Profil','Saldo') else 92,anchor='center')
    paths={}
    for name in ('Winter','Sommer','Referenz','Kontrolle'):
        cases=[('Schutz',shield.ROOT/name)]
        if name=='Kontrolle':cases.insert(0,('Basis',shield.ROOT/'GoldBasis'))
        else:
            base=desk.ROOT/'archive/Confirm9' if name=='Referenz' else desk.ROOT/'Zeitraeume/Fade'/('Vorperiode' if name=='Winter' else 'Sommer2025')
            cases.insert(0,('Confirm9' if name=='Referenz' else 'Fade',base))
        for label,p in cases:
            unit='USD' if name=='Kontrolle' else '€'
            a,t,m,c,b=desk.load(p)
            v=lab.return_pct(a['profit'])
            key=tree.insert('','end',values=[label if unit=='€' else label+' · Gold',*shield.WINDOWS[name],fmt(b)+' '+unit,fmt(v)+' %',fmt(a['equity_dd_pct'])+' %',len(t),*desk.streaks(x['net'] for x in t),int(a['entry_locks'])],tags=('up' if v>0 else 'down',))
            paths[key]=(p,unit)
    tree.tag_configure('up',foreground=UP)
    tree.tag_configure('down',foreground=DOWN)
    def open_case(e):
        key=tree.identify_row(e.y)
        if key in paths:journal(app,paths[key][0],unit=paths[key][1])
    tree.bind('<Double-1>',open_case)
    for note in ['2025 war K9 noch inaktiv. Die beiden Starttermine wurden zur Entwicklung verwendet und überschneiden sich.',
                 '2024 ist ein separater Goldtest in USD ohne K0, K1, K2 und K12. Für das vollständige EUR-Portfolio fehlen Fremdmarktticks.',
                 'Die Schutzvariante reduziert die Verluste 2025, kostet aber Rendite im Referenzlauf. Keine Live-Freigabe.']:
        text(band(win),note,SUB,9)
    return win

def plan(app):
    win=tk.Toplevel(app,bg=BG)
    win.title('Ultima   /   Sparplan im MT5-Tester')
    win.geometry('1120x670')
    text(band(win),'Einzahlungen & Zinseszins    /    MT5  1:100    ·    Simulation',INK,14)
    bar=band(win)
    model=ttk.Combobox(bar,values=['Schutz','Confirm9','Fade','Close10'],state='readonly',width=11)
    model.current(0)
    model.pack(side='left',padx=8)
    fields=[]
    for label,default in zip(('Start €','Monatlich €','Von','Bis'),('100','100',*lab.FULL)):
        text(bar,label,SUB)
        entry=ttk.Entry(bar,width=12)
        entry.insert(0,default)
        entry.pack(side='left')
        fields.append(entry)
    text(band(win),'Ab dem zweiten Kalendermonat am ersten verfügbaren Testtag. MT5 berücksichtigt Guthaben und Erträge bei der nächsten Positionsgröße.',SUB,9)
    msg=text(band(win),'',AMBER,10)
    totals=text(band(win),'',INK,12)
    cv=tk.Canvas(win,bg=CARD,height=126,highlightthickness=0)
    cv.pack(fill='x',padx=18)
    cols=['Monat','Anfang €','Einzahlung €','Handelsergebnis €','Endsaldo €','Kapital gesamt €']
    holder=band(win)
    tree=ttk.Treeview(holder,columns=cols,show='headings',height=8)
    sb=ttk.Scrollbar(holder,command=tree.yview)
    sb.pack(side='right',fill='y')
    tree.configure(yscrollcommand=sb.set)
    tree.pack(fill='both',expand=True)
    for k in cols:
        tree.heading(k,text=k)
        tree.column(k,width=140,anchor='center')
    def show(p,args):
        a,t,m,c,b=desk.load(p)
        tree.delete(*tree.get_children())
        invested=0
        points=[]
        for month,values in m.items():
            invested+=values[1]
            tree.insert('','end',values=[month,*map(fmt,values),fmt(invested)])
            points.append((float(values[-1]),float(invested)))
        totals.config(text=f"Saldo   {fmt(b)} €      ·      Eingezahlt   {fmt(c)} €      ·      Netto   {fmt(b-c)} €      ·      Max. Equity-DD   {fmt(a['equity_dd_pct'])} %")
        msg.config(text=f"{args[0]}    /    {args[3]} – {args[4]}    ·    Start {fmt(args[1])} €    ·    Rate {fmt(args[2])} €    ·    {len(t)} Trades")
        launch.config(command=lambda:journal(app,p),state='normal')
        def plot(e=None):
            cv.delete('all')
            size=cv.winfo_width()-55
            low=min(0,min(min(r) for r in points))
            high=max(1,max(max(r) for r in points))
            for col,color,label in [(0,UP,'Endsaldo'),(1,BLUE,'Einzahlungen kumuliert')]:
                cv.create_text(24+col*130,14,anchor='w',fill=color,text=label)
                pts=[]
                for i,r in enumerate(points):
                    x=24+i*size/max(1,len(points)-1)
                    y=110-80*(r[col]-low)/(high-low)
                    pts.extend([x,y])
                    cv.create_oval(x-3,y-3,x+3,y+3,fill=color,outline='')
                if len(pts)>2:cv.create_line(*pts,fill=color,width=2)
        cv.bind('<Configure>',plot)
        plot()
    def start():
        try:
            args=desk.request(model.get(),*[e.get().strip() for e in fields])
            p=desk.cached(args)
            if p:return show(p,args)
            if app.proc or desk.tester.terminal_open():raise ValueError('Vor einem neuen Test MT5 schließen und laufende Tests abwarten.')
            proc=subprocess.Popen([sys.executable,'-m','SnowLab.desk',*args],cwd=lab.ROOT,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,encoding='utf8',env=dict(os.environ,PYTHONUTF8='1'),creationflags=getattr(subprocess,'CREATE_NO_WINDOW',0))
        except Exception as exc:return messagebox.showerror('Sparplan',str(exc),parent=win)
        btn.config(state='disabled')
        launch.config(state='disabled')
        model.config(state='disabled')
        for field in fields:field.config(state='disabled')
        msg.config(text='MT5 berechnet den neuen Plan. Bis zum Abschluss bleiben die bisherigen Werte sichtbar.')
        def done():
            if proc.poll() is None:return app.after(500,done)
            log=proc.communicate()[0]
            if not win.winfo_exists():return
            btn.config(state='normal')
            model.config(state='readonly')
            for field in fields:field.config(state='normal')
            p=desk.cached(args)
            if proc.returncode or not p:
                msg.config(text='Berechnung fehlgeschlagen. Bisherige Werte unverändert.')
                return messagebox.showerror('MT5',log[-600:],parent=win)
            show(p,args)
        app.after(500,done)
    btn=app.button(bar,'Laden / testen',start,True)
    btn.pack(side='left',padx=10)
    launch=app.button(bar,'Journal',lambda:None)
    launch.pack(side='left')
    args=desk.request('Schutz',100,100,*lab.FULL)
    p=desk.cached(args)
    if p:show(p,args)
    else:launch.config(state='disabled')
    return win
