from pathlib import Path
import subprocess,os,csv
out=Path('Sensitivitaet')
out.mkdir(exist_ok=True)
env=dict(os.environ,SNOW_OUT='Sensitivitaet',SNOW_JOBS=','.join(f'203 1 {r} 1756684800 1797033600 5000' for r in range(0,96,8)),P77B_STAGE='1',P76_SHOCK='0',PHASE65_STRESS='0',PHASE65_VARIANTS='1')
subprocess.run([str(Path('varianten.exe').resolve()),'Phase59/extended'],env=env,cwd='.',check=True)
for r in csv.DictReader(open(out/'full_results_0_0.csv')):print(r['period'],r['return_pct'],r['trades'])
