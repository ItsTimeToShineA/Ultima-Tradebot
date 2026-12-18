"""MONSTER GOLD FINAL — reproducible historical RESEARCH, not a profitable live EA.

Inputs in the same folder (MT5 tab-delimited export):
    GOLD.pro_M5_2023.csv
    EURUSD.pro_M5_2023.csv
Run: python Monster_Gold_FINAL.py
Requires: pip install pandas numpy (numba optional).

Rules frozen: H1 20-bar Donchian trend breakout; H1 EMA20/50; H4 EMA50/200
and 5-period slope using LAST COMPLETED H4; stop behind H1 signal + .15ATR;
next contiguous M5 opening; fixed 3R target; max hold seven calendar days.

This is NOT a broker connection. It NEVER places live or demo orders.
No assurance of expected returns or positive performance on future data.
"""
from pathlib import Path
import json
import numpy as np
import pandas as pd
try:
    from numba import njit
except (ImportError, RuntimeError):
    def njit(*args, **kwargs):
        return lambda f: f

ROOT = Path(__file__).resolve().parent
START = 1500.0
MONTHLY = 500.0
RISK = 0.01
MAX_NOTIONAL_LEVERAGE = 8.0
COMMISSION_SIDE = 0.0001
MAX_HOLD_SEC = 168 * 3600
MAX_TRADES_PER_DAY = 3
BROKER_LEVERAGE_FOR_STRESS = 250.0   # hypothetical ONLY
MIN_BALANCE = 200.0
CONTRACT_OZ_PER_LOT_ASSUMED = 100.0 # broker must verify


def load_csv(name):
    path = ROOT / name
    if not path.exists():
        raise FileNotFoundError(f"Fehlt: {path}. Lege die beiden MT5-CSV-Dateien neben dieses Skript.")
    x = pd.read_csv(path, sep='\t')
    required = ['<DATE>', '<TIME>', '<OPEN>', '<HIGH>', '<LOW>', '<CLOSE>', '<SPREAD>']
    if not set(required).issubset(x.columns):
        raise ValueError(f"Falsche CSV-Spalten in {name}: {list(x.columns)}")
    t = pd.to_datetime(x['<DATE>']+' '+x['<TIME>'], format='%Y.%m.%d %H:%M:%S', errors='raise')
    a = pd.DataFrame({c:x[m].to_numpy(float) for c,m in [('o','<OPEN>'),('h','<HIGH>'),('l','<LOW>'),('c','<CLOSE>'),('spread','<SPREAD>')]},index=t).sort_index()
    if not a.index.is_unique or not np.isfinite(a.to_numpy()).all():
        raise ValueError('Doppelte Zeitstempel / NAN / Inf in '+name)
    if not ((a.h >= a[['o','l','c']].max(axis=1)) & (a.l <= a[['o','h','c']].min(axis=1))).all():
        raise ValueError('Ungültige OHLC-Kerzen in '+name)
    return a


def higher_tf(g, rule, bars):
    x = g[['o','h','l','c']].resample(rule,closed='left',label='left').agg({'o':'first','h':'max','l':'min','c':'last'})
    n = g.c.resample(rule,closed='left',label='left').count()
    x = x.where(n==bars).dropna()
    for k in (20,50,200):
        x[f'ema{k}']=x.c.ewm(span=k,adjust=False,min_periods=k).mean()
    prev=x.c.shift(1)
    tr=pd.concat([x.h-x.l,(x.h-prev).abs(),(x.l-prev).abs()],axis=1).max(axis=1)
    x['atr']=tr.ewm(alpha=1/14,adjust=False,min_periods=14).mean()
    return x


def prepare():
    g=load_csv('GOLD.pro_M5_2023.csv')
    eur=load_csv('EURUSD.pro_M5_2023.csv')
    # Only the prior EURUSD M5 close may be used to convert USD P/L to EUR.
    g['fx']=eur.c.shift(1).reindex(g.index,method='ffill')
    if g.fx.isna().any():
        raise ValueError('Wechselkurs zu Beginn unvollständig.')
    h1=higher_tf(g,'1h',12);h4=higher_tf(g,'4h',48)
    lookup=h1.index.floor('4h')
    # Shift prevents seeing the still forming H4 bar.
    h4_50=h4.ema50.shift(1).reindex(lookup).to_numpy()
    h4_200=h4.ema200.shift(1).reindex(lookup).to_numpy()
    h4_slope=h4.ema50.diff(5).shift(1).reindex(lookup).to_numpy()
    hi20=h1.h.shift(1).rolling(20,min_periods=20).max()
    lo20=h1.l.shift(1).rolling(20,min_periods=20).min()
    bull=(h1.c>h1.o) & ((h1.c-h1.o)>.3*h1.atr)
    bear=(h1.c<h1.o) & ((h1.o-h1.c)>.3*h1.atr)
    up=(h1.c>h1.ema50)&(h1.ema20>h1.ema50)&(h4_50>h4_200)&(h4_slope>0)
    dn=(h1.c<h1.ema50)&(h1.ema20<h1.ema50)&(h4_50<h4_200)&(h4_slope<0)
    hsignal=np.where(up&bull&(h1.c>hi20),1,np.where(dn&bear&(h1.c<lo20),-1,0)).astype(np.int8)
    hstop=np.where(hsignal==1,h1.l-.15*h1.atr,h1.h+.15*h1.atr)
    sig=np.zeros(len(g),np.int8)
    sl=np.full(len(g),np.nan)
    # A candle with timestamp hh:55 closes at the NEXT hh:00.
    # Enter strictly on that next available contiguous M5 bar.
    when=h1.index+pd.Timedelta(minutes=55)
    valid=when.isin(g.index)
    index=g.index.get_indexer(when[valid])
    sig[index]=hsignal[valid]
    sl[index]=hstop[valid]
    atr=h1.atr.shift(1).reindex(g.index.floor('h')).to_numpy(float)
    return g,sig,sl,atr


@njit(cache=True)
def simulate(o,h,l,c,fx,sp_snap,day,mon,tod,secs,atr,sig,stops,
             spread,slippage,swap_day,monthly,oz_step,leverage,observed_spread):
    balance=START
    paid=START
    traded=0.0
    closed_peak=START
    m5_peak=START
    max_closed_dd=0.0
    max_m5_equity_dd=0.0
    active=False
    last_exit=-999999
    cd=-1;cm=mon[0];day_start=balance;trades_day=0
    dr=0;entry=0.;stop=0.;target=0.;qty=0.;beg=0;swap=0.;lev_eff=0.;last_swap_day=day[0]
    N=3000
    open_ix=np.empty(N,np.int64);exit_ix=np.empty(N,np.int64)
    wins=np.empty(N,np.float64);reason=np.empty(N,np.int8)
    levs=np.empty(N,np.float64);balances=np.empty(N,np.float64)
    cash_paid=np.empty(N,np.float64);entry_px=np.empty(N,np.float64)
    stop_px=np.empty(N,np.float64);target_px=np.empty(N,np.float64)
    drs=np.empty(N,np.int8);ntr=0
    for i in range(len(o)):
        if mon[i]!=cm:
            k=mon[i]-cm
            if k>0 and monthly>0:
                paid+=k*monthly
                balance+=k*monthly
                closed_peak+=k*monthly
                m5_peak+=k*monthly
            cm=mon[i]
        if day[i]!=cd:
            cd=day[i];day_start=balance;trades_day=0
        sp=sp_snap[i] if observed_spread else spread
        # Stop-loss after last closed H1. Entry at new M5 open only.
        if (not active and i>0 and secs[i]-secs[i-1]==300
            and sig[i-1]!=0 and np.isfinite(stops[i-1]) and np.isfinite(atr[i])
            and 420<=tod[i]<1140 and trades_day<MAX_TRADES_PER_DAY
            and balance>=MIN_BALANCE and balance>day_start*.98
            and i-last_exit>1 and fx[i]>0):
            side=sig[i-1]
            ep=o[i]+sp+slippage if side==1 else o[i]-slippage
            sl=stops[i-1] if side==1 else stops[i-1]+sp
            dist=side*(ep-sl)
            rough_cost=sp+2*slippage+2*COMMISSION_SIDE*ep
            if dist>max(1.,1.3*rough_cost) and dist<12*atr[i]:
                if leverage==0:
                    per_oz=dist+2*slippage+COMMISSION_SIDE*(ep+sl)
                    planned=balance*RISK*fx[i]/per_oz
                    capped=balance*MAX_NOTIONAL_LEVERAGE*fx[i]/ep
                    ask_qty=min(planned,capped)
                else:
                    # Stress test: actual position exposure of 100x or 200x.
                    ask_qty=min(balance*leverage*fx[i]/ep,
                                balance*BROKER_LEVERAGE_FOR_STRESS*.95*fx[i]/ep)
                q=np.floor(ask_qty/oz_step+1e-9)*oz_step
                if q>=oz_step:
                    active=True;dr=side;entry=ep;stop=sl;target=ep+3*dist*dr
                    qty=q;beg=i;swap=0.;last_swap_day=day[i]
                    lev_eff=qty*ep/(balance*fx[i]);trades_day+=1
        if not active:
            continue
        if day[i]>last_swap_day:
            swap+=(day[i]-last_swap_day)*swap_day*qty
            last_swap_day=day[i]
        reason_code=0;px=0.
        if secs[i]-secs[beg]>=MAX_HOLD_SEC:
            px=(min(o[i]-slippage,target-slippage) if dr==1
                else max(o[i]+sp+slippage,target+slippage))
            reason_code=3
        else:
            if leverage>0:
                maintenance=.5*qty*entry/BROKER_LEVERAGE_FOR_STRESS
                expected_fees=COMMISSION_SIDE*qty*entry*2+swap
                liq=entry+dr*(maintenance-balance*fx[i]+expected_fees)/qty
                if dr==1 and l[i]<=liq:
                    px=min(o[i],liq)-slippage;reason_code=4
                elif dr==-1 and h[i]+sp>=liq:
                    px=max(o[i]+sp,liq)+slippage;reason_code=4
            if reason_code==0:
                # Assumes stop fills first if both TP and SL touched in M5.
                if dr==1:
                    if l[i]<=stop:
                        px=min(o[i],stop)-slippage;reason_code=2
                    elif h[i]>=target:
                        px=target-slippage;reason_code=1
                else:
                    if h[i]+sp>=stop:
                        px=max(o[i]+sp,stop)+slippage;reason_code=2
                    elif l[i]+sp<=target:
                        px=target+slippage;reason_code=1
        if reason_code:
            pnl=((px-entry)*qty*dr-COMMISSION_SIDE*qty*(entry+px)-swap)/fx[i]
            old=balance
            balance=max(0.,balance+pnl) if leverage>0 else balance+pnl
            booked=balance-old
            traded+=booked
            if balance>closed_peak:closed_peak=balance
            if balance>m5_peak:m5_peak=balance
            if closed_peak>0:
                dd=1-balance/closed_peak
                if dd>max_closed_dd:max_closed_dd=dd
            if m5_peak>0:
                dd=1-balance/m5_peak
                if dd>max_m5_equity_dd:max_m5_equity_dd=dd
            if ntr>=N:
                raise ValueError('Too many trades; increase buffer.')
            open_ix[ntr]=beg;exit_ix[ntr]=i;wins[ntr]=booked;reason[ntr]=reason_code
            levs[ntr]=lev_eff;balances[ntr]=balance;cash_paid[ntr]=paid
            entry_px[ntr]=entry;stop_px[ntr]=stop;target_px[ntr]=target;drs[ntr]=dr
            ntr+=1
            active=False;last_exit=i
        else:
            # M5 end-of-bar mark-to-market; still NOT tick-level intratrade DD.
            mark=c[i]-slippage if dr==1 else c[i]+sp+slippage
            unreal=((mark-entry)*qty*dr-COMMISSION_SIDE*qty*(entry+mark)-swap)/fx[i]
            eq=balance+unreal
            if eq>m5_peak:m5_peak=eq
            if m5_peak>0:
                dd=1-eq/m5_peak
                if dd>max_m5_equity_dd:max_m5_equity_dd=dd
    if active:
        i=len(o)-1
        sp=sp_snap[i] if observed_spread else spread
        mark=(min(c[i]-slippage,target-slippage) if dr==1
              else max(c[i]+sp+slippage,target+slippage))
        pnl=((mark-entry)*qty*dr-COMMISSION_SIDE*qty*(entry+mark)-swap)/fx[i]
        old=balance;balance=max(0.,balance+pnl) if leverage>0 else balance+pnl
        booked=balance-old;traded+=booked
        if balance>closed_peak:closed_peak=balance
        if balance>m5_peak:m5_peak=balance
        if closed_peak>0:
            dd=1-balance/closed_peak
            if dd>max_closed_dd:max_closed_dd=dd
        if m5_peak>0:
            dd=1-balance/m5_peak
            if dd>max_m5_equity_dd:max_m5_equity_dd=dd
        open_ix[ntr]=beg;exit_ix[ntr]=i;wins[ntr]=booked;reason[ntr]=3
        levs[ntr]=lev_eff;balances[ntr]=balance;cash_paid[ntr]=paid
        entry_px[ntr]=entry;stop_px[ntr]=stop;target_px[ntr]=target;drs[ntr]=dr
        ntr+=1
    totals=np.array([balance,paid,traded,100*max_closed_dd,100*max_m5_equity_dd])
    return (totals,open_ix[:ntr],exit_ix[:ntr],wins[:ntr],reason[:ntr],
            levs[:ntr],balances[:ntr],cash_paid[:ntr],entry_px[:ntr],
            stop_px[:ntr],target_px[:ntr],drs[:ntr])


def run():
    gold,signals,stops,atr=prepare()
    if not (gold.index[0]<gold.index[-1] and len(gold)>5000):
        raise ValueError('Datenzeitraum zu klein.')
    o,h,l,c,fx=(gold[k].to_numpy(float) for k in ('o','h','l','c','fx'))
    point=0.01  # EXPLICIT assumption for historical SPREAD field; verify broker.
    observed=gold.spread.to_numpy(float)*point
    day=(gold.index.as_unit('ns').astype('int64')//86400000000000).to_numpy(np.int64)
    months=(gold.index.year*12+gold.index.month).to_numpy(np.int32)
    secs=(gold.index.as_unit('ns').astype('int64')//1000000000).to_numpy(np.int64)
    tod=(gold.index.hour*60+gold.index.minute).to_numpy(np.int32)

    models=[
        ('No trading, only deposits',None,None,0.0,MONTHLY,1.0,0.0,False),
        ('Frozen 3R, higher costs, 500/mo',1.50,.12,.50,MONTHLY,1.0,0.0,False),
        ('Frozen 3R, extreme costs, 500/mo',3.00,.30,1.50,MONTHLY,1.0,0.0,False),
        ('Frozen 3R, historical spread estimate, 500/mo',0.0,.12,.50,MONTHLY,1.0,0.0,True),
        ('Frozen 3R, higher costs, no deposits',1.50,.12,.50,0.0,0.1,0.0,False),
        ('100x exposure, STRESS, no deposits',1.50,.12,.50,0.0,1.0,100.0,False),
        ('200x exposure, STRESS, no deposits',1.50,.12,.50,0.0,1.0,200.0,False)
    ]
    all_results=[];all_trades=[];all_months=[]
    num_months=int(months[-1]-months[0])
    all_periods=pd.period_range(gold.index[0].to_period('M'),gold.index[-1].to_period('M'),freq='M')
    for label,spread,slip,swap,monthly,step,leverage,historical in models:
        if spread is None:
            total=START+monthly*num_months
            m=dict(scenario=label,end_balance_eur=total,own_contributions_eur=total,trading_result_eur=0.,
                   trades=0,win_rate_pct=0.,targets_3r=0,margin_calls=0,max_closed_dd_pct=0.,
                   max_m5_equity_dd_pct=0.,profit_factor=None,max_entry_leverage=0.)
            tr=pd.DataFrame(columns=['entry','exit','pnl_eur'])
        else:
            (metrics,idx,jdx,pnl,codes,levs,after,paid,ep,sl,tp,directions)=simulate(
                o,h,l,c,fx,observed,day,months,tod,secs,atr,signals,stops,
                spread,slip,swap,monthly,step,leverage,historical)
            # Balance exactly equals paid-in + booked P/L, even when insolvent stress trades are clipped.
            if not np.isclose(metrics[0],metrics[1]+metrics[2],atol=0.01):
                raise AssertionError('Kapitalbilanz stimmt nicht')
            tr=pd.DataFrame({
                'scenario':label, 'entry':gold.index[idx], 'exit':gold.index[jdx],
                'direction':np.where(directions==1,'LONG','SHORT'),
                'entry_usd':np.round(ep,3),'stop_usd':np.round(sl,3),'target_3r_usd':np.round(tp,3),
                'exit_reason':np.array(['3R' if x==1 else 'STOP' if x==2 else 'TIME' if x==3 else 'MARGIN' for x in codes]),
                'pnl_eur':np.round(pnl,6),'balance_after_eur':np.round(after,6),
                'own_paid_until_exit_eur':np.round(paid,2),'entry_leverage':np.round(levs,3)
            })
            gross=tr.loc[tr.pnl_eur>0,'pnl_eur'].sum()
            loss=-tr.loc[tr.pnl_eur<0,'pnl_eur'].sum()
            m=dict(scenario=label,end_balance_eur=metrics[0],own_contributions_eur=metrics[1],
                   trading_result_eur=metrics[2],trades=len(tr),
                   win_rate_pct=100*(tr.pnl_eur>0).mean() if len(tr) else 0.,
                   targets_3r=int((tr.exit_reason=='3R').sum()),
                   margin_calls=int((tr.exit_reason=='MARGIN').sum()),
                   max_closed_dd_pct=metrics[3],max_m5_equity_dd_pct=metrics[4],
                   profit_factor=gross/loss if loss else np.nan,
                   max_entry_leverage=tr.entry_leverage.max() if len(tr) else 0.)
            all_trades.append(tr)
        all_results.append(m)
        if len(tr):
            bymonth=tr.assign(month=pd.to_datetime(tr['exit']).dt.to_period('M')).groupby('month').pnl_eur.agg(['sum','count'])
        else:
            bymonth=pd.DataFrame(columns=['sum','count'])
        account=START;monthly_paid=START
        for j,p in enumerate(all_periods):
            dep=monthly if j else 0.
            profit=float(bymonth.loc[p,'sum']) if p in bymonth.index else 0.
            n=int(bymonth.loc[p,'count']) if p in bymonth.index else 0
            account+=dep+profit;monthly_paid+=dep
            # Trade P/L may close after money deposited during an open position.
            all_months.append(dict(scenario=label,month=str(p),deposit_eur=dep,
                                   realized_trading_pnl_eur=round(profit,2),trade_count=n,
                                   own_paid_to_date_eur=round(monthly_paid,2),
                                   closing_account_eur=round(account,2)))
        if abs(account-m['end_balance_eur'])>0.05:
            raise AssertionError('Monatskontrolle stimmt nicht: '+label)
    r=pd.DataFrame(all_results)
    tr=pd.concat(all_trades,ignore_index=True)
    mo=pd.DataFrame(all_months)
    for df in (r,tr,mo):
        for col in df.select_dtypes(include=['float64','float32']).columns:
            df[col]=df[col].round(4)
    r.to_csv(ROOT/'Monster_FINAL_Ergebnisse.csv',index=False)
    tr.to_csv(ROOT/'Monster_FINAL_Trades.csv',index=False)
    mo.to_csv(ROOT/'Monster_FINAL_Monatsplan.csv',index=False)
    notes={
      'status':'RESEARCH_AND_DEMO_ONLY__NOT_LIVE_APPROVED',
      'strategy':'Frozen H1 Donchian20 / H4 trend, fixed 3R, 7-day maximum hold',
      'data_start':str(gold.index[0]),'data_end':str(gold.index[-1]),
      'gold_M5_bars':len(gold),'training_period':'NONE: hand-selected from this reused historical period',
      'independent_out_of_sample':False,'broker_real_ticks':False,
      'has_any_live_order_code':False,'monthly_deposit_eur':MONTHLY,
      'real_account_trading_enabled':False,'margin_model':'HYPOTHETICAL 250x/50% maintenance FOR STRESS ONLY',
      'equity_dd':'M5 close mark-to-market; not true tick-level intrabar drawdown',
      'limitations':['spread snapshot uses unverified 0.01 USD point conversion',
                     'swap is an assumption, not a broker tariff',
                     'commission and slippage hypothetical',
                     'source dates reused for strategy selection; selection bias',
                     'broker server timezone and DST not verified',
                     '100x/200x results do not include regulatory eligibility']
    }
    (ROOT/'Monster_FINAL_Status.json').write_text(json.dumps(notes,indent=2,ensure_ascii=False),encoding='utf-8')
    print('MONSTER GOLD FINAL -- NUR RESEARCH / DEMO')
    print('Daten',gold.index[0],'bis',gold.index[-1], '|',len(gold),'M5-Kerzen')
    print(r.to_string(index=False))
    print('Erzeugt: Monster_FINAL_Ergebnisse.csv, Monster_FINAL_Trades.csv, Monster_FINAL_Monatsplan.csv, Monster_FINAL_Status.json')
    return r,tr,mo

if __name__=='__main__':
    run()
