"""Run offline regression checks against the CSV snapshot shipped with the repo."""
import subprocess
import sys
import tempfile
from pathlib import Path
import pandas as pd
import numpy as np

ROOT = Path(__file__).resolve().parent

def require(condition, message):
    if not condition:
        raise ValueError(message)

def run(script, folder):
    subprocess.run([sys.executable, str(ROOT/script), '--data', str(ROOT), '--out', str(folder)],
                   cwd=ROOT, check=True, stdout=subprocess.DEVNULL)

def main():
    with tempfile.TemporaryDirectory() as tmp:
        out = Path(tmp)
        run('V16_DemoReplay.py', out)
        for name in ['Demo_Summary.csv', 'Demo_Trades.csv', 'Demo_Equity.csv']:
            actual = pd.read_csv(out/name)
            expected = pd.read_csv(ROOT/'Demo_Lokal'/name)
            pd.testing.assert_frame_equal(actual, expected, check_dtype=False, atol=1e-7, rtol=1e-9)
        print('V16 replay matches archive', flush=True)
        for script, file, count, keys in [
            ('V20_Test.py','V20_Vergleich.csv',50,['period','model','cost']),
            ('V20_Turbo_Test.py','V20_TurboStress.csv',60,['period','start','broker_lev_assumed','mode'])]:
            run('V20/'+script, out)
            data = pd.read_csv(out/file)
            require(len(data)==count and not data.duplicated(keys).any(), file+' scenario count')
            require(np.isfinite(data[['start','end','trades','reserve']]).all().all(), file+' invalid values')
            require((data.trades>=0).all() and data.trades.sum()>0, file+' invalid trade counts')
            if 'balance' in data:
                np.testing.assert_allclose(data.end,data.balance+data.reserve,atol=1e-6)
            else:
                for row in data.query("period=='full' and cost==1.5").itertuples():
                    if row.model.startswith('Getrennt_'):
                        continue
                    trades=pd.read_csv(out/(row.model+'_Trades.csv'))
                    require(len(trades)==row.trades, row.model+' trade count')
                    require((pd.to_datetime(trades.exit)>=pd.to_datetime(trades.entry)).all(),row.model+' trade dates')
                    np.testing.assert_allclose(row.end,row.start+trades.pnl.sum(),atol=1e-6)
            print(file, count, 'OK', flush=True)

if __name__ == '__main__':
    main()
