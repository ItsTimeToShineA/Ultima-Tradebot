"""Build the tester-only K5/K10 wick filter on top of StartSchutz."""
from . import mt5, regime


NAME = "WickPhase"
PRESSURE = "WickDruck"

# SnowFrame loads broker bars from shift 1. Its O/H/L/C accessors mirror
# candles for short signals, so the same price comparisons work on both sides.
_WICK_FILTER = """bool WickPhaseAllows(datetime t, int k, int d)
{
   const int setupBars=6, contextMoves=4;
   datetime cutoff=t-setupBars*300;
   int prior=g15.At(cutoff);
   if(prior<0 || !g15.Continuous(prior,contextMoves+1) ||
      cutoff-g15.End(prior)>=900 || g5.End(0)!=t || !g5.Continuous(0,setupBars))
   {
      AuditEvent(t,k,d,"WICK_PHASE","mode=unavailable allow=1");
      return true;
   }
   double low=g15.Lo(d,prior,contextMoves+1), high=g15.Hi(d,prior,contextMoves+1);
   double span=high-low;
   double signalRange=g5.H(d)-g5.L(d);
   if(span<=0 || signalRange<=0)
   {
      AuditEvent(t,k,d,"WICK_PHASE","mode=unavailable allow=1");
      return true;
   }
   double path=0;
   for(int i=prior;i<prior+contextMoves;i++)
      path+=MathAbs(g15.C(d,i)-g15.C(d,i+1));
   double efficiency=(path>0?(g15.C(d,prior)-g15.C(d,prior+contextMoves))/path:0);
   double edge=low+span*0.25;
   double rejection=0;
   for(int j=0;j<setupBars;j++)
   {
      double barLow=g5.L(d,j), barLength=g5.H(d,j)-barLow;
      if(barLength>0 && barLow<=edge)
      {
         double wick=MathMin(g5.O(d,j),g5.C(d,j))-barLow;
         rejection=MathMax(rejection,wick/barLength);
      }
   }
   double opposing=(g5.H(d)-MathMax(g5.O(d),g5.C(d)))/signalRange;
   bool reclaim=g5.C(d)>=low+span*0.5;
   string mode="range";
   bool allow=rejection>=1.0/3.0;
   if(efficiency>=0.35)
   {
      mode="continuation";
      allow=opposing<=1.0/3.0;
   }
   else if(efficiency<=-0.35)
   {
      mode="countertrend";
      allow=allow && reclaim;
   }
   string detail=StringFormat("mode=%s allow=%d eff=%.8f wick=%.8f opp=%.8f reclaim=%d",
                              mode,(int)allow,efficiency,rejection,opposing,(int)reclaim);
   AuditEvent(t,k,d,"WICK_PHASE",detail);
   return allow;
}
"""


def pressure_filter():
    pressure = """      if(barLength>0)
      {
         double bodyLow=MathMin(g5.O(d,j),g5.C(d,j));
         double bodyHigh=MathMax(g5.O(d,j),g5.C(d,j));
         double lowerWick=bodyLow-barLow, upperWick=g5.H(d,j)-bodyHigh;
         wickPressure+=(lowerWick-upperWick)/barLength;
      }
"""
    code = mt5.replace_once(_WICK_FILTER, "double rejection=0;", "double rejection=0, wickPressure=0;")
    edge_check = "      if(barLength>0 && barLow<=edge)"
    code = mt5.replace_once(code, edge_check, pressure + edge_check)
    mode = '   string mode="range";'
    code = mt5.replace_once(code, mode, """   wickPressure/=setupBars;
   double trend=efficiency;
   efficiency=(trend+wickPressure)/2.0;
""" + mode)
    audit = '   AuditEvent(t,k,d,"WICK_PHASE",detail);'
    return mt5.replace_once(code, audit,
                            '   detail+=StringFormat(" trend=%.8f pressure=%.8f",trend,wickPressure);\n' + audit)


def build(dest, name=NAME):
    if name not in (NAME, PRESSURE):
        raise ValueError(f"Unknown wick filter {name}")
    source = regime.build(dest, regime.NAME)
    file = source / "WickPattern" / mt5.EA
    code = file.read_text(encoding="utf-8-sig")
    entry = "void Enter(SnowSignal &s,datetime t,bool v205Flipped=false)"
    gate = pressure_filter() if name == PRESSURE else _WICK_FILTER
    code = mt5.replace_once(code, entry, gate + "\n" + entry)
    # StartPair and the existing learner have already observed this candidate.
    # This gate only changes new entries that the baseline would still consider.
    trade_check = '   if(!CanAct()){Skip(t,k,d,"ORDERS_DISABLED");return;}'
    code = mt5.replace_once(code, trade_check, '''   if((k==5 || k==10) && secondLimit<=0 && !WickPhaseAllows(t,k,d))
   {Skip(t,k,d,"WICK_PHASE");return;}
''' + trade_check)
    file.write_text(code, encoding="utf-8-sig")
    return source


def verify_fields(mode, details):
    """Check a native decision against its logged features, allowing for rounding."""
    if isinstance(details, str):
        details = dict(field.split("=", 1) for field in details.split())
    if details.get("mode") != mode or details.get("allow") not in ("0", "1"):
        raise ValueError("Invalid wick decision")
    allowed = details["allow"] == "1"
    if mode == "unavailable":
        if not allowed or set(details) != {"mode", "allow"}:
            raise ValueError("Invalid wick fallback")
        return True

    required = {"mode", "allow", "eff", "wick", "opp", "reclaim"}
    if set(details) not in (required, required | {"trend", "pressure"}):
        raise ValueError("Incomplete wick measurements")
    efficiency = float(details["eff"])
    rejection = float(details["wick"])
    opposing = float(details["opp"])
    if not (-1 <= efficiency <= 1 and 0 <= rejection <= 1 and 0 <= opposing <= 1
            and details["reclaim"] in ("0", "1")):
        raise ValueError("Invalid wick measurements")

    # The tester writes eight decimal places, so two underlying values on
    # either side of an exact threshold can have the same audit text.
    tolerance = 0.000000005000001
    if "pressure" in details:
        trend, pressure = float(details["trend"]), float(details["pressure"])
        if not (-1 <= trend <= 1 and -1 <= pressure <= 1
                and abs((trend + pressure) / 2 - efficiency) <= 2 * tolerance):
            raise ValueError("Wick score inconsistent with M15 and M5 measurements")
    if mode == "continuation" and efficiency >= 0.35 - tolerance:
        margin = 1 / 3 - opposing
    elif mode == "countertrend" and efficiency <= -0.35 + tolerance:
        margin = rejection - 1 / 3 if details["reclaim"] == "1" else -1
    elif mode == "range" and abs(efficiency) <= 0.35 + tolerance:
        margin = rejection - 1 / 3
    else:
        raise ValueError("Wick phase inconsistent with efficiency")
    if (allowed and margin < -tolerance) or (not allowed and margin > tolerance):
        raise ValueError("Wick decision inconsistent with measurements")
    return allowed
