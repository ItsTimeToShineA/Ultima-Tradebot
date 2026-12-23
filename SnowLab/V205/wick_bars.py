"""Export closed GOLD.pro M5 BID candles from the same broker's MT5 tester."""
import csv
from collections import Counter
from datetime import date, datetime, timedelta, timezone
from math import isfinite
from pathlib import Path
import runpy
import tempfile

from . import mt5


# First/last expected trading sessions, inclusive, and export day after the window.
WINDOWS = {
    "GoldQ422": (date(2022, 10, 3), date(2022, 12, 30), date(2023, 1, 3), "GOLD-Q422.csv"),
    "GoldH122": (date(2022, 1, 3), date(2022, 6, 30), date(2022, 7, 5), "GOLD-H122.csv"),
}


_EXPORT = """#property strict
input string AuditTag="";
int OnInit()
{
   if(!MQLInfoInteger(MQL_TESTER) || StringFind(AuditTag,"Mod")!=0 || _Symbol!="GOLD.pro")
      return INIT_FAILED;
   return INIT_SUCCEEDED;
}
void OnTick(){}
double OnTester()
{
   const datetime start=D'WINDOW_START', end=D'WINDOW_END';
   if(TimeCurrent()<end) return -1;
   string file="SNOW5_R1_"+AuditTag+"_GOLD.pro.csv";
   int handle=FileOpen(file,FILE_WRITE|FILE_CSV|FILE_COMMON|FILE_ANSI,',');
   if(handle==INVALID_HANDLE) return -1;
   MqlRates rates[];
   for(datetime week=start;week<end;week+=604800)
   {
      datetime until=week+604799;
      if(until>=end) until=end-1;
      int count=CopyRates(_Symbol,PERIOD_M5,week,until,rates);
      // A trailing Saturday after the final full week can have zero bars.
      for(int i=0;i<count;i++)
         FileWrite(handle,(long)rates[i].time,rates[i].open,rates[i].high,rates[i].low,rates[i].close);
   }
   FileClose(handle);
   return 1;
}
"""


def validate_csv(path, window="GoldQ422"):
    first, last, _, _ = WINDOWS[window]
    start = datetime.combine(first, datetime.min.time(), timezone.utc).timestamp()
    end = datetime.combine(last + timedelta(days=1), datetime.min.time(), timezone.utc).timestamp()
    previous = 0
    sessions = set()
    bars_per_week = Counter()
    with Path(path).open(newline="", encoding="ascii") as handle:
        for record in csv.reader(handle):
            if len(record) != 5:
                raise ValueError("Invalid MT5 candle record")
            epoch = int(record[0])
            prices = tuple(map(float, record[1:]))
            if not all(isfinite(x) and x > 0 for x in prices):
                raise ValueError("Invalid MT5 price")
            open_, high, low, close = prices
            if not low <= min(open_, close) <= max(open_, close) <= high:
                raise ValueError("Inconsistent MT5 OHLC")
            if not (start <= epoch < end and epoch > previous and epoch % 300 == 0):
                raise ValueError("MT5 candle outside expected grid or out of order")
            previous = epoch
            session = datetime.fromtimestamp(epoch, timezone.utc).date()
            sessions.add(session)
            bars_per_week[session.isocalendar().week] += 1
    if not sessions or min(sessions) != first or max(sessions) != last:
        raise ValueError(f"MT5 candle export does not reach both ends of {window}")
    # The complete Monday–Sunday weeks must include multiple sessions even
    # around exchange holidays. Spot gold has routine daily/weekend gaps.
    for week in range(first.isocalendar().week, last.isocalendar().week + 1):
        if bars_per_week[week] < 600 or sum(day.isocalendar().week == week for day in sessions) < 3:
            raise ValueError(f"Missing GOLD.pro M5 history in week {week}")


def ensure_holdout_bars(root, window="GoldQ422"):
    """Reuse a validated CSV or run an isolated, trade-free historical export."""
    first, last, export_day, filename = WINDOWS[window]
    destination = Path(root) / "WickStudy" / filename
    destination.parent.mkdir(exist_ok=True, parents=True)
    if destination.exists():
        try:
            validate_csv(destination, window)
            return destination
        except (ValueError, UnicodeError):
            pass
    with tempfile.TemporaryDirectory(dir=destination.parent) as work:
        source = mt5.build(Path(work) / "source", "Dynamik")
        script = _EXPORT.replace("WINDOW_START", first.strftime("%Y.%m.%d"))
        script = script.replace("WINDOW_END", (last + timedelta(days=1)).strftime("%Y.%m.%d"))
        (source / "Bars.mq5").write_text(script, encoding="utf-8-sig")
        # The standard bars=True option replaces the EA with the export source.
        # Run after the last requested day so every requested interval has already closed.
        output = Path(work) / "export"
        output.mkdir()
        # This single-symbol export needs no conversion quotes. Keep the
        # shared runner intact and alter only the isolated tester configuration.
        runner = source / "tester.py"
        code = mt5.replace_once(runner.read_text(encoding="utf-8-sig"),
                                'Currency={"USD" if gold_usd else "EUR"}',
                                'Currency={"USD" if gold_usd or bars else "EUR"}')
        runner.write_text(code, encoding="utf-8")
        run = runpy.run_path(str(runner))["run"]
        tag = run("WickPattern", 1500, output, export_day, export_day, bars=True)
        csv_path = output / f"SNOW5_R1_{tag}_GOLD.pro.csv"
        validate_csv(csv_path, window)
        csv_path.replace(destination)
    return destination
