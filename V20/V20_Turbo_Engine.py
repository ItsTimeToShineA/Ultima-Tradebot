"""10945 EUR: Historic 100x crash forensic + account-protection experiments.

Only OFFLINE simulations. Requires Monster_Gold_FINAL.py and two broker CSVs
from the same folder. A hypothetical 250x broker and simplified margin logic.
Profits placed into the reserve account are removed from broker margin;
the broker cannot access that reserve. Not feasible as a universal live guarantee.
"""
from pathlib import Path
import numpy as np
import pandas as pd
from numba import njit
import Monster_Gold_FINAL as core
from Monster_Gold_FINAL import (START, RISK, MAX_NOTIONAL_LEVERAGE,
    COMMISSION_SIDE, MAX_HOLD_SEC, MAX_TRADES_PER_DAY,
    BROKER_LEVERAGE_FOR_STRESS, MIN_BALANCE)

@njit(cache=True)
def simulate_turbo(o,h,l,c,fx,sp_snap,day,mon,tod,secs,atr,sig,stops,
             spread,slippage,swap_day,monthly,oz_step,leverage,observed_spread, mode, threshold, start, broker_lev, halt_dd):
    balance=start
    paid=start
    traded=0.0
    vault=0.0
    activated=False
    alltime_peak=start
    alltime_dd=0.0
    total_m5_peak=start
    total_m5_dd=0.0
    closed_peak=start
    m5_peak=start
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
    drs=np.empty(N,np.int8);vaults=np.empty(N,np.float64);ntr=0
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
            and balance>=10. and alltime_dd<halt_dd and balance>day_start*.98
            and i-last_exit>1 and fx[i]>0):
            side=sig[i-1]
            ep=o[i]+sp+slippage if side==1 else o[i]-slippage
            sl=stops[i-1] if side==1 else stops[i-1]+sp
            dist=side*(ep-sl)
            rough_cost=sp+2*slippage+2*COMMISSION_SIDE*ep
            if dist>max(1.,1.3*rough_cost) and dist<12*atr[i]:
                # Switch from speculative 100x to defensively risk-sized positions.
                switch_to_risk = activated and (mode in (1,2,6,7))
                if leverage==0 or switch_to_risk:
                    per_oz=dist+2*slippage+COMMISSION_SIDE*(ep+sl)
                    risk_fraction=0.02 if mode==2 else RISK
                    planned=balance*risk_fraction*fx[i]/per_oz
                    capped=balance*MAX_NOTIONAL_LEVERAGE*fx[i]/ep
                    ask_qty=min(planned,capped)
                else:
                    # Stress test: actual position exposure of 100x or 200x.
                    ask_qty=min(balance*leverage*fx[i]/ep,
                                balance*broker_lev*.95*fx[i]/ep)
                q=np.floor(min(ask_qty,1500.)/oz_step+1e-9)*oz_step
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
                maintenance=.5*qty*entry/broker_lev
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
            # On each closed winning trade, transfer a fraction of PROFIT
            # into segregated reserve with no cross-margin or clawback.
            if mode==3 and booked>0.0:
                transfer=.75*booked
                balance-=transfer;vault+=transfer
            if mode==4 and booked>0.0:
                transfer=.90*booked
                balance-=transfer;vault+=transfer
            if mode in (1,2) and balance>=threshold:
                activated=True
            if mode==7 and balance>=threshold:
                activated=True
            if mode in (5,6) and not activated and balance>=threshold:
                transfer=max(0.,balance-start)
                balance-=transfer;vault+=transfer
                activated=True
            alltime_peak=max(alltime_peak,balance+vault)
            alltime_dd=max(alltime_dd,1.-(balance+vault)/alltime_peak)
            total_m5_peak=max(total_m5_peak,balance+vault)
            total_m5_dd=max(total_m5_dd,1.-(balance+vault)/total_m5_peak)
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
            levs[ntr]=lev_eff;balances[ntr]=balance;cash_paid[ntr]=paid;vaults[ntr]=vault
            entry_px[ntr]=entry;stop_px[ntr]=stop;target_px[ntr]=target;drs[ntr]=dr
            ntr+=1
            active=False;last_exit=i
        else:
            # M5 end-of-bar mark-to-market; still NOT tick-level intratrade DD.
            mark=c[i]-slippage if dr==1 else c[i]+sp+slippage
            unreal=((mark-entry)*qty*dr-COMMISSION_SIDE*qty*(entry+mark)-swap)/fx[i]
            eq=balance+unreal
            total_m5_peak=max(total_m5_peak,eq+vault)
            total_m5_dd=max(total_m5_dd,1.-(eq+vault)/total_m5_peak)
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
        if ntr>=N:
            raise ValueError('Trade log capacity exceeded at final close')
        open_ix[ntr]=beg;exit_ix[ntr]=i;wins[ntr]=booked;reason[ntr]=3
        levs[ntr]=lev_eff;balances[ntr]=balance;cash_paid[ntr]=paid;vaults[ntr]=vault
        entry_px[ntr]=entry;stop_px[ntr]=stop;target_px[ntr]=target;drs[ntr]=dr
        ntr+=1
    alltime_peak=max(alltime_peak,balance+vault)
    alltime_dd=max(alltime_dd,1.-(balance+vault)/alltime_peak)
    total_m5_peak=max(total_m5_peak,balance+vault)
    total_m5_dd=max(total_m5_dd,1.-(balance+vault)/total_m5_peak)
    totals=np.array([balance,paid,traded,100*max_closed_dd,100*max_m5_equity_dd,vault,balance+vault,100*alltime_dd,100*total_m5_dd])
    return (totals,open_ix[:ntr],exit_ix[:ntr],wins[:ntr],reason[:ntr],
            levs[:ntr],balances[:ntr],cash_paid[:ntr],entry_px[:ntr],
            stop_px[:ntr],target_px[:ntr],drs[:ntr],vaults[:ntr])


