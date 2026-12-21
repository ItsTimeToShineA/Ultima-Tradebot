"""Annual MT5 comparisons and traceable market phase decisions."""
import tkinter as tk
from tkinter import ttk
from statistics import median
from . import phase,desk,studio

def band(parent):
    f=studio.band(parent)
    f.pack_configure(pady=2)
    return f

def pct(x):
    return '–' if x is None else studio.fmt(x)+' %'

def table(parent,columns,height):
    f=band(parent)
    w=ttk.Treeview(f,columns=list(columns),show='headings',height=height)
    bar=ttk.Scrollbar(f,command=w.yview)
    w.configure(yscrollcommand=bar.set)
    if height>=8:bar.pack(side='right',fill='y')
    w.pack(fill='both',expand=True)
    for name,width in columns.items():
        w.heading(name,text=name)
        w.column(name,width=width,anchor='center')
    for tag,color in [('loss',studio.DOWN),('win',studio.UP),('skip',studio.SUB)]:
        w.tag_configure(tag,foreground=color)
    return w

def signals(app,key,group=None):
    win=tk.Toplevel(app,bg=studio.BG)
    win.geometry('1120x665')
    start,end=phase.WINDOWS[key]
    win.title(f'Radar   /   Signale   ·   {start} – {end}')
    bar=band(win)
    studio.text(bar,'Signalprüfung   /   Radar',studio.INK,14)
    groups=['Alle Phasen',*phase.NAMES.values()]
    choice=ttk.Combobox(bar,values=groups,state='readonly',width=16)
    choice.pack(side='right',padx=8)
    choice.current(groups.index(group) if group else 0)
    status=ttk.Combobox(bar,values=['Alle Signale','Ausgeführt','Gesperrt','Freigegeben, ohne Trade'],state='readonly',width=26)
    status.pack(side='right',padx=8)
    status.current(0)
    rows=table(win,{'Brokerzeit':146,'Modul':64,'Richtung':86,'Phase':100,'Effizienz':87,'Lage':82,
                    'Trend':65,'Wende':68,'ATR':70,'Entscheidung':114,'Netto €':90},16)
    note=studio.text(band(win),'',studio.SUB,9)
    data=phase.decisions(key)
    def refresh(event=None):
        rows.delete(*rows.get_children())
        for i,r in enumerate(data):
            name=phase.NAMES[r.phase]
            if choice.current() and choice.get()!=name:continue
            filled=r.index is not None
            if not (True,filled,not r.passed,r.passed and not filled)[status.current()]:continue
            d=r.data
            fields=[studio.fmt(d['er']),pct(d['loc']*100),int(d['grade']),'Ja' if d['turn'] else 'Nein',
                    studio.fmt(d['atr'])] if d else ['–']*5
            verdict='Ausgeführt' if filled else 'Freigegeben' if r.passed else 'Gesperrt'
            rows.insert('','end',iid=str(i),values=[r.time,'K'+r.module,r.side,name,*fields,verdict,
                studio.fmt(r.net) if filled else '–'],tags=('skip' if not filled else 'win' if r.net>0 else 'loss',))
        note.config(text=f'{len(rows.get_children())} Signale   ·   Doppelklick auf eine Ausführung öffnet den Trade im Chart.')
    def chart(event):
        row=rows.identify_row(event.y)
        if row:
            trade=data[int(row)].index
            if trade is not None:studio.journal(app,phase.folder(key),trade)
    for field in (choice,status):field.bind('<<ComboboxSelected>>',refresh)
    rows.bind('<Double-1>',chart)
    studio.text(band(win),'Lage ab Unterkante für Long, ab Oberkante für Short. ATR zeigt den Abstand vom EMA 20 in Signalrichtung. Die Anzeige ist gerundet.',studio.SUB,9)
    studio.text(band(win),'Seitwärts bis 0,20   ·   Trend ab 0,35   ·   Dazwischen gilt Dynamik. Nach der Freigabe prüfen die Portfolioregeln die Ausführung.',studio.AMBER,9)
    refresh()
    return win

def open_view(app):
    win=tk.Toplevel(app,bg=studio.BG)
    win.title('Ultima   /   Radar   ·   Jahrescheck')
    win.geometry('1160x720')
    top=band(win)
    studio.text(top,'Radar    /    Jahrescheck',studio.INK,15)
    studio.text(top,'MT5 · 1.500 € · 1:20',studio.SUB,10)
    app.button(top,'Ausbrüche',lambda:break_view(app)).pack(side='right',padx=4)
    app.button(top,'Ausstiege',lambda:exit_view(app)).pack(side='right',padx=4)
    app.button(top,'Kontrolltests',lambda:controls(app)).pack(side='right',padx=4)
    app.button(top,'V203-Vergleich',lambda:legacy(app)).pack(side='right',padx=6)
    app.button(top,'Bericht',lambda:studio.os.startfile(phase.ROOT/'Jahrescheck.html')).pack(side='right',padx=8)
    info=band(win)
    annual=table(win,{'Von':97,'Bis':97,'Radar':94,'Dynamik':87,'Pause':74,'Kern':74,'Endsaldo €':96,'Max. DD':90,
                      'Trades':70,'Gewinne':78,'Verlustserie':92,'+2 % R (€)':94,'Ziel':63},12)
    results=phase.snapshot()
    values=[]
    hits=0
    for key,(a,b) in phase.YEARS.items():
        r,dd,n,w,loss,cash,cost,trim,hit=results[key,'Radar']
        ref=results[key,'Dynamik'][0]
        pause=results[key,'RadarPause'][0] if key in phase.CONTROLS else None
        core=results[key,'Kern'][0] if key in phase.CONTROLS else None
        values.append((cash-1500)/15)
        hits+=hit
        annual.insert('','end',iid=key,values=[a,b,pct(r),pct(ref),pct(pause),pct(core),studio.fmt(cash),pct(dd),n,w,loss,
            studio.fmt(cost),'Ja' if hit else 'Nein'],tags=('win' if r>0 else 'loss',))
    if not values:
        studio.text(info,'Keine abgeschlossenen Jahresläufe.',studio.SUB)
        return win
    for label,v,color in [('Ziel erreicht',f'{hits} / {len(values)}',studio.AMBER),('Schwächstes Jahr',pct(min(values)),studio.INK),
                          ('Median',pct(median(values)),studio.INK),('Stärkstes Jahr',pct(max(values)),studio.UP)]:
        studio.text(info,label,studio.SUB,9)
        studio.text(info,v,color,12)
    panel=band(win)
    header=studio.text(panel,'',studio.INK,11)
    def selected():return annual.selection()[0]
    app.button(panel,'Börsenzeiten',lambda:session_view(app)).pack(side='right')
    app.button(panel,'Signale',lambda:signals(app,selected()),True).pack(side='right',padx=6)
    for model in ('Radar','Dynamik','RadarPause','Kern'):
        def journal(m=model):
            p=phase.folder(selected(),m)
            if (p/'tag.txt').exists():studio.journal(app,p)
            else:studio.messagebox.showinfo('Kontrolllauf','Diese Variante wurde nur für Januar, Juli und Dezember als Startmonat getestet.')
        app.button(panel,model+'-Trades',journal).pack(side='right',padx=6)
    detail=table(win,{'Phase':140,'Strategie':180,'Signale':105,'Freigaben':105,'Trades':90,'Gewinne':90,'Netto €':120},4)
    def change(event=None):
        if not annual.selection():return
        detail.delete(*detail.get_children())
        key=selected()
        header.config(text=f'Radar   ·   {phase.YEARS[key][0]} bis {phase.YEARS[key][1]}')
        for row in phase.breakdown(key):
            detail.insert('','end',iid=row[0],values=[*row[:-1],studio.fmt(row[-1])],tags=('win' if row[-1]>0 else 'loss',))
    def drill(event):
        group=detail.identify_row(event.y)
        if group:signals(app,selected(),group)
    detail.bind('<Double-1>',drill)
    annual.bind('<<TreeviewSelect>>',change)
    annual.selection_set(annual.get_children()[0])
    change()
    studio.text(band(win),'Details mit Doppelklick auf eine Phase. Dynamik, Pause und Kern zeigen Vergleichsrenditen. Alle übrigen Kennzahlen beziehen sich auf Radar.',studio.SUB,9)
    studio.text(band(win),'Bekannte Daten · je 11 Monate Überlappung. +2 % R = Netto nach Zusatzkosten. Unabhängiger Jahrestest 2027 noch ausstehend.',studio.AMBER,9)
    return win

def legacy(app):
    from . import heritage
    win=tk.Toplevel(app,bg=studio.BG)
    win.geometry('1090x630')
    win.title('Ultima   /   V203   ·   Bausteine')
    top=band(win)
    studio.text(top,'V203    /    Was blieb vom ursprünglichen Ergebnis?',studio.INK,14)
    groups={**heritage.GROUPS,'Alle':range(13),**{desk.strategy(i):(i,) for i in range(13)}}
    pick=ttk.Combobox(top,state='readonly',values=list(groups),width=26)
    pick.pack(side='right',padx=7)
    pick.set('Kern')
    studio.text(band(win),'01.09.2025 – 11.12.2026    ·    C++ +10.258,99 %    /    MT5 +6.578,76 %    ·    5.000 € Start    ·    mehr als zwölf Monate',studio.AMBER,10)
    grid=table(win,{'Datensatz':216,'Trades':76,'Gewinne':84,'Netto €':114,'Summe R':104,'Ø R':78,'Ohne Top 2 in R':145},5)
    note=studio.text(band(win),'',studio.UP,10)
    stability=studio.text(band(win),'',studio.AMBER,10)
    samples=list(heritage.samples())
    def change(event=None):
        grid.delete(*grid.get_children())
        group=groups[pick.get()]
        for name,rows in samples:
            n,w,net,total,avg,trim=heritage.metrics(rows,group)
            grid.insert('','end',values=[name,n,w,studio.fmt(net),studio.fmt(total),'–' if avg is None else f'{avg:.3f}'.replace('.',','),studio.fmt(trim)])
        active,cash,pos,trimmed,low,high=heritage.stability(group)
        stability.config(text=f'Dynamik    /    12 Jahresläufe    ·    Mit Trades {active}    ·    Positiv in € {cash}    ·    Positiv in R {pos}    ·    In R ohne Top 2 positiv {trimmed}')
        note.config(text=f'{heritage.matches(group)} gemeinsame Einstiege in den beiden Referenzen nach Minute, Symbol, Modul und Richtung.')
    pick.bind('<<ComboboxSelected>>',change)
    change()
    for line in ['Kern umfasst K0 (H1-Ausbruch), K1 (Impuls), K2 (Ausbruch aus der Morgenspanne) und K8 (Rückeroberung).',
                 'Kern übernimmt die ursprünglichen Signale dieser Module. Die Kosten-, Portfolio- und Risikoprüfungen bleiben aktiv.',
                 'R entspricht dem bei Einstieg geplanten Geldrisiko. Ohne Top 2 entfernt die beiden größten Gewinne in R.',
                 'Jan–Aug 2025 nutzt Dynamik bei 1:100. Beide Kalenderjahresläufe verwenden 1:20. Die Zeiträume überschneiden sich.',
                 'Die Gruppen wurden nach Analyse der Ergebnisse ausgewählt. Ein positiver Mittelwert ist keine Garantie für neue Daten.']:
        studio.text(band(win),line,studio.SUB,9)
    return win
def controls(app):
    win=tk.Toplevel(app,bg=studio.BG)
    win.geometry('1090x705')
    win.title('Ultima   /   Kontrolltests')
    studio.text(band(win),'Kontrolltests    /    1.500 €    ·    1:20    ·    je zwölf Monate',studio.INK,14)
    grid=table(win,{'Start':106,'Profil':122,'Rendite':110,'Endsaldo €':110,'Max. DD':98,'Trades':69,'Treffer':75,'Verlustserie':92,'+2 % R (€)':104},16)
    results=phase.snapshot()
    paths={}
    for key in phase.CONTROLS:
        for model in (*phase.MODELS,'Momentum20','Trail','Sichern','Ausbruch'):
            r,dd,n,w,loss,cash,cost,_,_=phase.result(key,model) if model=='Ausbruch' else results[key,model]
            row=grid.insert('','end',values=[phase.YEARS[key][0],model,pct(r),studio.fmt(cash),pct(dd),n,pct(100*w/n) if n else '–',loss,studio.fmt(cost)],
                            tags=('win' if r>results[key,'Dynamik'][0] else '',))
            paths[row]=phase.folder(key,model)
    def chart(event):
        row=grid.identify_row(event.y)
        if row:studio.journal(app,paths[row])
    grid.bind('<Double-1>',chart)
    for line in ['Grün markiert höhere Renditen als Dynamik im gleichen Zeitraum. Doppelklick öffnet das Journal.',
                 'Momentum20 halbiert das K7-Risikobudget bei Signalen gegen die Goldbewegung der letzten 20 abgeschlossenen Handelstage.',
                 'Kern erhält vier ursprüngliche Module. RadarPause sperrt Gold im Seitwärtsmarkt. Trail zieht den Stopp nach.']:
        studio.text(band(win),line,studio.SUB,9)
    return win

def exit_view(app):
    from . import exits
    win=tk.Toplevel(app,bg=studio.BG)
    win.geometry('1110x720')
    win.title('Ultima   /   Ausstiege')
    bar=band(win)
    studio.text(bar,'Ausstiege im MT5-Test',studio.INK,14)
    options={f'{a} – {b}   ·   {m}':phase.folder(k,m) for k,(a,b) in phase.YEARS.items()
             for m in ((*phase.MODELS,'Momentum20','Trail','Sichern','Ausbruch') if k in phase.CONTROLS else phase.MODELS[:2])}
    pick=ttk.Combobox(bar,values=list(options),state='readonly',width=43)
    pick.current(0)
    pick.pack(side='right',padx=6)
    note=studio.text(band(win),'',studio.UP,10)
    aggregate=table(win,{'Ausstieg':170,'Trades':95,'Gewinner':95,'Verluste':95,'Netto €':114},8)
    f=band(win)
    studio.text(f,'Ausstiegsgrund oben auswählen. Doppelklick unten öffnet den Trade.',studio.SUB,9)
    losses=tk.BooleanVar(value=True)
    records=table(win,{'Entry':145,'Exit':145,'Modul':60,'Richtung':86,'Grund':140,'Hoch':75,'Tief':75,'Abgabe':76,'Netto €':82},8)
    def details(event=None):
        records.delete(*records.get_children())
        selected=aggregate.selection()
        for i,t,reason,path in exits.review(options[pick.get()]):
            if (selected and selected[0]!=reason) or (losses.get() and t['net']>=0):continue
            move=[studio.fmt(path[k]) for k in (0,1,3)] if path else ['–']*3
            records.insert('','end',iid=str(i),values=[t['entry'],t['exit'],'K'+t['module'],t['side'],reason,*move,studio.fmt(t['net'])],
                           tags=('win' if t['net']>0 else 'loss',))
    def refresh(event=None):
        aggregate.delete(*aggregate.get_children())
        p=options[pick.get()]
        rows=exits.review(p)
        wins=sum(t['net']>0 for _,t,_,_ in rows)
        note.config(text=f'{len(rows)} Trades    ·    {wins} Gewinne    ·    Trefferquote {pct(wins*100/len(rows))}    ·    Netto {studio.fmt(sum(t["net"] for _,t,_,_ in rows))} €')
        for why,n,w,l,net in exits.summary(p):
            aggregate.insert('','end',iid=why,values=[why,n,w,l,studio.fmt(net)],tags=('win' if net>0 else 'loss',))
        details()
    def chart(event):
        row=records.identify_row(event.y)
        if row:studio.journal(app,options[pick.get()],int(row))
    tk.Checkbutton(f,text='Nur Verluste',variable=losses,command=details,bg=studio.CARD,fg=studio.INK,selectcolor=studio.BG).pack(side='right')
    app.button(f,'Alle Gründe',lambda:aggregate.selection_remove(*aggregate.selection())).pack(side='right')
    aggregate.bind('<<TreeviewSelect>>',details)
    pick.bind('<<ComboboxSelected>>',refresh)
    records.bind('<Double-1>',chart)
    studio.text(band(win),'Hoch, Tief und Abgabe in Stoppabständen. Näherung aus M5-Bid-Kerzen ohne Ein- und Ausstiegskerze. Ein Strich bedeutet fehlende Messwerte.',studio.SUB,9)
    refresh()
    return win

def break_view(app):
    from . import breakout
    win=tk.Toplevel(app,bg=studio.BG)
    win.geometry('1120x700')
    win.title('Ultima   /   Goldausbrüche')
    bar=band(win)
    studio.text(bar,'Gold    /    Ausbruch über 20 M15-Kerzen',studio.INK,14)
    periods=ttk.Combobox(bar,state='readonly',values=[str(phase.YEARS[k][0]) for k in phase.CONTROLS],width=13)
    periods.pack(side='right',padx=8)
    periods.current(0)
    filt=ttk.Combobox(bar,state='readonly',values=['Alle Markenbrüche','Bestätigt','Zusatztrades','Nur Docht'],width=20)
    filt.pack(side='right',padx=8)
    filt.current(1)
    info=studio.text(band(win),'',studio.UP,10)
    detail=studio.text(band(win),'',studio.SUB,9)
    grid=table(win,{'Brokerzeit':144,'Seite':70,'Marke':82,'Schluss':83,'Außen':58,'Schub':60,'Rand':52,'H1':46,'+1 ATR':66,'Zurück':68,'Zusatz':67,'Netto €':90},14)
    def inspect():
        from datetime import datetime,timezone
        if not grid.selection():return
        value=grid.item(grid.selection()[0],'values')[0]
        t=int(datetime.fromisoformat(value).replace(tzinfo=timezone.utc).timestamp())
        means(app,'GOLD.pro',t)
    app.button(bar,'SMA / EMA',inspect).pack(side='right')
    links={}
    def refresh(event=None):
        key=phase.CONTROLS[periods.current()]
        grid.delete(*grid.get_children())
        links.clear()
        hit=back=n=0
        for row in breakout.events(key):
            stamp,side,lvl,price,c,s,r,h,new,up,rev,i,net=row
            if not (True,c and s and r and h,i is not None,not c)[filt.current()]:continue
            if up is not None:
                hit+=up
                back+=rev
                n+=1
            flags=['–' if x is None else 'Ja' if x else 'Nein' for x in (c,s,r,h,up,rev,new)]
            item=grid.insert('','end',values=[stamp,side,studio.fmt(lvl),studio.fmt(price),*flags,'–' if net is None else studio.fmt(net)])
            if i is not None:links[item]=i
        if grid.get_children():grid.selection_set(grid.get_children()[0])
        info.config(text=f'{len(grid.get_children())} Ereignisse   ·   {n} mit voller Folgestunde   ·   {hit} erreichten +1 ATR   ·   {back} schlossen wieder innerhalb')
        a=phase.result(key,'Ausbruch')
        detail.config(text=f'Gesamtlauf ab {phase.YEARS[key][0]}   ·   {pct(a[0])}   ·   Max. DD {pct(a[1])}   ·   {a[2]} Trades   ·   Trefferquote {pct(100*a[3]/a[2])}')
    def chart(e):
        item=grid.identify_row(e.y)
        if item in links:studio.journal(app,phase.folder(phase.CONTROLS[periods.current()],'Ausbruch'),links[item])
    for widget in (periods,filt):widget.bind('<<ComboboxSelected>>',refresh)
    grid.bind('<Double-1>',chart)
    for line in ['Bestätigung verlangt Schluss außerhalb, mindestens 1,5 vorherige ATR Spanne, Schluss im äußeren Viertel in Signalrichtung und passenden H1-Trend.',
                 'Die Folgestunde dient nur der Nachanalyse. +1 ATR und Rückkehr können beide eintreten. Kursdaten ohne Ausführungskosten.',
                 'Zusatz zeigt ein neues K2-Signal. Nur ausgeführte Zusatztrades haben ein Nettoergebnis. Doppelklick öffnet deren Chart.']:
        studio.text(band(win),line,studio.SUB,9)
    refresh()
    return win

def means(app,symbol,stamp):
    from . import averages
    win=tk.Toplevel(app,bg=studio.BG)
    win.geometry('970x670')
    win.title('Ultima   /   SMA und EMA')
    bar=band(win)
    studio.text(bar,f'{symbol}    /    {phase.lab.stamp(stamp)}    ·    geschlossene Kerzen',studio.INK,13)
    grid=table(win,{'Zeitrahmen':110,'Schluss bis':150,'Linie':100,'Wert':120,'Steigung':112,'Kurs minus Linie':130,'Kurskreuzung':116},16)
    for frame,t,kind,n,v,slope,gap,cross in averages.snapshot(symbol,stamp):
        grid.insert('','end',values=['H1' if frame==60 else 'M'+str(frame),phase.lab.stamp(t),kind+' '+str(n),
                    studio.fmt(v),studio.fmt(slope),studio.fmt(gap),cross],tags=('win' if slope>0 else 'loss' if slope<0 else 'skip',))
    studio.text(band(win),'Steigung gegenüber der vorherigen Kerze in Kurseinheiten. Der Abstand bezieht sich auf den letzten Schluss im jeweiligen Zeitrahmen.',studio.SUB,9)
    studio.text(band(win),'Die Farben zeigen die Richtung des Durchschnitts. Kreuzung bezieht sich auf den Schlusskurs und diese Linie.',studio.SUB,9)
    return win

def session_view(app):
    import csv
    win=tk.Toplevel(app,bg=studio.BG)
    win.geometry('1030x715')
    win.title('Ultima   /   Handelszeiten')
    top=band(win)
    studio.text(top,'Gold    /    Erste Stunde ab Börsenöffnung',studio.INK,14)
    grid=table(win,{'Börse':115,'Zeitraum':95,'Stunden':95,'Ausbrüche':105,'Gehalten':105,'Anteil %':97,'Ø Spanne %':110},4)
    detail=table(win,{'Börse':116,'Dynamik ab':148,'Trades':104,'Gewinner':104,'Netto €':128},12)
    period=ttk.Combobox(top,state='readonly',values=['Gesamt','2025','2026'],width=12)
    period.current(0)
    period.pack(side='right')
    def data(name):
        with (phase.ROOT/name).open(encoding='utf-8-sig',newline='') as f:return list(csv.reader(f,delimiter=';'))[1:]
    def select(event=None):
        if not grid.selection():return
        detail.delete(*detail.get_children())
        for row in data('Sessiontrades.csv'):
            if row[0]==grid.selection()[0]:detail.insert('','end',values=row)
    def refresh(event=None):
        grid.delete(*grid.get_children())
        for row in data('Handelszeiten.csv'):
            if row[1]==period.get():grid.insert('','end',iid=row[0],values=row)
        grid.selection_set('New York')
        select()
    grid.bind('<<TreeviewSelect>>',select)
    period.bind('<<ComboboxSelected>>',refresh)
    studio.text(band(win),'Oben bis November 2026. Ab Minute 20 bis 55 erster M5-Schluss außerhalb der ersten 15 Minuten. Gehalten = nach 60 Minuten noch jenseits der Marke.',studio.SUB,9)
    studio.text(band(win),'Unten alle zwölf Jahresläufe für die ausgewählte Börse. Nur Gold-Trades mit Einstieg in Stunde eins. Die Fenster überlappen sich.',studio.SUB,9)
    refresh()
    return win
