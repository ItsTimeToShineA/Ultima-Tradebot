import pandas as pd
from scalp import OUT
for filename in ['trades','stocks_trades']:
    t=pd.read_csv(OUT/(filename+'.csv.gz'))
    t=t[t.date>='2021']
    keys=(['signal','filter','hold','side'] if filename=='trades' else ['model','hold','side'])
    t.groupby(keys).agg(n=('net','size'),gross_bp=('gross','mean'),cost_bp=('cost','mean'),net_bp=('net','mean')).to_csv(OUT/(filename+'_sides.csv'))
