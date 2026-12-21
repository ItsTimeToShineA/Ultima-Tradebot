"""Research dashboard entry for the Ultima desktop application."""
import subprocess
import sys
import tkinter as tk
from tkinter import messagebox
import webbrowser
from pathlib import Path

def open_view(app):
    root=Path(__file__).resolve().parents[2]
    output=root/"Backtests"/"V205"
    snapshot=root/"SnowLab"/"V205"/"report.html"
    win=tk.Toplevel(app,bg="#09121f")
    win.title("ULTIMA · V205 Lernlabor")
    win.geometry("650x260")
    head=tk.Frame(win,bg="#09121f")
    head.pack(fill="x",padx=20,pady=16)
    app.label(head,"V205 · Selbstlernende Forschung","#48dfba",17,True).pack(anchor="w")
    app.label(head,"Historische Signalvergleiche · Keine Orderausführung","#a2b3c9",10).pack(anchor="w",pady=8)
    status=app.label(head,"Archivierter Bericht steht bereit.","#eff4fc",10)
    status.pack(anchor="w",pady=10)
    def show():
        p=output/"report.html"
        if not p.exists():
            p=snapshot
        if not p.exists():
            messagebox.showerror("V205","Kein Bericht vorhanden.",parent=win)
            return
        webbrowser.open(p.resolve().as_uri())
    def start():
        if getattr(app,"v205_proc",None) is not None and app.v205_proc.poll() is None:
            status.config(text="Eine Auswertung läuft bereits.")
            return
        try:
            output.mkdir(parents=True,exist_ok=True)
            with (output/"run.log").open("w",encoding="utf-8") as log:
                # The desktop app can use pythonw, which still supports redirected logs.
                app.v205_proc=subprocess.Popen([sys.executable,"-m","SnowLab.V205.research"],
                    cwd=root,stdout=log,stderr=log,creationflags=getattr(subprocess,"CREATE_NO_WINDOW",0))
        except OSError as exc:
            status.config(text=str(exc))
            return
        button.config(state="disabled")
        status.config(text="Lernen und historische Auswertung laufen …")
        win.after(300,poll)
    def poll():
        rc=app.v205_proc.poll()
        if rc is None:
            win.after(300,poll)
            return
        button.config(state="normal")
        status.config(text="Auswertung abgeschlossen." if rc==0 else "Auswertung fehlgeschlagen. Details in Backtests/V205/run.log.")
        if rc==0:
            show()
    app.button(head,"Bericht öffnen",show).pack(side="left",padx=(0,8))
    button=app.button(head,"Neu lernen und auswerten",start,True)
    button.pack(side="left")
    return win
