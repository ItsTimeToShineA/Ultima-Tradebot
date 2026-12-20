"""Read-only comparison of archived entry decisions in Ultima."""
import tkinter as tk
from tkinter import ttk
from . import compass,studio,robust

def open_view(app):
    win=tk.Toplevel(app,bg=studio.BG)
    win.geometry('1120x700')
    win.minsize(1060,670)
    win.title('Ultima   /   Kompass   ·   Einstiege')
    top=studio.band(win)
    studio.text(top,'Kompass    /    Einstiege',studio.INK,15)
    studio.text(top,'1.500 €   ·   MT5   ·   ohne Nachzahlungen',studio.SUB,9)
    options={f"{a} – {b}    /    1:{lev}":(key,lev) for key,lev in compass.CHECKS
             for a,b in [robust.WINDOWS[key]]}
    choice=ttk.Combobox(top,state='readonly',values=list(options),width=36)
    choice.pack(side='right',padx=10)
    choice.current(0)
    strategy=ttk.Combobox(top,state='readonly',values=['Kompass','Impuls'],width=11)
    strategy.pack(side='right',padx=5)
    strategy.current(1)
    def grid(parent,columns,height):
        area=studio.band(parent)
        tree=ttk.Treeview(area,columns=columns,show='headings',height=height)
        sb=ttk.Scrollbar(area,command=tree.yview)
        if height>3:sb.pack(side='right',fill='y')
        tree.configure(yscrollcommand=sb.set)
        tree.pack(fill='both',expand=True)
        for label in columns:
            tree.heading(label,text=label)
            tree.column(label,anchor='center',width=160 if label=='Brokerzeit' else 103)
        for tag,color in [('loss',studio.DOWN),('win',studio.UP)]:tree.tag_configure(tag,foreground=color)
        return tree
    stats=grid(win,['Profil','Rendite','Max. DD','Trades','Gewinne','Verlustserie','+2 % R (€)','Ohne Top 2 €','4 W. positiv'],3)
    bar=studio.band(win)
    view=ttk.Combobox(bar,state='readonly',values=['Abgelehnt','Alle Signale','Mit Dynamik-Trade'],width=23)
    view.pack(side='left',padx=7)
    view.current(1)
    label=studio.text(bar,'',studio.SUB,9)
    def paths():
        models=dict(compass.models(*options[choice.get()]))
        return models['Dynamik'],models[strategy.get()]
    app.button(bar,'Filter-Trades',lambda:studio.journal(app,paths()[1])).pack(side='right',padx=5)
    app.button(bar,'Dynamik-Trades',lambda:studio.journal(app,paths()[0])).pack(side='right')
    detail=grid(win,['Brokerzeit','Modul','Richtung','Filter','Trend','Wende','Abstand ATR','Dynamik €'],9)
    indices={}
    def refresh(event=None):
        stats.delete(*stats.get_children())
        detail.delete(*detail.get_children())
        indices.clear()
        key,lev=options[choice.get()]
        windows=list(compass.rolling(lev)) if key=='StartEUR25' else []
        for j,(model,p) in enumerate(compass.models(key,lev)):
            positive=f'{sum(row[2+j]>0 for row in windows)} / {len(windows)}' if windows else '–'
            r,dd,n,w,loss,cost,trimmed=compass.summary(p)
            stats.insert('','end',values=[model,studio.fmt(r)+' %',studio.fmt(dd)+' %',n,w,loss,studio.fmt(cost),studio.fmt(trimmed),positive],tags=('loss' if r<0 else 'win',))
        rejected=matched=0
        total=0.
        for time,k,d,reason,grade,turn,atr,i,net in compass.decisions(*paths()):
            if reason!='PASS':
                rejected+=1
                if i is not None:
                    matched+=1
                    total+=net
            if view.current()==0 and reason=='PASS' or view.current()==2 and i is None:continue
            row=detail.insert('','end',values=[time,k,d,compass.REASONS[reason],grade,'Ja' if turn else 'Nein',
                studio.fmt(atr),'–' if net is None else studio.fmt(net)],tags=('' if net is None else 'loss' if net<0 else 'win',))
            if i is not None:indices[row]=i
        label.config(text=f'{rejected} abgelehnt   ·   {matched} Dynamik-Trades dazu   ·   {studio.fmt(total)} € netto')
    def chart(event):
        row=detail.identify_row(event.y)
        if row in indices:studio.journal(app,paths()[0],indices[row])
    detail.bind('<Double-1>',chart)
    for widget in (view,choice,strategy):widget.bind('<<ComboboxSelected>>',refresh)
    for note in ['Ohne Top 2 entfernt die zwei größten Gewinner. 4 W. positiv zählt überlappende Vierwochenfenster von Januar bis August.',
                 'Trend von −2 bis +2 aus M15 und H1 in Signalrichtung. Wende prüft die geschlossene M5-Kerze. Abstand zum EMA 20 in M15-ATR.',
                 'Doppelklick auf einen Betrag öffnet den Dynamik-Chart. Ein Strich bedeutet, dass kein eindeutig passender Trade vorliegt.',
                 'Nur Goldsignale. Freigabe garantiert keine Ausführung. +2 % R simuliert Zusatzkosten von 2 % des geplanten Risikos je Trade.']:
        studio.text(studio.band(win),note,studio.SUB,9)
    refresh()
    return win
