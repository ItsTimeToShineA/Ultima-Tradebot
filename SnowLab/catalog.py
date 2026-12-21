"""Stable archive order by release, then by original test sequence."""
from tkinter import ttk
import tkinter as tk
from . import lab,ticks,desk,studio,robust,series

ORDER="""Basis Retry K9 K7 F100 Priority Aligned Broker Wick Pattern Both Session
Slot Spread Entry Second Fresh Levels Trend Quotes Fusion Precision Combined Pro
Anchor Clock Cycle Window OpenRisk Early Guard Close10 Close7 Reversal Dawn Swift
Swing Mirror Half Turn Stretch Step Fade Wide9 Blend9 Confirm9 Long9""".split()
EXTRA=['Schutz','Adaptiv','Selektiv','Dynamik','Aufbau','Balance','Kompass','Impuls','Radar','RadarPause','Kern','Momentum20','Trail','Sichern','Ausbruch']
def pct(v):
    if v is None:return '–'
    return ('+' if v>0 else '')+studio.fmt(v)+' %'

def entries(bots,mod,cpp):
    for key,name in bots.items():
        path=series.path('Lab')/('gold/folds.csv' if key=='Gold' else 'folds.csv')
        rows=[r for r in lab.read(path) if r['stress']=='False' and
              (r['policy']=='best' if key=='Gold' else r['bot']==key)]
        start=float(rows[0]['start'])
        yield name,key,'Replay',lab.DEFAULT,start,lab.return_pct(float(rows[-1]['end'])-start,start),None
    def saved(name,key,source,p):
        if not (p/'summary.csv').exists():return name,key,source,series.WEEK,1500,None,None
        a=lab.read(p/'summary.csv')[0]
        dates=lab.DEFAULT if source=='C++' else series.WEEK
        return name,key,source,dates,float(a['initial_deposit']),lab.return_pct(a['profit'],a['initial_deposit']),p
    yield saved(mod,'R12','MT5',series.path('12'))
    for name,key in cpp.items():
        yield saved(name,'V'+key,'C++',series.path(key))
    for key in ORDER:
        yield saved(ticks.PROFILES[key],key,'MT5',series.path(key))
    for key in EXTRA:
        p=series.path(key)
        if not (p/'tag.txt').exists():continue
        a,_,_,start,end=desk.load(p)
        yield key,key,'MT5',series.WEEK,start,lab.return_pct(end-start,start),p

class ArchivePicker(ttk.Combobox):
    """Keep model names stable internally, independent of display formatting."""
    def __init__(self,parent,items):
        self.labels={}
        for i,(name,key,source,dates,start,r,p) in enumerate(items,1):
            if key in EXTRA:continue
            self.labels[name]=f'{i:02}   {pct(r)}   ·   {name.removeprefix("V203 MT5 · ")}'
        self.names={label:name for name,label in self.labels.items()}
        super().__init__(parent,values=list(self.names),state='readonly',width=43,font=('Segoe UI',10))
    def get(self):
        value=super().get()
        return self.names.get(value,value)
    def set(self,value):
        super().set(self.labels.get(value,value))

def leverage(source,p):
    if source!='MT5' or not p:return '–'
    if (p/'summary.csv').exists():
        value=lab.read(p/'summary.csv')[0]['leverage']
    else:
        value=desk.load(p)[0]['leverage']
    return f'1:{int(float(value))}'

def library(app):
    win=tk.Toplevel(app,bg=studio.BG)
    win.title('Ultima   /   Strategien')
    win.geometry('1110x705')
    top=studio.band(win)
    tk.Label(top,image=app.avatar,bg=studio.CARD,bd=0).pack(side='left')
    studio.text(top,'Strategien   ·   Alt → Neu',studio.INK,15)
    from . import compass_view,phase_view
    app.button(top,'Jahrescheck',lambda:phase_view.open_view(app),True).pack(side='right',padx=4)
    app.button(top,'Einstiege',lambda:compass_view.open_view(app),True).pack(side='right',padx=4)
    app.button(top,'Kostentest',lambda:cost_view(app)).pack(side='right',padx=4)
    app.button(top,'Wochentest  ↗',lambda:weekly(app),True).pack(side='right',padx=8)
    app.button(top,'Risikoarchiv',lambda:studio.overview(app)).pack(side='right')
    row=studio.band(win)
    studio.text(row,'Suchen',studio.SUB)
    search=tk.StringVar()
    box=ttk.Entry(row,textvariable=search,width=28)
    box.pack(side='left',padx=6)
    cols=['Nr.','Strategie','Quelle','Von','Bis','Hebel','Start €','Rendite']
    area=studio.band(win)
    tree=ttk.Treeview(area,columns=cols,show='headings',height=15)
    sb=ttk.Scrollbar(area,command=tree.yview)
    sb.pack(side='right',fill='y')
    tree.configure(yscrollcommand=sb.set)
    tree.pack(fill='both',expand=True)
    for k,width in zip(cols,[43,318,72,100,100,76,96,109]):
        tree.heading(k,text=k)
        tree.column(k,width=width,anchor='w' if k=='Strategie' else 'center')
    tree.tag_configure('recent',foreground=studio.UP)
    tree.tag_configure('loss',foreground=studio.DOWN)
    ratios=[leverage(item[2],item[-1]) for item in app.catalog]
    def fill(*args):
        tree.delete(*tree.get_children())
        term=search.get().casefold().strip()
        for i,(name,key,source,dates,start,r,p) in enumerate(app.catalog):
            if term not in f'{key} {name} {source}'.casefold():continue
            title=name.removeprefix('V203 MT5 · ')
            if key in ORDER:title=key+'  ·  '+title
            tree.insert('','end',iid=str(i),values=[i+1,title,source,*dates,ratios[i],studio.fmt(start),pct(r)],
                        tags=('loss' if r is not None and r<0 else 'recent' if key in EXTRA else 'base',))
        keys=tree.get_children()
        if keys:
            k=keys[0] if term else keys[-1]
            tree.selection_set(k)
            tree.see(k)
    def jump(new):
        search.set('')
        key=tree.get_children()[-1 if new else 0]
        tree.see(key)
        tree.selection_set(key)
    def choose(e=None):
        if app.proc or not tree.selection():return
        name,key,source,dates,start,r,p=app.catalog[int(tree.selection()[0])]
        if r is None:return
        if key in EXTRA:return studio.journal(app,p)
        win.destroy()
        app.pick.set(name)
        app.stress.set(False)
        app.guard.set(False)
        app.cap.set(str(start))
        app.set_dates(*dates)
        app.select_bot(True)
        if p:
            for i,rec in enumerate(app.records):
                if rec[1]==p:
                    app.show_record(i)
                    break
        else:app.load(series.path('Lab'))
    for caption,command in [('Öffnen',choose),('Neueste',lambda:jump(True)),('Älteste',lambda:jump(False))]:
        app.button(row,caption,command).pack(side='right',padx=5,pady=4)
    tree.bind('<Double-1>',choose)
    tree.bind('<Return>',choose)
    box.bind('<Return>',choose)
    search.trace_add('write',fill)
    studio.text(studio.band(win),'MT5 vom 14. bis 18.12.2026   ·   Unterschiedliche Testhebel   ·   Ältere Simulationen mit abweichender Laufzeit   ·   Keine Nachzahlungen',studio.SUB,9)
    fill()
    win.update_idletasks()
    jump(True)
    return win


def weekly(app):
    win=tk.Toplevel(app,bg=studio.BG)
    win.geometry('1170x710')
    win.title('Ultima   /   Wochenvergleich')
    top=studio.band(win)
    tk.Label(top,image=app.avatar,bg=studio.CARD,bd=0).pack(side='left')
    app.button(top,'Kostentest',lambda:cost_view(app)).pack(side='right',padx=8)
    studio.text(top,'Wochenvergleich    /    Dynamik und Balance',studio.INK,14)
    studio.text(studio.band(win),'MT5   ·   1.500 € Start   ·   1:100   ·   Keine Nachzahlungen   ·   Doppelklick für Trades',studio.SUB,9)
    cols=['Profil','Von','Bis','Konto','Gesamt','Max. DD','Trades','Wochen','Ø Woche','Median','Tief','Hoch','Negativ','≥100 %']
    table=ttk.Treeview(win,columns=cols,show='headings',height=14)
    table.pack(fill='x',padx=16,pady=8)
    for k,width in zip(cols,[79,96,96,56,83,74,56,65,84,78,79,79,62,60]):
        table.column(k,width=width,anchor='center')
        table.heading(k,text=k)
    paths={}
    for model,key,p,(r,dd,n,count,avg,mid,lo,hi,neg,hit) in robust.cases(primary=True):
        unit='1.500 €'
        row=table.insert('','end',values=[model,*robust.WINDOWS[key],unit,pct(r),studio.fmt(dd)+' %',n,count,
            *[pct(x) if x is not None else '–' for x in (avg,mid,lo,hi)],neg if count else '–',hit if count else '–'],
            tags=('loss' if r<0 else 'profit',))
        paths[row]=(p,'€')
    table.tag_configure('loss',foreground=studio.DOWN)
    table.tag_configure('profit',foreground=studio.UP)
    def open_journal(event):
        key=table.identify_row(event.y)
        if key in paths:studio.journal(app,paths[key][0],unit=paths[key][1])
    table.bind('<Double-1>',open_journal)
    for note in ['Ø und Median verwenden volle Handelswochen von Montag bis Freitag, Brokerzeit und Saldo nach Buchungen.',
                 'Vollständige Wochen ohne Abschluss zählen mit 0 %. Überlappende Läufe bitte nicht addieren.',
                 'Balance halbiert das Risikobudget von Dynamik, pausiert K4 und K5 durchgehend und verwendet den Aufbau-Wiedereinstieg.',
                 'Die ersten beiden Quartale und der Sommer liegen im Lauf ab Januar. Der dreitägige Dezembertest zählt als Teilwoche.']:
        studio.text(studio.band(win),note,studio.SUB,9)
    return win

def cost_view(app):
    import os
    win=tk.Toplevel(app,bg=studio.BG)
    win.geometry('1090x705')
    win.title('Ultima   /   Ausführungskosten')
    top=studio.band(win)
    studio.text(top,'Kostenprüfung   /   1.500 €   ·   MT5',studio.INK,14)
    app.button(top,'Forschungsnotiz',lambda:os.startfile(robust.ROOT/'README.md')).pack(side='right',padx=8)
    studio.text(studio.band(win),'Netto in Euro. R ist das geplante Risiko pro Trade. Beispiel bei 10 € Risiko und 2 % Zusatzkosten pro Trade ergibt sich ein Abzug von 0,20 €.',studio.SUB,9)
    cols=['Profil','Von','Bis','Trades','Netto €','+1 % R','+2 % R','+5 % R','Schwelle']
    tree=ttk.Treeview(win,columns=cols,show='headings',height=12)
    tree.pack(fill='x',padx=18,pady=8)
    for k in cols:
        tree.heading(k,text=k)
        tree.column(k,anchor='center',width=100)
    for model,key,p,_ in robust.cases(primary=True):
        n,net,_,one,two,five,limit,*_=robust.stress(p)
        tree.insert('','end',values=[model,*robust.WINDOWS[key],n,*map(studio.fmt,(net,one,two,five)),
                    '–' if limit is None else studio.fmt(limit)+' % R'],tags=('loss' if two<0 else 'profit',))
    tree.tag_configure('loss',foreground=studio.DOWN)
    tree.tag_configure('profit',foreground=studio.UP)
    studio.text(studio.band(win),'Farben zeigen das Szenario +2 % R. Die Schwelle gibt an, bei welchem Aufschlag der Handelsgewinn entfällt.',studio.SUB,9)
    studio.text(studio.band(win),'Nachrechnung mit unveränderten Ausführungen und Lots. Keine Prognose der tatsächlichen Slippage. Zeiträume überlappen sich.',studio.AMBER,9)
    return win


def export():
    import csv,runpy
    gui=runpy.run_path(str(lab.ROOT/'ultima_gui.pyw'))
    rows=list(entries(gui['BOTS'],gui['MOD'],gui['CPP']))
    if len(rows)!=71 or any(r is None or start!=1500 for _,_,_,_,start,r,_ in rows):
        raise ValueError('Katalog unvollständig')
    with (series.ROOT/'Katalog.csv').open('w',encoding='utf-8-sig',newline='') as f:
        writer=csv.writer(f,delimiter=';')
        writer.writerow(['Nr.','Strategie','ID','Quelle','Von','Bis','Hebel','Start EUR','Rendite %'])
        for i,(name,key,source,dates,start,r,p) in enumerate(rows,1):
            writer.writerow([i,name,key,source,*dates,leverage(source,p),int(start),f'{r:.2f}'.replace('.',',')])

if __name__=='__main__':
    export()
