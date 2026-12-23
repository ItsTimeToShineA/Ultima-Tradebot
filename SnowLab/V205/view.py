"""Research dashboard entry for the Ultima desktop application."""
import json
import subprocess
import sys
import tkinter as tk
from tkinter import ttk
from tkinter import messagebox
import webbrowser
from pathlib import Path

def open_view(app):
    root=Path(__file__).resolve().parents[2]
    output=root/"Backtests"/"V205"
    snapshot=root/"SnowLab"/"V205"/"report.html"
    win=tk.Toplevel(app,bg="#09121f")
    win.title("ULTIMA · V205 Lernlabor")
    win.geometry("1100x600")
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
    def pair_report():
        p=output/"pair_benchmark.html"
        if not p.exists():
            p=snapshot.with_name("pair_benchmark.html")
        if p.exists():
            webbrowser.open(p.resolve().as_uri())
        else:
            status.config(text="Paarvergleich noch nicht vorhanden.")
    def meta_report():
        p=output/"meta_report.html"
        if not p.exists():
            p=snapshot.with_name("meta_report.html")
        if p.exists():
            webbrowser.open(p.resolve().as_uri())
        else:
            status.config(text="Jahresvergleich noch nicht vorhanden.")
    def guard_report():
        p=output/"guard_report.html"
        if not p.exists():
            p=snapshot.with_name("guard_report.html")
        if p.exists():
            webbrowser.open(p.resolve().as_uri())
        else:
            status.config(text="Kosten- und Slotvergleich noch nicht vorhanden.")
    def diagnostics_report():
        p=output/"diagnostics_report.html"
        if not p.exists():
            p=snapshot.with_name("diagnostics_report.html")
        if p.exists():
            webbrowser.open(p.resolve().as_uri())
        else:
            status.config(text="Lernfehlerbericht noch nicht vorhanden.")
    def capacity_report():
        p=output/"capacity_report.html"
        if not p.exists():
            p=snapshot.with_name("capacity_report.html")
        if p.exists():
            webbrowser.open(p.resolve().as_uri())
        else:
            status.config(text="Kapazitätsbericht noch nicht vorhanden.")
    def resilience_report():
        p=output/"resilience_report.html"
        if not p.exists():
            p=snapshot.with_name("resilience_report.html")
        if p.exists():
            webbrowser.open(p.resolve().as_uri())
        else:
            status.config(text="Stressbericht noch nicht vorhanden.")
    from .mt5 import WINDOWS
    window_names=tuple(f"{k} · {a[:7]} bis {b[:7]}" for k,(a,b) in WINDOWS.items())
    selection=tk.StringVar(value=window_names[0])
    all_profiles=tk.BooleanVar(value=False)
    selected_window=lambda:selection.get().split(" · ")[0]
    mt5_report=lambda:output/"MT5"/selected_window()/"comparison.html"
    def portfolio_report():
        path=mt5_report()
        if path.exists():
            webbrowser.open(path.resolve().as_uri())
        else:
            status.config(text="Für dieses Fenster liegt noch kein MT5-Bericht vor.")
    def campaign_report():
        p=output/"MT5"/"campaign"/"comparison.html"
        if p.exists():
            webbrowser.open(p.resolve().as_uri())
        else:
            status.config(text="Serientest noch nicht gestartet.")
    def review_report():
        folder=output/"MT5"/"campaign"
        try:
            state=json.loads((folder/"comparison.json").read_text(encoding="utf-8"))
            if state["status"]=="complete" and state.get("review") and (folder/"review.html").is_file():
                webbrowser.open((folder/"review.html").resolve().as_uri())
                return
        except (OSError,ValueError,KeyError):
            pass
        status.config(text="Die Kostenanalyse steht nach dem vollständigen Serientest bereit.")
    def entry_report(native=False):
        file=output/"MT5"/"TrendWick"/"comparison.html" if native else output/"entries.html"
        if file.is_file():
            webbrowser.open(file.resolve().as_uri())
        else:
            status.config(text="Noch kein TrendWick-Test vorhanden." if native else "Zuerst „Neu lernen und auswerten“ starten.")
    def candles_report():
        file=output/"MT5"/"TrendWick"/"candles.html"
        if file.is_file():
            webbrowser.open(file.resolve().as_uri())
        else:
            status.config(text="Der Kerzenchart steht nach dem TrendWick-Test bereit.")
    def confirmation_report():
        path=output/"confirmation.html"
        if path.is_file():
            webbrowser.open(path.resolve().as_uri())
        else:
            status.config(text="Zuerst „Neu lernen und auswerten“ starten.")
    def exit_report():
        path=output/"MT5"/"Continuation"/"report.html"
        if path.is_file():
            webbrowser.open(path.resolve().as_uri())
        else:
            status.config(text="Der Vergleich erscheint nach dem Ausstiegstest.")
    def partial_report():
        path=output/"MT5"/"ScaleOut"/"report.html"
        if path.is_file():
            webbrowser.open(path.resolve().as_uri())
        else:
            status.config(text="Der Bericht erscheint nach dem Teilgewinn-Test.")
    def fit_report():
        path=output/"MT5"/"Entries2025"/"report.html"
        if path.is_file():
            webbrowser.open(path.resolve().as_uri())
        else:
            status.config(text="Der Bericht erscheint nach dem Einstiegstest.")
    def external_report():
        path=output/"MT5"/"ScaleOut"/"external.html"
        if path.is_file():
            webbrowser.open(path.resolve().as_uri())
        else:
            status.config(text="Die Zusatzprüfung ist noch nicht verfügbar.")
    def regime_report():
        path=output/"MT5"/"Regime"/"report.html"
        if path.is_file():
            webbrowser.open(path.resolve().as_uri())
        else:
            status.config(text="Der Bericht erscheint nach dem Marktphasentest.")
    def wick_report():
        path=output/"MT5"/"WickStudy"/"report.html"
        if path.is_file():
            webbrowser.open(path.resolve().as_uri())
        else:
            status.config(text="Der Bericht erscheint nach dem K5/K10-Wick-Test.")
    studies={
        True: ("trend_mt5", "trend-run.log", lambda:entry_report(True)),
        "exit": ("continuation", "exit-run.log", exit_report),
        "partial": ("scaleout", "partial-run.log", partial_report),
        "fit": ("entry_fit", "entry-fit.log", fit_report),
        "regime": ("regime", "regime.log", regime_report),
        "wick": ("wick_study", "wick-study.log", wick_report),
    }
    def latest():
        file=output/"MT5"/"campaign"/"comparison.json"
        try:
            data=json.loads(file.read_text(encoding="utf-8"))
            results=data["results"]
            last=results[-1] if results else None
            hint=f'{len(results)} von {len(data["windows"])*len(data["profiles"])} MT5-Läufen geprüft'
            if last:
                hint+=f'   ·   {last["profile"]} {last["start"][:4]}   ·   {last["return_pct"]:+.2f} %   ·   Equity-DD {last["equity_dd_pct"]:.2f} %'
            if data["status"] in ("failed","blocked"):
                hint+="   ·   Serie angehalten"
            progress.config(text=hint.replace(".",","))
        except (OSError,ValueError,KeyError):
            progress.config(text="Noch keine MT5-Serie verfügbar.")
        win.after(5000,latest)
    def start(portfolio=False,campaign=False,trend=False):
        if getattr(app,"v205_proc",None) is not None and app.v205_proc.poll() is None:
            status.config(text="Eine Auswertung läuft bereits.")
            return
        if portfolio and getattr(app,"proc",None):
            status.config(text="Ein anderer Ultima-Test läuft bereits.")
            return
        if portfolio and sys.platform!="win32":
            status.config(text="Für MT5-Tests wird Windows benötigt.")
            return
        if portfolio:
            from SnowLab.V203.tester import terminal_open
            if terminal_open():
                status.config(text="MT5 ist bereits geöffnet. Ein laufender Test bleibt unberührt.")
                return
        window=selected_window()
        args=[sys.executable,"-m","SnowLab.V205.mt5","--window",window] if portfolio else [sys.executable,"-m","SnowLab.V205.research"]
        if campaign:
            args=[sys.executable,"-m","SnowLab.V205.campaign"]
        logname="campaign-run.log" if campaign else ("mt5-run.log" if portfolio else "run.log")
        if trend:
            module,logname,_=studies[trend]
            args=[sys.executable,"-m",f"SnowLab.V205.{module}"]
        elif portfolio and not campaign and all_profiles.get():
            from .mt5 import PROFILES
            args.extend(["--profiles",*PROFILES])
        try:
            output.mkdir(parents=True,exist_ok=True)
            with (output/logname).open("w",encoding="utf-8") as log:
                app.v205_proc=subprocess.Popen(args,cwd=root,stdout=log,stderr=log,
                    creationflags=getattr(subprocess,"CREATE_NO_WINDOW",0))
        except OSError as exc:
            status.config(text=str(exc))
            return
        app.v205_portfolio=portfolio
        for b in test_buttons:
            b.config(state="disabled")
        picker.config(state="disabled")
        check.config(state="disabled")
        status.config(text="MT5-Portfoliotests laufen nacheinander …" if portfolio else "Lernen und historische Auswertung laufen …")
        win.after(300,lambda:poll(portfolio,logname,campaign,trend))
    def poll(portfolio,logname,campaign,trend):
        rc=app.v205_proc.poll()
        if rc is None:
            win.after(600,lambda:poll(portfolio,logname,campaign,trend))
            return
        app.v205_portfolio=False
        for b in test_buttons:
            b.config(state="normal")
        picker.config(state="readonly")
        check.config(state="normal")
        status.config(text="Auswertung abgeschlossen." if rc==0 else f"Auswertung fehlgeschlagen. Details in Backtests/V205/{logname}.")
        if trend and rc==0:
            open_report=studies[trend][2]
            open_report()
        elif campaign:
            campaign_report()
        elif rc==0:
            portfolio_report() if portfolio else show()
    row=tk.Frame(win,bg="#09121f")
    row.pack(fill="x",padx=20,pady=(0,12))
    app.button(row,"Signalbericht öffnen",show).pack(side="left",padx=(0,8))
    button=app.button(row,"Neu lernen und auswerten",start,True)
    button.pack(side="left",padx=(0,8))
    app.button(row,"Paarvergleich",pair_report).pack(side="left",padx=(0,8))
    app.button(row,"12 Jahresfenster",meta_report).pack(side="left",padx=(0,8))
    app.button(row,"Kosten & Slots",guard_report).pack(side="left",padx=(0,8))
    app.button(row,"Lernfehler",diagnostics_report).pack(side="left")
    mt5row=tk.Frame(win,bg="#09121f")
    mt5row.pack(fill="x",padx=20,pady=(4,6))
    picker=ttk.Combobox(mt5row,textvariable=selection,state="readonly",
                        values=window_names,width=27)
    picker.pack(side="left",padx=(0,8))
    mt5button=app.button(mt5row,"MT5-Vergleich starten",lambda:start(True),True)
    mt5button.pack(side="left",padx=(0,8))
    app.button(mt5row,"MT5-Bericht öffnen",portfolio_report).pack(side="left",padx=(0,8))
    app.button(mt5row,"Selektive Positionen",capacity_report).pack(side="left")
    seriesrow=tk.Frame(win,bg="#09121f")
    seriesrow.pack(fill="x",padx=20,pady=(4,6))
    campaignbutton=app.button(seriesrow,"Serientest 2025 + 2026",lambda:start(True,True),True)
    campaignbutton.pack(side="left",padx=(0,8))
    app.button(seriesrow,"MT5-Renditen",campaign_report).pack(side="left",padx=(0,8))
    app.button(seriesrow,"Kosten & Module",review_report).pack(side="left",padx=(0,8))
    app.button(seriesrow,"Stresstests",resilience_report).pack(side="left")
    trendrow=tk.Frame(win,bg="#09121f")
    trendrow.pack(fill="x",padx=20,pady=(4,6))
    app.button(trendrow,"Trend & Dochte",entry_report).pack(side="left",padx=(0,8))
    trendbutton=app.button(trendrow,"TrendWick testen",lambda:start(True,False,True),True)
    trendbutton.pack(side="left",padx=(0,8))
    app.button(trendrow,"TrendWick-Renditen",lambda:entry_report(True)).pack(side="left",padx=(0,8))
    app.button(trendrow,"Tradejournal & Kerzen",candles_report).pack(side="left")
    app.button(trendrow,"Lernfilter prüfen",confirmation_report).pack(side="left",padx=(8,0))
    exits=tk.Frame(win,bg="#09121f")
    exits.pack(fill="x",padx=20,pady=(4,6))
    exitbutton=app.button(exits,"Trendfortsetzung testen",lambda:start(True,False,"exit"),True)
    exitbutton.pack(side="left",padx=(0,8))
    app.button(exits,"Ausstiege vergleichen",exit_report).pack(side="left")
    partialbutton=app.button(exits,"Teilgewinne testen",lambda:start(True,False,"partial"),True)
    partialbutton.pack(side="left",padx=8)
    app.button(exits,"Teilgewinn-Bericht",partial_report).pack(side="left")
    fitrow=tk.Frame(win,bg="#09121f")
    fitrow.pack(fill="x",padx=20,pady=(4,6))
    fitbutton=app.button(fitrow,"Einstiege lernen und testen",lambda:start(True,False,"fit"),True)
    fitbutton.pack(side="left",padx=(0,8))
    app.button(fitrow,"Einstiegsqualität",fit_report).pack(side="left")
    app.button(fitrow,"Zusatzprüfung",external_report).pack(side="left",padx=8)
    phaserow=tk.Frame(win,bg="#09121f")
    phaserow.pack(fill="x",padx=20,pady=(4,6))
    regimebutton=app.button(phaserow,"StartSchutz testen",lambda:start(True,False,"regime"),True)
    regimebutton.pack(side="left",padx=(0,8))
    app.button(phaserow,"Marktphasen & Verluste",regime_report).pack(side="left",padx=(0,8))
    wickbutton=app.button(phaserow,"K5/K10-Wicks testen",lambda:start(True,False,"wick"),True)
    wickbutton.pack(side="left",padx=(0,8))
    app.button(phaserow,"K5/K10-Wick-Bericht",wick_report).pack(side="left")
    test_buttons=(button,mt5button,campaignbutton,trendbutton,exitbutton,partialbutton,fitbutton,regimebutton,wickbutton)
    progress=app.label(win,"","#48dfba",11)
    progress.pack(anchor="w",padx=20,pady=8)
    latest()
    check=tk.Checkbutton(win,text="MT5-Einzelvergleich mit allen 17 Profilen (Serientest immer mit 8 Profilen)",variable=all_profiles,
                         bg="#09121f",fg="#eff4fc",selectcolor="#101f31",activebackground="#09121f",activeforeground="#eff4fc")
    check.pack(anchor="w",padx=20,pady=(4,0))
    app.label(win,"1.500 EUR · Hebel 1:20 · echte Ticks · Terminal vor Test schließen","#a2b3c9",10).pack(anchor="w",padx=20,pady=8)
    return win
