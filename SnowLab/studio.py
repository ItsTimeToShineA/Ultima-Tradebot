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
    mode=text(bar,'',AMBER,10)
    def show_means():
        from . import phase_view
        trade=trades[current.get()]
        phase_view.means(app,trade['symbol'],trade['t'])
    app.button(bar,'SMA / EMA',show_means).pack(side='right',padx=4)
    def step(n):
        current.set((current.get()+n)%len(trades))
        draw()
    for caption,n in [('Weiter  →',1),('←  Zurück',-1)]:
        app.button(bar,caption,lambda n=n:step(n)).pack(side='right',padx=4)
    win.bind('<Left>',lambda e:step(-1))
    win.bind('<Right>',lambda e:step(1))
    detail=text(band(win),'')
    path_info=text(band(win),'',SUB,9)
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
        if stats.get('recovery_brake'):mode.config(text={'Reduziert':'Risiko 20 %','Aufbau':'Risiko 50 %'}.get(t['mode'],'Normalrisiko'))
        detail.config(text=f"Entry   {t['entry']}   @ {fmt(t['price'])}      →      Exit   {t['exit']}   @ {fmt(t['close'])}       ·       {t['lots']} Lot       ·       SL {fmt(t['sl']) if t['sl'] else '–'}    TP {fmt(t['tp']) if t['tp'] else '–'}")
        path=desk.excursions(t)
        if path:
            best,worst,gross,giveback=path
            path_info.config(text=f'M5-Bid-Schätzung in Stopabständen   ·   Hoch im Trade {fmt(best)}   ·   Tief {fmt(worst)}   ·   Exit brutto {fmt(gross)}   ·   Vom Hoch abgegeben {fmt(giveback)}')
        else:path_info.config(text='Für die Wegmessung fehlt eine vollständige M5-Kerze zwischen Einstieg und Ausstieg oder der ursprüngliche Stopp.')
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


def capital_view(app):
    from . import capital
    win=tk.Toplevel(app,bg=BG)
    win.title('Ultima   /   Startkapital')
    win.geometry('1120x665')
    text(band(win),'Dynamik    /    Startkapital ohne Nachzahlungen    ·    7 Quartale    ·    MT5 1:100',INK,13)
    def table(labels,height):
        tree=ttk.Treeview(win,columns=labels,show='headings',height=height)
        tree.pack(fill='x',padx=18,pady=5)
        for k in labels:
            tree.column(k,anchor='center',width=100)
            tree.heading(k,text=k)
        return tree
    top=table(['Start €','Ø Netto €','Median €','Minimum €','Maximum €','Verlustquartale','Ohne Trades','Max. DD'],3)
    detail=table(['Quartal','100 €','500 €','5.000 €','Selektiv 100 €','Aufbau 100 €'],7)
    valid=[]
    for amount in capital.AMOUNTS:
        if not all((capital.path(amount,key)/'tag.txt').exists() for key in shield.QUARTERS):continue
        row=capital.summary(amount)
        top.insert('','end',values=[amount,*map(fmt,row[1:5]),*row[5:7],fmt(row[7])+' %'])
        valid.append(amount)
    for i,name in enumerate(shield.QUARTERS):
        extra=[]
        for profile in ('Selektiv','Aufbau'):
            p=desk.ROOT/profile/'100'/name
            extra.append(fmt(desk.load(p)[0]['profit']) if (p/'tag.txt').exists() else '–')
        detail.insert('','end',iid=name,values=[name,*[fmt(capital.results(a)[i][1]) if a in valid else '–' for a in capital.AMOUNTS],*extra])
    def pick(e):
        key=detail.identify_row(e.y)
        col=int(detail.identify_column(e.x).lstrip('#') or 0)
        if key and 2<=col<=4 and capital.AMOUNTS[col-2] in valid:journal(app,capital.path(capital.AMOUNTS[col-2],key))
        if key and col in (5,6):
            p=desk.ROOT/('Selektiv' if col==5 else 'Aufbau')/'100'/key
            if (p/'tag.txt').exists():journal(app,p)
    detail.bind('<Double-1>',pick)
    text(band(win),'Netto in Euro je Quartal. Doppelklick auf einen Betrag öffnet das Journal. Alle Konten starten pro Quartal neu.',SUB,10)
    text(band(win),'Ein positiver Mittelwert ist keine Verlustgrenze. Testhebel und Mindestlot beeinflussen die Ergebnisse.',AMBER,10)
    return win

def quarters(app,model='Dynamik'):
    from statistics import median
    win=tk.Toplevel(app,bg=BG)
    win.title('Ultima   /   Quartalsvergleich')
    win.geometry('1110x590')
    top=band(win)
    tk.Label(top,image=app.avatar,bg=CARD,bd=0).pack(side='left')
    text(top,model+'    /    Start jeweils mit 5.000 €     ·     1:100     ·     MT5',INK,14)
    other='Selektiv' if model=='Dynamik' else 'Dynamik'
    app.button(top,other,lambda:(win.destroy(),quarters(app,other))).pack(side='right',padx=6)
    summary=text(band(win),'',UP,11)
    cols=['Quartal','Erster Tick','Letzter Tick','Saldo €','Rendite','Max. DD','Trades','Reduziert','Sperren']
    tree=ttk.Treeview(win,columns=cols,show='headings',height=7)
    tree.pack(fill='x',padx=18,pady=8)
    for k in cols:
        tree.heading(k,text=k)
        tree.column(k,width=105,anchor='center')
    returns=[]
    for name in shield.QUARTERS:
        p=desk.ROOT/model/name
        if not (p/'tag.txt').exists():continue
        a,t,_,_,b=desk.load(p)
        r=float(lab.return_pct(a['profit']))
        returns.append(r)
        dates=[lab.stamp(a[k+'_observed_epoch'])[:10] for k in ('first','last')]
        tree.insert('','end',iid=name,values=[name,*dates,fmt(b),fmt(r)+' %',fmt(a['equity_dd_pct'])+' %',
                    len(t),int(a['braked_trades']),int(a['entry_locks'])],tags=('profit' if r>0 else 'loss',))
    tree.tag_configure('profit',foreground=UP)
    tree.tag_configure('loss',foreground=DOWN)
    if returns:
        summary.config(text=f'{sum(r>0 for r in returns)} von {len(returns)} positiv      ·      Median {fmt(median(returns))} %      ·      Minimum {fmt(min(returns))} %      ·      Maximum {fmt(max(returns))} %')
    def select(event):
        key=tree.identify_row(event.y)
        if key:journal(app,desk.ROOT/model/key)
    tree.bind('<Double-1>',select)
    text(band(win),'Doppelklick öffnet das Journal. Jedes Quartal startet ohne offene Positionen und ohne übernommene Bremse.',SUB,10)
    text(band(win),'Gleiche Regeln, getrennte Konten. Die Entwicklungsdaten sind bekannt. K9 ist ab 2026 aktiv.',AMBER,10)
    return win

def rolling_view(app,model='Dynamik'):
    win=tk.Toplevel(app,bg=BG)
    win.geometry('1030x580')
    win.title('Ultima   /   Gleich lange Zeiträume')
    header=band(win)
    text(header,model+'    /    Gleiche Laufzeit wie die Referenz    ·    Fortlaufendes Konto',INK,13)
    other='Selektiv' if model=='Dynamik' else 'Dynamik'
    app.button(header,other,lambda:(win.destroy(),rolling_view(app,other))).pack(side='right',padx=6)
    text(band(win),'Saldo und Risikostatus werden übernommen. Die Zeiträume überlappen sich. Das sind keine separaten Neustarts.',AMBER,10)
    cols=['Start','Ende','Anfang €','Endsaldo €','Rendite','Saldo-DD','Abschlüsse']
    tree=ttk.Treeview(win,columns=cols,show='headings',height=9)
    tree.pack(fill='x',padx=18,pady=8)
    for k in cols:
        tree.heading(k,text=k)
        tree.column(k,width=127,anchor='center')
    returns=[]
    for a,b,start,end,r,dd,n in desk.rolling(model):
        tree.insert('','end',values=[a,b,fmt(start),fmt(end),fmt(r)+' %',fmt(dd)+' %',n])
        returns.append(r)
    text(band(win),f'{sum(x>=6000 for x in returns)} von {len(returns)} Fenstern ab 6.000 %   ·   Minimum {fmt(min(returns))} %   ·   Maximum {fmt(max(returns))} %',UP,11)
    text(band(win),'Nur gebuchte Abschlüsse ohne offene Gewinne und Verluste. Die Quartalsansicht zeigt Tests mit frischem Konto.',SUB,9)
    return win

def overview(app):
    win=tk.Toplevel(app,bg=BG)
    win.title('Ultima   /   Adaptive Risikoanalyse')
    win.geometry('1150x700')
    win.minsize(1000,620)
    hero=band(win)
    tk.Label(hero,image=app.portrait,bg=CARD,bd=0).pack(side='left',padx=(0,16))
    def line(s,color,size):
        tk.Label(hero,text=s,bg=CARD,fg=color,font=('Segoe UI',size,'bold' if size>10 else 'normal')).pack(anchor='w',pady=2)
    line('✦    U L T I M A     /     V203                                      MT5    ·    SIMULATION','#bebaff',10)
    line('Adaptive Risikoanalyse',INK,18)
    line('In der Bremsphase gelten 20 % des normalen Risikos. Dynamik und Selektiv pausieren dabei K4 und K5.',SUB,10)
    line('5.000 Startkapital     /     1:100     /     100 % echte Ticks     /     Doppelklick öffnet das Journal',UP,9)
    nav=band(win)
    info=text(band(win),'',AMBER,9)
    cols=['Profil','Saldo','Rendite','Max. DD','Trades','Reduziert','Win-Serie','Loss-Serie','Sperren']
    tree=ttk.Treeview(win,columns=cols,show='headings',height=5)
    tree.pack(fill='x',padx=18,pady=4)
    for k in cols:
        tree.heading(k,text=k)
        tree.column(k,width=124 if k in ('Profil','Saldo') else 96,anchor='center')
    paths={}
    chart=tk.Canvas(win,bg=CARD,highlightthickness=0,height=170)
    chart.pack(fill='both',expand=True,padx=18,pady=4)
    note=text(band(win),'',SUB,9)
    palette=[SUB,BLUE,'#b7a3ff',AMBER,UP]
    curves=[]
    def plot(e=None):
        chart.delete('all')
        if not curves:return
        w,h=chart.winfo_width()-100,chart.winfo_height()-56
        if w<100 or h<30:return
        low=min(v for _,pts in curves for _,v in pts)
        high=max(v for _,pts in curves for _,v in pts)
        for j in range(4):
            y=34+j*h/3
            chart.create_line(78,y,w+78,y,fill=LINE)
            chart.create_text(70,y,text=fmt(high-(high-low)*j/3),fill=SUB,anchor='e')
        for n,(label,pts) in enumerate(curves):
            color=palette[n]
            chart.create_text(80+n*160,15,text='━   '+label,anchor='w',fill=color)
            coords=[z for t,v in pts for z in (78+t*w,34+(high-v)*h/max(.01,high-low))]
            chart.create_line(*coords,width=2,fill=color)
        chart.create_text(w+78,15,text='Saldo nach Abschlüssen',anchor='e',fill=SUB)
    chart.bind('<Configure>',plot)
    buttons={}
    def change(name):
        for k,button in buttons.items():button.config(bg=UP if k==name else LINE,fg=BG if k==name else INK)
        paths.clear()
        curves.clear()
        tree.delete(*tree.get_children())
        start,end=shield.LONG if name=='Durchlauf' else shield.WINDOWS[name]
        usd=name=='Kontrolle'
        unit='USD' if usd else '€'
        first=lab.epoch(start)
        span=lab.epoch(end)+86400-first
        info.config(text=start+'   —   '+end+'     /     '+('Gold in USD ohne K0, K1, K2 und K12. Keine vollständige EUR-Prüfung.' if usd else
                    'Ohne Neustart ab Januar 2025. Saldo und Schutzstatus bleiben beim Übergang in die Referenz erhalten.' if name=='Durchlauf' else
                    'Entwicklungszeitraum. Die Regeln wurden anhand dieser Daten ausgewählt.' if name=='Referenz' else
                    'K9 vor 2026 inaktiv. Die beiden Verlustphasen überschneiden sich.'))
        base=shield.ROOT/'GoldBasis' if usd else desk.ROOT/'archive/Confirm9' if name=='Referenz' else desk.ROOT/'Zeitraeume/Fade'/('Vorperiode' if name=='Winter' else 'Sommer2025')
        cases=[('Basis' if usd else 'Confirm9' if name=='Referenz' else 'Fade',base)]
        cases.extend((label,desk.ROOT/label/name) for label in ('Schutz','Adaptiv','Selektiv','Dynamik'))
        if name=='Durchlauf':cases=[(model,desk.ROOT/model/name) for model in ('Selektiv','Dynamik')]
        for label,p in cases:
            if not (p/'tag.txt').exists():continue
            a,t,m,c,b=desk.load(p)
            v=lab.return_pct(a['profit'])
            key=tree.insert('','end',values=[label,fmt(b)+' '+unit,fmt(v)+' %',fmt(a['equity_dd_pct'])+' %',len(t),
                int(a['braked_trades']) if a.get('recovery_brake') else '–',*desk.streaks(x['net'] for x in t),int(a['entry_locks'])],tags=(label,))
            tree.tag_configure(label,foreground=palette[len(curves)])
            paths[key]=(p,unit)
            cash=5000
            points=[(0,cash)]
            for trade in t:
                cash+=trade['net']
                points.append(((trade['u']-first)/span,cash))
            curves.append((label,points+[(1,cash)]))
        plot()
        note.config(text='Reduziert zählt Einstiege bei aktiver Bremse. Max. DD bezieht sich auf die Equity. Identische Kurven liegen übereinander.')
    def open_case(e):
        key=tree.identify_row(e.y)
        if key in paths:journal(app,paths[key][0],unit=paths[key][1])
    tree.bind('<Double-1>',open_case)
    for k,title in [('Winter','Jan – Aug 2025'),('Sommer','Jun – Aug 2025'),('Referenz','Referenz 2025 / 26'),('Kontrolle','Gold 2024'),('Durchlauf','Durchlauf')]:
        buttons[k]=app.button(nav,title,lambda k=k:change(k))
        buttons[k].pack(side='left',padx=4,pady=4)
    app.button(nav,'Kapital',lambda:capital_view(app)).pack(side='right',padx=4)
    app.button(nav,'Fenster  ↗',lambda:rolling_view(app)).pack(side='right',padx=5)
    app.button(nav,'Quartale  ↗',lambda:quarters(app),True).pack(side='right',padx=5)
    change('Winter')
    return win

def plan(app):
    win=tk.Toplevel(app,bg=BG)
    win.title('Ultima   /   Sparplan im MT5-Tester')
    win.geometry('1120x710')
    text(band(win),'Einzahlungen & Zinseszins    /    MT5  1:100    ·    Simulation',INK,14)
    bar=band(win)
    model=ttk.Combobox(bar,values=['Close10','Fade','Confirm9','Schutz','Adaptiv','Selektiv','Dynamik','Aufbau','Balance'],state='readonly',width=11)
    model.set('Dynamik')
    model.pack(side='left',padx=8)
    fields=[]
    for label,default in zip(('Start €','Monatlich €','Von','Bis'),('1500','250',*shield.WINDOWS['Winter'])):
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
    presets=band(win)
    text(presets,'1.500 € Start    /    Januar – August 2025',SUB,9)
    def preset(rate,profile):
        if str(btn['state'])=='disabled':return
        model.set(profile)
        for field,v in zip(fields,('1500',str(rate),*shield.WINDOWS['Winter'])):
            field.delete(0,'end')
            field.insert(0,v)
        start()
    for profile in ('Dynamik','Balance'):
        app.button(presets,profile+' + 250 €',lambda profile=profile:preset(250,profile)).pack(side='left',padx=4)
    args=desk.request('Dynamik',1500,250,*shield.WINDOWS['Winter'])
    p=desk.cached(args)
    if p:show(p,args)
    else:launch.config(state='disabled')
    return win
