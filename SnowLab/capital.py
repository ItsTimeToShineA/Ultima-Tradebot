"""Equal-weight quarterly results of separate, fixed-deposit MT5 tests."""
from . import shield,desk,lab
from statistics import median,mean
AMOUNTS=(100,500,5000)
def path(amount,name):
    root=desk.ROOT/'Dynamik'
    return (root if amount==5000 else root/str(amount))/name

def results(amount):
    series=[]
    for name in shield.QUARTERS:
        p=path(amount,name)
        a,t,_,paid,b=desk.load(p)
        if paid!=amount or a['monthly_payments'] or not a['depth_only']:
            raise ValueError(f'Abweichende Einstellungen in {p}')
        series.append((name,float(b-paid),float(a['equity_dd_pct']),len(t)))
    return series

def summary(amount):
    runs=results(amount)
    values=[v for _,v,_,_ in runs]
    return (amount,mean(values),median(values),min(values),max(values),sum(v<0 for v in values),
            sum(n==0 for _,_,_,n in runs),max(dd for _,_,dd,_ in runs))

if __name__=='__main__':
    for amount in AMOUNTS[:-1]:
        for name in shield.QUARTERS:
            if not (path(amount,name)/'Kurzbericht.txt').exists():
                shield.run(name,depth=True,capital=amount)
