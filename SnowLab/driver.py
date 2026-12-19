"""Generate a separate C++ runner. Original source and outputs are read only."""
import hashlib
from pathlib import Path
SOURCE='90f50f48f1931deec5e68816bfb1922a295e2fbcbc82bf02b26c45dc8e656fe3'
WAVE='Phase77_ParetoWave2'
def generate(root):
    b=(root/WAVE/'engine.cpp').read_bytes()
    if hashlib.sha256(b).hexdigest()!=SOURCE:
        raise ValueError('Unbekannte C++-Version')
    s=b.decode()
    start=s.index(' for(auto [period,start,end]:periods)',s.index('unordered_map<int,int> trims;'))
    end=s.index('  diag=false;',start)
    s=s[:start]+''' if(cid!=202 && cid!=203)continue;
 for(string job:split(getenv("SNOW_JOBS"))){
  istringstream line(job);
  int model,cost,rule;long start,end;double starting;
  if(!(line>>model>>cost>>rule>>start>>end>>starting))throw runtime_error("job");
  if(cid!=model)continue;
  string period="job"+to_string(rule)+"_"+to_string(start)+"_"+to_string(end);
  lcost=cfg.costcap;daily_costlimit=.07;pat_cost=learn_cost=extra_cost=.10;
  trim77b=0;
  if(rule==1)lcost=daily_costlimit=.10;
  if(rule==2)lcost=daily_costlimit=.15;
  if(rule==3)pat_cost=learn_cost=extra_cost=.15;
  if(rule==4||rule==5){lcost=daily_costlimit=.10;pat_cost=learn_cost=extra_cost=.15;}
  if(rule==5||rule==6)trim77b=1;
''' +s[end:]
    return s.replace('"Phase77_ParetoWave2/"+tag','string(getenv("SNOW_OUT"))+"/"+tag').replace('"Phase77_ParetoWave2/run_', 'string(getenv("SNOW_OUT"))+"/run_')
