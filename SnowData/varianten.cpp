#define TEST_ENGINE
#include <algorithm>
#include <array>
#include <bitset>
#include <cassert>
#include <cerrno>
#include <cfloat>
#include <climits>
#include <cmath>
#include <cstdint>
#include <cstdio>
#include <cstdlib>
#include <cstring>
#include <ctime>
#include <deque>
#include <fstream>
#include <functional>
#include <iomanip>
#include <iostream>
#include <limits>
#include <map>
#include <numeric>
#include <queue>
#include <random>
#include <set>
#include <sstream>
#include <stdexcept>
#include <string>
#include <tuple>
#include <unordered_map>
#include <unordered_set>
#include <utility>
#include <vector>
#include <chrono>
using namespace std;
double factor_test=1;bool omit9=false,ignore9=false;
struct Bar{long t;double o,h,l,c,sp,prev,fx,age;int s[5];double v[5];};
struct Spec{double point,step,minq,maxq,margin;};
double reserve76=0.; int shockmode76=0; vector<double> ranges76[3];
struct Config77{int scope,mode,ctx,early;double arm;};
Config77 c77{};int trim77b=0;
double trim77b_factor(int m,int k,int d,long t,double eq,double peak);
bool scope77(int m,int k,int sc){return m==0&&(sc==1?k==4:sc==2?(k==0||k==4||k==5):sc==3?k<=5:sc==4?(k==7||k==10||k==11):false);}
struct Quote{double bid=0,sp=0,fx=0,age=1e9;long t=0;};
struct Pos{int m,k,d;double q,ep,sl,tp,risk,fee,swap;long t;double initial_sl,best; double budget=0,used=0,orig_ep=0,orig_dist=0; int legs=1; long last=0; double cost_ratio=0; int ctx=0; bool target_extended=false; bool partial_done=false; double partial_pnl=0,partial_qty=0,partial_risk=0; double mfe72=0,mae72=0; bool held72=false;double pending_sl73=0;};
struct Trade{int m,k,d;long start,end;double q,ep,xp,risk,pnl,sl,tp;string reason;int leg=1; double campaign_budget=0,prior_loss=0;double mfe72=0,mae72=0,partial_qty72=0;};
vector<Bar> feeds[3];Spec specs[3];
string names[]={"GOLD.pro","US100.pro","USDJPY.pro"};
double rr[]={4,4,4,2.25,4.8,4,1.5,3,3,3,3,3,3};int hold[]={7200,60,480,180,720,240,240,360,180,180,180,180,180};
vector<string> split(string s){vector<string>v;stringstream ss(s);while(getline(ss,s,','))v.push_back(s);return v;}
void load(string dir){
 string files[]={"gold.csv","US100.csv","USDJPY.csv"};
 for(int m=0;m<3;m++){ifstream in(dir+"/"+files[m]);string l;
 while(getline(in,l)){auto a=split(l);if(a.size()!=19)throw runtime_error("bad bar");Bar b{};b.t=stol(a[0]);double *p[]={&b.o,&b.h,&b.l,&b.c,&b.sp,&b.prev,&b.fx,&b.age};for(int i=0;i<8;i++)*p[i]=stod(a[i+1]);for(int i=0;i<5;i++){b.s[i]=stoi(a[9+i]);b.v[i]=stod(a[14+i]);}if(!feeds[m].empty()&&b.t<=feeds[m].back().t)throw runtime_error("unsorted");feeds[m].push_back(b);}
 if(feeds[m].empty())throw runtime_error("empty");}
 ifstream in(dir+"/registry.csv");string l;getline(in,l);while(getline(in,l)){auto a=split(l);for(int m=0;m<3;m++)if(a[0]==names[m])specs[m]={stod(a[1]),stod(a[2]),stod(a[3]),stod(a[4]),stod(a[5])};}
 for(auto s:specs)if(!(s.point>0&&s.step>0&&s.minq>0&&s.maxq>=s.minq&&s.margin>0))throw runtime_error("spec");
}
void prepare_ranges76(){
 for(int m=0;m<3;m++){auto &v=feeds[m];auto &r=ranges76[m];r.resize(v.size());double sum=0;
  for(size_t i=0;i<v.size();i++){if(i){sum+=v[i-1].h-v[i-1].l;if(i>60)sum-=v[i-61].h-v[i-61].l;}r[i]=i?max(sum/min<size_t>(i,60),v[i-1].h-v[i-1].l):0.;}
 }
}
double round_px(double x,double step,int d){return (d>0?ceil(x/step-1e-8):floor(x/step+1e-8))*step;}
double qty_floor(double q,double step){return floor(max(0.,q)/step+1e-8)*step;}
struct Policy{double core,extra,total;bool slot;};
vector<Policy> policies={{0.02,0.01,0.02,false},{0.01,0.01,0.02,false},{0.0075,0.01,0.02,false},{0.01,0.0075,0.02,false},{0.01,0.005,0.02,false},{0.015,0.01,0.015,false},{0.01,0.01,0.01,false},{0.005,0.005,0.005,false},{0.02,0.01,0.02,true},{0.01,0.01,0.01,true},{0.01,0.01,0.02,true},{0.02,0.005,0.02,true}};

double additional_risk=0.; unordered_set<long> additional_times; 
int scenario67=0, globalcap67=1000000, modulecap67=6, poscap67=2; bool allow_other67=false; int dayfills67=0; ofstream dailylog; int phase65=0, stress65=0; int phase64=0; int phase63=0; int phase62=0; int alloc_variant=0, phase61=0, riskmode61=0, exit61=0, slot61=0; long ext61=0, slotfills61=0; bool diag=false; ofstream sizeaudit; int selection_variant=0, rank_kind=0; bool relax_hierarchy=false, raw_enabled=false, seed_prior=false;
unordered_map<long,pair<int,double>> supplemental;
struct PriorTrade {int m,k,d,cost;long exit;double R;}; vector<PriorTrade> prior_trades;
 int daily_id=0;double daily_risk=.0025,daily_width=1.5,daily_costlimit=1.;struct CandleSignal{int side=0;double stop=0;}; int id68=0, hyp68[2]={}, guard68=0; double risk68=.0035; unordered_map<long,array<CandleSignal,8>> sig68[2]; unordered_map<long,array<int,2>> wick_exits; int orb_mode=0; double arm_r=0,trail_r=0; int rev_carry=0; int carry_exit_mode=0; int swapstress=1; unordered_map<long,int> trendbreak; int flip_mode=0; int candle_id=0;double candle_risk=.0025;unordered_map<long,array<CandleSignal,8>> candles;unordered_map<long,array<CandleSignal,9>> dailies;double reversal_risk=.005;int long_id=0;unordered_map<long,array<double,8>> longs;int gate_id=0;unordered_map<long,vector<int>> s2flags;int policy_id=8;int context_id=0;unordered_map<long,vector<int>> context;
// mode=0 baseline, 1 split only, 2 controlled scale-in, 3 stop-and-retry.
int mode=0,scope=2,waitbars=3,maxadds=1,reserve=2,trigger=1,direction=0,expiry=90,quality=0; double retryrr=0;
int wait_for(int k){if(waitbars==0)return (k==1||k==3||k==6)?2:(k==2||k==5)?5:3;return waitbars;}
bool eligible(int m,int k){return m==0&&k<8&&(scope==0?(k==6||k==7):scope==1?(k==1||k==3||k==4||k==5||k==6||k==7):true);}
int extra_id=4,session_start=1,session_end=21,learn_id=0,preempt=0,altgate=-1;
int exitmode=0,exscope=0;double arm=.75,lockr=0.;int age_min=30;double cut=.04,high_arm=1.;
double atrmin=0,atrmax=100;int atrmode=0;unordered_map<long,double> atrh;int throttle=0,thmod=0,thn=2,thdays=3; int repair_id=0,sniper_rule=0,loss_rule=0,repair_scope=0;double repair_risk=.0025;unordered_map<long,array<CandleSignal,10>> repair;
int new_id=0,core_filter=0,session_scope=0,session_filter=0,weekday_filter=0,partial_scope=0; double new_risk=.0025,partial_arm=1.,partial_fraction=.5; bool partial_lock=false; unordered_map<long,array<CandleSignal,8>> novel;
int pat_id=0,pat_preempt=0;double pat_risk=.0025,pat_cost=.1;unordered_map<long,array<CandleSignal,7>> patterns;int optim=0,os=0;double p1=0,p2=0;int protect_module=-1;
bool oeligible(int m,int k){return m==0&&(os==0?k==7:os==1?k==8||k==9:os==2?k==3||k==4||k==5||k==6:os==3?k==0||k==2:os==4?k<7:true);}
bool exeligible(int m,int k){return m==0&&(exscope==0?k==7:exscope==1?k==8||k==9:exscope==2?k==3||k==4||k==5||k==6:exscope==3?k==0||k==2:exscope==4?k<7:true);}double alt_risk=.0025;double learn_risk=.0025,learn_cost=.1;unordered_map<long,array<CandleSignal,6>> learned;double extra_risk=.0025,extra_cost=.15;unordered_map<long,array<CandleSignal,8>> extras;ofstream audit;bool auditing=false;
struct Guard71{int id,scenario,off,regime,cost,dd,streak,concentration,eur;};
Guard71 g71{0,21,-1,0,0,0,0,0,0};
struct Regime71{double er,dir,vol;}; unordered_map<long,Regime71> reg71[2];
bool disabled71(int m,int k){return g71.off==(m==0?k:12);}
double adjustment71(int m,int k,int d,long t,double friction,double eq,double peak,int streak){
 double a=1.;
 if(g71.regime&&m<2){auto it=reg71[m].find(t-t%900);if(it!=reg71[m].end()){
   auto r=it->second; bool trend=m==1||k==1||k==2||k==3||k==8; bool rev=m==0&&(k==5||k==6||k==7||k==10||k==11);
   if((g71.regime==1||g71.regime==3)&&r.vol>1.75)a*=.5;
   if(g71.regime==2||g71.regime==3){if((trend&&r.er<=.2)||((trend||rev)&&r.er>=.5&&r.dir*d<0))a*=.5;}
 }}
 if(g71.cost==1&&friction>.05)a*=.5;
 if(g71.cost==2&&friction>.08)a*=.5;
 if(g71.cost==3){if(friction>.10)return 0.;if(friction>.05)a*=.5;}
 double D=max(0.,1.-eq/max(peak,1.));
 if(g71.dd==1)a*=D>=.15?.25:D>=.10?.5:D>=.05?.75:1.;
 if(g71.dd==2)a*=D>=.10?.5:D>=.075?.75:1.;
 if(g71.streak&&streak>=3)a*=.5;
 return a;
}
struct Manage72{int id,ref,scope,lock;double trigger,lockparam;int early,extend;double partial,fraction;int sw;double target;int escope,hscope,ddguard,xscope,xlock;double xarm,xlevel;int xearly;};
Manage72 g72{};
bool scope72(int m,int k,int d,int group=0){if(m!=0)return false;switch(group?group:g72.scope){case 1:return k==7&&d>0;case 2:return k==10&&d<0;case 3:return (k==7&&d>0)||(k==10&&d<0);case 4:return (k==7&&d<0)||(k==10&&d>0);case 5:return k==7||k==10;case 6:return k>=8&&k<=11;default:return false;}}
bool scope74(int m,int k,int d){if(m!=0)return false;switch(g72.xscope){case 1:return k==11;case 2:return (k==7&&d<0)||k==10;case 3:return k==7||k==10||k==11;default:return false;}}
struct Confirmation{int d=0;double lo=0,hi=0;bool wick=false,impulse=false;};
unordered_map<long,Confirmation> confirm;
unordered_map<long,int> trends,htrends;
int htrend_at(long t){auto it=htrends.find(t-t%300);return it==htrends.end()?0:it->second;}

int trend_at(long t){auto it=trends.find(t-t%300);return it==trends.end()?0:it->second;}
int context_grade(long t,int d){int m=trend_at(t);int h=htrend_at(t);return (m==d)+(h==d)-(m==-d)-(h==-d);}
double trim77b_factor(int m,int k,int d,long t,double eq,double peak){double dd=max(0.,1.-eq/max(peak,1.));if(trim77b==1&&dd>=.10)return .75;if(trim77b==2&&dd>=.125)return .75;if(trim77b==3&&dd>=.10&&m==0&&(k==7||k==10||k==11)&&context_grade(t,d)<=-1)return .5;return 1.;}
// New module allocations are explicit hypotheses, never an increase of the aggregate 2% gate.
// Calculated BEFORE all existing discounts, blocks, and risk/margin/notional tests.
bool weak64(int d,long t){int h=(int(t%86400/3600)+24+(stress65==2?1:stress65==3?-1:0))%24;return d>0?(h>=8&&h<17):(h>=8&&h<13||h>=17);}
double session64(int k,int d,long t){
 if(k!=7)return 1.;
 int h=t%86400/3600;
 if((phase64==1||phase64==2||phase64==3)&&d>0&&h>=13&&h<17)return phase64==1?.75:phase64==2?.5:0.;
 if((phase64==4||phase64==5||phase64==9||phase64==10||phase64==13)&&weak64(d,t))return phase64==5?0.:.5;
 return 1.;
}
double quality65(int k,int d,long t,double friction,double eq,double peak){
 if(k<3||k>11)return 1.;
 if((phase65==2||phase65==3)&&friction>.05)return .5;
 if((phase65==4||phase65==5)&&k==7&&friction>.05)return .5;
 if((phase65==6||phase65==7)&&k==7&&context_grade(t,d)<0)return .5;
 if((phase65==8||phase65==9)&&k==7&&context_grade(t,d)<0&&1.-eq/max(peak,1.)>=.05)return .5;
 return 1.;
}
double adjust62(double frac,int k,int d,long t,double eq,double peak,double friction){
 if(k<3||k>11)return frac;
 double D=max(0.,1.-eq/max(peak,1.)); int g=context_grade(t,d);
 // Hypotheses over P62: selectively raise budget only at low DD, cheap entries, or specific modules.
 if(phase63>=3&&phase63<=12){
   double b=D<.05?.015:D<.075?.0125:D<.12?.01:.0075;
   if(phase63==3&&D<.05&&friction<=.04)b=.0175;
   if(phase63==4&&D<.05&&friction<=.035)b=.02;
   if(phase63==5&&D<.05&&friction<=.05&&g==2)b=.02;
   if(phase63==6&&D<.05&&k!=7)b=.0175;
   if(phase63==7&&D<.05&&k!=7&&friction<=.05)b=.02;
   if(phase63==8&&D<.05&&(k==4||k==5||k==6))b=.02;
   if(phase63==9&&D<.05&&(k==4||k==8||k==9||k==10))b=.02;
   if(phase63==10&&k==7&&d>0)b*=.75;
   if(phase63==11&&k==7&&d>0)b*=.5;
   if(phase63==12&&k==7&&d>0&&g<2)b*=.5;
   return b;
 }
 if(phase63>=13&&phase63<=17){
   double b=D>=.10?.0075:friction<=.06&&D<.075?.015:frac;
   if(phase63==13&&D<.05&&friction<=.035)b=.0175;
   if(phase63==14&&D<.05&&friction<=.035)b=.02;
   if(phase63==15&&D<.05&&g==2&&friction<=.05)b=.02;
   if(phase63==16&&D<.05&&k!=7&&friction<=.05)b=.02;
   if(phase63==17&&k==7&&d>0)b*=.75;
   return b;
 }

 double base=0.;double dd=max(0.,1.-eq/max(peak,1.));
 if(phase62==2)base=.0125;
 if(phase62==3)base=.015;
 if(phase62==4)base=.02;
 if(phase62==5&&k==7)base=.0125;
 if(phase62==6&&k==7)base=.015;
 if(phase62==7&&k==7)base=.02;
 if(phase62==8&&k>=3&&k<=6)base=.015;
 if(phase62==9&&(k==4||k==5||k==6))base=.015;
 if(phase62==10&&k==7&&d<0)base=.015;
 if(phase62==11&&context_grade(t,d)==2&&friction<=.05)base=.015;
 if(phase62==12)base=dd<.075?.015:.01;
 if(phase62==13&&k>=8)base=.015;
 if(phase62==14&&k==7&&d>0)base=.015;
 if(phase62==20)base=dd<.075?.0125:.01;
 if(phase62==21)base=dd<.075?.02:.01;
 if(phase62==22&&k!=7)base=.015;
 if(phase62==23&&k>=3&&k<=6)base=.02;
 if(phase62==24&&k>=8)base=.02;
 // Cost condition uses the known previous quote spread, modeled slippage/fees and initial stop distance.
 // The selected allocation is a base before existing discounts. Allow reduction, not only increase.
 if(phase62==39)return friction<=.035?.015:frac;
 if(phase62==48||phase62==51)return friction<=.035?.015:frac;
 if(phase62==49||phase62==52)return dd>=.10?.0075:friction<=.06&&dd<.075?.015:frac;
 if(phase62==50||phase62==53)return dd<.05?.015:dd<.075?.0125:dd<.12?.01:.0075;

 if(phase62==40)return friction<=.05&&dd<.05?.015:frac;
 if(phase62==41)return friction<=.05&&dd<.075?.015:frac;
 if(phase62==42)return friction<=.03&&dd<.05?.02:frac;
 if(phase62==43)return dd>=.10?.0075:friction<=.06&&dd<.075?.015:frac;
 if(phase62==44)return dd<.05?.015:frac;
 if(phase62==45)return dd<.05?.0125:dd<.10?.01:.0075;
 if(phase62==46)return dd<.05?.015:dd<.075?.0125:dd<.12?.01:.0075;
 if(phase62==47)return dd<.03?.02:dd<.05?.015:dd<.10?.01:.0075;

 return base>0?min(.02,max(frac,base)):frac;
}

int lf=0,lscope=0; double lsize=1.,lrr=0.,larm=0.,llock=.25,lwidth=0.,lcost=0.;
bool lapply(int k){return lscope==0?k==7:lscope==1?(k==7||k==9||k==11):lscope==2?k==5:lscope==3?k==0:lscope==4?k==3:lscope==5?k==2:k==10;}
bool lweak(long t){int g=context_grade(t,1);int h=t%86400/3600,wd=(t/86400+3)%7;return lf==8?h>=13&&h<19:lf==9?h>=8&&h<19:lf==10?h>=9&&h<12:lf==11?wd==3:lf==12?h>=13&&h<17:lf==13?h>=8&&h<18:lf==14?h>=12&&h<21:lf==15?h>=13&&h<19&&g<2:lf==1?htrend_at(t)<0:lf==2?trend_at(t)<0:lf==3?g<0:lf==4?g<1:lf==5?g<2:lf==6?g==-2:lf==7?true:false;}
int rscope=0,rtype=0;double rthreshold=0,rsize=1.,snroom=0;
unordered_map<long,array<double,3>> lfeatures;
bool rapply(int k){return rscope==1?k==7:rscope==2?(k>=5&&k<=12):rscope==3?(k!=0&&k!=4):rscope==4?k==12:false;}
bool snweak(long t){auto it=lfeatures.find(t-t%300);return snroom>0&&it!=lfeatures.end()&&it->second[0]<snroom;}
bool rweak(long t){auto it=lfeatures.find(t-t%300);if(it==lfeatures.end())return false;auto v=it->second;return rtype==1?v[0]<rthreshold:rtype==2?v[1]>rthreshold:rtype==3?(v[0]<rthreshold&&v[1]>.5):false;}


void prepare_confirmation(){
 struct M5{long t;double o,h,l,c;}; vector<M5> v;auto &g=feeds[0];
 for(size_t i=0;i+4<g.size();i++){auto a=g[i];if(a.t%300||g[i+4].t!=a.t+240)continue;
  double h=a.h,l=a.l;bool ok=true;for(int j=1;j<5;j++){if(g[i+j].t!=a.t+j*60)ok=false;h=max(h,g[i+j].h);l=min(l,g[i+j].l);}
  if(ok)v.push_back({a.t+300,a.o,h,l,g[i+4].c});
 }
 double fast=0,slow=0;int initialized=0,trend=0;long last=0;
 for(size_t i=2;i<v.size();i++){
  if(v[i].t%900==0&&v[i].t-v[i-2].t==600){
   double px=v[i].c,old=fast;
   if(!initialized){fast=slow=px;}else{fast+=(px-fast)*2/21.;slow+=(px-slow)*2/51.;}
   initialized++;
   trend=initialized<50?0: (px>fast&&fast>slow&&fast>old)?1:(px<fast&&fast<slow&&fast<old)?-1:0;last=v[i].t;
  }
  if(v[i].t-last<900)trends[v[i].t]=trend;
 }
 double hf=0,hs=0;int hn=0,ht=0;long hlast=0;
 for(size_t i=11;i<v.size();i++){
  if(v[i].t%3600==0&&v[i].t-v[i-11].t==3300){double px=v[i].c,old=hf;if(!hn)hf=hs=px;else{hf+=(px-hf)*2/21.;hs+=(px-hs)*2/51.;}hn++;
   ht=hn<50?0:(px>hf&&hf>hs&&hf>old)?1:(px<hf&&hf<hs&&hf<old)?-1:0;hlast=v[i].t;
  }
  if(v[i].t-hlast<3600)htrends[v[i].t]=ht;
 }
 for(size_t i=2;i<v.size();i++){auto a=v[i],b=v[i-1],c=v[i-2];if(a.t-c.t!=600)continue;double hi=max({a.h,b.h,c.h}),lo=min({a.l,b.l,c.l});
  int d=(a.c>a.o&&a.c>b.h)?1:(a.c<a.o&&a.c<b.l)?-1:0;if(d){
  bool wick=false;for(size_t j=i-2;j<i;j++){auto w=v[j];double range=w.h-w.l;if(range>0){double tail=d>0?min(w.o,w.c)-w.l:w.h-max(w.o,w.c);if(tail>=.45*range&&(d>0?w.l<=lo+.15*range:w.h>=hi-.15*range))wick=true;}}
  double range=a.h-a.l;bool impulse=range>0&&abs(a.c-a.o)>=.60*range&&(d>0?a.h-a.c:a.c-a.l)<=.25*range;
  confirm[a.t]={d,lo,hi,wick,impulse};
 }}
}
struct Pending{Pos p{};long stop_t=0;};
struct Result{double end,dd,pf,maxrisk,maxmargin,maxlev;int trades,halt,blocked,overruns,entrybreaches,stopouts;vector<Trade>logs;int adds=0,retries=0;long priority_conflicts=0, reordered=0, raw_fills=0;long locks72=0,partials72=0,early72=0,holds72=0,switches72=0,switch_probes72=0;long badstop73=0,nearsl73=0,rejected73=0;long queued73=0,applied73=0,late_reject73=0;long locks74=0,early74=0;double maxdd_eur76=0,shock_eur76=0;long shock_n76=0,lock77=0,early77=0;};
Result run(int mask,long start,long end,double cap,int cost,double ddlock=.20){
 double cash=cap,peak=cap,dd=0,maxrisk=0,maxmargin=0,maxlev=0,gp=0,gl=0;double maxdd_eur76=0,shock_eur76=0;long shock_n76=0,lock77=0,early77=0;double base76[3]={};
 int blocked=0,overruns=0,breaches=0,stopouts=0,losses71=0;long locks72=0,partials72=0,early72=0,holds72=0,switches72=0,switch_probes72=0;long badstop73=0,nearsl73=0,rejected73=0;long queued73=0,applied73=0,late_reject73=0;long locks74=0,early74=0; int streak[13]={};long pauseuntil[13]={};bool halted=false,liquidating=false;vector<Pos>p;vector<Trade>tr;int adds=0,retries=0;Pending pending[8]; long winner68[2][2]={},usedwinner68[2][2]={};
 double rsum[3][14][2]={};int rcount[3][14][2]={}; long priority_conflicts=0,reordered=0,raw_fills=0;
 if(seed_prior)for(auto a:prior_trades)if(a.cost==cost&&a.exit<start){rsum[a.m][a.k][a.d>0]+=a.R;rcount[a.m][a.k][a.d>0]++;}
 ext61=slotfills61=0;
 auto risk_mult=[&](int k,int d,double eq){
  if(!riskmode61)return 1.;
  double currentdd=max(0.,1.-eq/max(peak,1.));
  double ddmult=currentdd<.05?2.:currentdd<.10?1.5:1.;
  int n=rcount[0][k][d>0];double r=rsum[0][k][d>0]/(n+20.);
  double rmult=n<10?1.5:r>=.15?2.:r>=0.?1.5:1.;
  return riskmode61==1?ddmult:riskmode61==2?rmult:riskmode61==4?(currentdd<.075?2.:1.5):min(ddmult,rmult);
 };


 Quote q[3];size_t ix[3],hi[3];const Bar* b[3]={};const double base_slip[3]={cost==1?.10:cost==2?.30:cost==3?.50:cost==4?.70:.90,.30*cost,.001*cost};double slip[3]={base_slip[0],base_slip[1],base_slip[2]};double spread_mult=cost*(stress65==4?1.25:1.);
 for(int m=0;m<3;m++){auto &v=feeds[m];ix[m]=lower_bound(v.begin(),v.end(),start,[](auto x,long t){return x.t<t;})-v.begin();hi[m]=lower_bound(v.begin(),v.end(),end,[](auto x,long t){return x.t<t;})-v.begin();}
 auto perfee=[&](int m,double price){return m==0?.035:price*.00005*cost;}; // assumed, not broker commission
 auto exitquote=[&](Pos z){return q[z.m].bid+(z.d<0?q[z.m].sp:0);};
 auto mark=[&](){double e=cash;for(auto z:p)e+=z.q*(z.d*(exitquote(z)-z.ep)-perfee(z.m,exitquote(z)))*q[z.m].fx;return e;};
 auto reserve_px76=[&](int m){return reserve76*base76[m];};
 auto shock_px76=[&](int m){return (shockmode76==1?.5:shockmode76>=2?1.5:0.)*base76[m];};
 auto exposure=[&](){double n=0,m=0,r=0;for(auto z:p){auto x=q[z.m];double v=z.q*(x.bid+x.sp)*x.fx;n+=v;m+=v*specs[z.m].margin;r+=z.q*(max(0.,z.d*(exitquote(z)-z.sl))+slip[z.m]+perfee(z.m,z.sl)+reserve_px76(z.m))*x.fx*1.1;}return array<double,3>{n,m,r};};
 auto cap71=[&](int m,int d,double eq){double lim=.02;if(g71.eur)lim=min(lim,double(g71.eur)/eq);if(g71.concentration){for(auto z:p)if((g71.concentration==1&&z.m==m)||(g71.concentration==2&&z.d==d)){lim=min(lim,.0125);break;}}return lim;};
 auto extra_slot67=[&](int m,int k,int d,double eq,double totalrisk,double friction)->bool{
 if(!allow_other67)return false;
 if(scenario67==11)return totalrisk<=.005*eq;
 if(scenario67==12)return totalrisk<=.01*eq;
 if(scenario67==13)return totalrisk<=.01*eq&&friction<=.05&&(m!=0||context_grade(q[m].t,d)>=1);
 if(scenario67==14)return totalrisk<=.005*eq&&friction<=.05;
 if(scenario67==15){for(auto z:p)if(!(z.m==0&&z.k==0)&&z.m==m)return false;return true;}
 if(scenario67==16){for(auto z:p)if(!(z.m==0&&z.k==0)){
  double locked=(z.d*(z.sl-z.ep)-slip[z.m]-perfee(z.m,z.sl))*z.q*q[z.m].fx-z.fee-z.swap;
  if(locked<0)return false;}return true;}
 if(scenario67==17)return m==0&&k==7;
 if(scenario67==18)return m==0&&k==10;
 if(scenario67==19)return m==0&&(k==7||k==10);
 if(scenario67==20)return m==0&&(k==10||(k==7&&friction<=.04&&context_grade(q[m].t,d)>=1));
 if(scenario67==21)return m==0&&(k==10||(k==7&&friction<=.05&&totalrisk<=.01*eq));
 if(scenario67==22)return m==0&&(k==10||(k==7&&friction<=.04&&totalrisk<=.005*eq&&context_grade(q[m].t,d)==2));
 return allow_other67;
 };
 auto observe=[&](double e,bool updatepeak){if(updatepeak)peak=max(peak,e);dd=max(dd,1-e/peak);maxdd_eur76=max(maxdd_eur76,peak-e);if(dd>=ddlock)halted=true;};
 auto close=[&](int i,double x,long t,string why){auto z=p[i];if(shockmode76&&(why=="stop"||why=="trail_stop"||why=="gap_stop"||why=="trail_gap"||why=="spread_gap"||why=="stopout_next_quote")){double extra=shock_px76(z.m);x-=z.d*extra;shock_n76++;shock_eur76+=z.q*extra*q[z.m].fx;}double gross=z.q*z.d*(x-z.ep)*q[z.m].fx,fee=z.q*perfee(z.m,x)*q[z.m].fx,pnl=gross-z.fee-fee-z.swap;cash+=gross-fee;double remaining_pnl=pnl;pnl+=z.partial_pnl; if(pnl<0)losses71++;else if(pnl>0)losses71=0;
 int scoring_k=z.m==0&&z.k==0&&additional_times.count(z.t)?13:z.k;
 if(z.risk+z.partial_risk>0){rsum[z.m][scoring_k][z.d>0]+=pnl/(z.risk+z.partial_risk);rcount[z.m][scoring_k][z.d>0]++;}
 if(z.m==0){if(pnl<0){if(++streak[z.k]>=thn)pauseuntil[z.k]=t+thdays*86400;}else {streak[z.k]=0;pauseuntil[z.k]=0;}}if(pnl>0){gp+=pnl;if(z.k!=12&&z.m<2)winner68[z.m][z.d>0]=t;}else gl-=pnl;if(-pnl>z.risk+z.partial_risk+.01)overruns++;tr.push_back({z.m,z.k,z.d,z.t,t,z.q+z.partial_qty,z.ep,x,z.risk+z.partial_risk,pnl,z.initial_sl,z.tp,why,z.legs,z.budget,max(0.,z.used-z.risk)});double r72=abs(z.ep-z.initial_sl);if(r72>0){double v72=z.d*(x-z.ep)/r72;tr.back().mfe72=max(z.mfe72,v72);tr.back().mae72=max(z.mae72,-v72);}tr.back().partial_qty72=z.partial_qty;if((mode==3||mode==5)&&eligible(z.m,z.k)&&z.budget>0&&!z.partial_done&&z.legs<=maxadds&&pnl<0&&(why=="stop"||why=="gap_stop"||why=="spread_gap"||why=="early_structure")){
  z.used=max(0.,z.used-z.risk+max(0.,-pnl));pending[z.k]={z,t};
 }p.erase(p.begin()+i);};
 long lastday=start/86400;long entryday=-1;int ndaily=0;dayfills67=0;
 long reportday=start/86400; bool reportquotes=false; long lastquote=0;
 auto report=[&](){dailylog<<setprecision(15)<<g71.id<<","<<cost<<","<<cap<<","<<reportday*86400<<","<<cash<<","<<mark()<<","<<p.size()<<","<<reportquotes<<","<<lastquote<<","<<dd*100<<"\n";};
 for(long t=start;t<end;t+=60){
  while(t/86400>reportday){if(end-start>400L*86400)report();reportday++;reportquotes=false;}
  bool any=false;for(int m=0;m<3;m++){b[m]=nullptr;if(ix[m]<hi[m]&&feeds[m][ix[m]].t==t){b[m]=&feeds[m][ix[m]++];any=true;auto &x=*b[m];q[m].bid=x.o;q[m].sp=(m==0?max(x.prev,.01):max(x.prev,m==1?1.5:.003))*spread_mult;if(stress65==4){double extra=0.;if(ix[m]>=2){const auto &prev=feeds[m][ix[m]-2];extra=min(m==0?.50:m==1?2.:.005,.08*max(0.,prev.h-prev.l));}slip[m]=base_slip[m]+extra;}base76[m]=max(ranges76[m][ix[m]-1],q[m].sp);q[m].t=t;if(isfinite(x.fx)&&x.fx>0){q[m].fx=x.fx;q[m].age=x.age;}else q[m].age=1e9;}}
  if(!any)continue;reportquotes=true;lastquote=t;if(t/86400!=entryday){entryday=t/86400;ndaily=0;dayfills67=0;}
  // Calendar-roll cost proxies, including weekends via prior weekday, not measured swaps.
  if(t/86400>lastday){for(long d=lastday;d<t/86400;d++){int wd=(d+3)%7;if(wd<5)for(auto &z:p){double f=(z.m==0?.15:z.m==1?0:z.ep*.00025)*z.q*q[z.m].fx*(wd==2?3:1);if(z.m==0&&z.k==5)f*=swapstress;cash-=f;z.swap+=f;}}lastday=t/86400;}
  observe(mark(),true);
  auto before=exposure();if(before[1]>0&&mark()<=.5*before[1]&&!liquidating){stopouts++;halted=true;liquidating=true;}
  // Opening gap and timeout before new entries. No execution on absent bar.
  for(int i=int(p.size())-1;i>=0;i--){auto z=p[i];if(!b[z.m])continue;double x=exitquote(z);if(liquidating){close(i,x-z.d*slip[z.m],t,"stopout_next_quote");continue;}
   if(z.d*(x-z.sl)<=0)close(i,x-z.d*slip[z.m],t,z.m==0&&z.sl!=z.initial_sl?"trail_gap":"gap_stop");
   else if(z.d*(x-z.tp)>=0)close(i,z.tp-z.d*slip[z.m],t,"gap_target");
   else if(z.m==0&&z.k==5&&rev_carry&&((t/86400+3)%7==4)&&t%86400>=22*3600)close(i,x-z.d*slip[z.m],t,"friday_exit");
   else if(z.m==0&&z.k==5&&carry_exit_mode&&trendbreak.count(t)&&z.d*(x-z.ep)>=0.5*carry_exit_mode*abs(z.ep-z.sl))close(i,x-z.d*slip[z.m],t,"structure_exit");
   else if(([&](){long h=60L*(z.m==0?hold[z.k]*(optim==2&&oeligible(z.m,z.k)&&context_grade(t,z.d)==2&&z.d*(x-z.ep)>=.5*abs(z.ep-z.initial_sl)?p1:1.):180.);if(t-z.t<h)return false;
      if(g72.extend&&scope72(z.m,z.k,z.d,g72.hscope)&&t-z.t<h+60L*g72.extend&&t/86400==z.t/86400&&t%86400<21*3600&&context_grade(t,z.d)==2&&z.d*(x-z.ep)>=.5*abs(z.ep-z.initial_sl)){
       double locked=(z.d*(z.sl-z.ep)-slip[z.m]-perfee(z.m,z.sl))*z.q*q[z.m].fx-z.fee-z.swap;
       if(locked>0){if(!p[i].held72){p[i].held72=true;holds72++;}return false;}}
      return true;})()||(z.m!=0&&t%86400>=21*3600)||(z.m==0&&z.k>=3&&!(z.k==5&&rev_carry)&&(t/86400>z.t/86400||t%86400>=(z.k==6?22*3600+30*60:21*3600))))close(i,x-z.d*slip[z.m],t,"timeout");
  }
  if(g72.early&&b[0])for(int i=int(p.size())-1;i>=0;i--){auto z=p[i];if(!scope72(z.m,z.k,z.d,g72.escope))continue;double R=abs(z.ep-z.initial_sl),cur=z.d*(exitquote(z)-z.ep)/R;long age=t-z.t;
    bool early=false;if(g72.early==1)early=age>=hold[z.k]*30L&&z.mfe72<.5&&cur<=-.25&&context_grade(t,z.d)<=0;
    if(g72.early==2)early=age>=hold[z.k]*45L&&z.mfe72<.5&&cur<=-.25;
    if(g72.early==3)early=age>=30*60&&z.mfe72<.5&&cur<=-.35&&confirm.count(t)&&confirm.at(t).d==-z.d&&trend_at(t)==-z.d;
    if(early){early72++;close(i,exitquote(z)-z.d*slip[z.m],t,"management_stagnation");}
  }
  if(g72.xearly&&b[0])for(int i=int(p.size())-1;i>=0;i--){
    auto z=p[i];if(!scope74(z.m,z.k,z.d))continue;double R=abs(z.ep-z.initial_sl);if(R<=0)continue;
    double cur=z.d*(exitquote(z)-z.ep)/R;long age=t-z.t;int ctx=context_grade(t,z.d);
    bool early=false;
    if(g72.xearly==1)early=age>=hold[z.k]*30L&&z.mfe72<.4&&cur<=-.25&&ctx<=0;
    if(g72.xearly==2)early=age>=hold[z.k]*45L&&z.mfe72<.5&&cur<=-.25;
    if(g72.xearly==3)early=age>=30*60&&z.mfe72<.5&&cur<=-.5&&ctx<=-1;
    if(early){early74++;close(i,exitquote(z)-z.d*slip[z.m],t,"management74_stagnation");}
  }
  if(c77.early&&b[0])for(int i=int(p.size())-1;i>=0;i--){
    auto z=p[i];if(z.m!=0)continue;double R=abs(z.ep-z.initial_sl);if(R<=0)continue;
    int ctx=context_grade(t,z.d);double cur=z.d*(exitquote(z)-z.ep)/R;long age=t-z.t;
    bool e=false;
    if(c77.early&1)e=z.k==11&&age>=30*60&&z.mfe72<.5&&cur<=-.5&&ctx<=-1;
    if(c77.early&2)e=e||(z.k==11&&age>=hold[z.k]*45L&&z.mfe72<.5&&cur<=-.25);
    if(c77.early&4)e=e||(scope77(z.m,z.k,2)&&age>=60*60&&z.mfe72<.5&&cur<=-.5&&ctx<=-1);
    if(e){early77++;close(i,exitquote(z)-z.d*slip[z.m],t,"management77_early");}
  }
  // Partial execution at known quote; proportional fees, swap and risk, no separate campaign count.
  if((partial_scope||g72.partial>0)&&b[0])for(auto &z:p)if(z.m==0&&!z.partial_done&&(g72.partial>0?scope72(z.m,z.k,z.d):(partial_scope==1?z.k==10:partial_scope==2?z.k>=7:partial_scope==3?z.k<7:partial_scope==4?z.k==7:z.k==11))){
   double R=abs(z.ep-z.initial_sl),x=exitquote(z),px=x-z.d*slip[0];
   if(z.d*(px-z.ep)<(g72.partial>0?g72.partial:partial_arm)*R)continue;
   auto spec=specs[0];double qty=qty_floor(z.q*(g72.partial>0?g72.fraction:partial_fraction),spec.step);
   if(qty<spec.minq||z.q-qty<spec.minq-1e-8)continue;
   double ratio=qty/z.q,fee=qty*perfee(0,px)*q[0].fx,gross=qty*z.d*(px-z.ep)*q[0].fx;
   z.partial_pnl=gross-fee-ratio*(z.fee+z.swap);z.partial_qty=qty;z.partial_risk=z.risk*ratio;
   cash+=gross-fee;z.q-=qty;z.fee*=1-ratio;z.swap*=1-ratio;z.risk*=1-ratio;z.partial_done=true;if(g72.partial>0)partials72++;
   if(partial_lock){double stop=round_px(z.ep,spec.point,-z.d);if(z.d*(stop-z.sl)>0)z.sl=stop;}
  }
  if(flip_mode&&candle_id&&b[0]){auto it=wick_exits.find(t);if(it!=wick_exits.end())for(int i=int(p.size())-1;i>=0;i--){auto z=p[i];if(z.m==0&&z.k==6&&it->second.at(z.d>0?1:0)&&z.d*(exitquote(z)-z.ep)>=abs(z.ep-z.sl))close(i,exitquote(z)-z.d*slip[0],t,"wick_exit");}}

  observe(mark(),true);
  if((mode==4||mode==5)&&b[0]&&confirm.count(t)){
   auto cf=confirm.at(t);
   for(int i=int(p.size())-1;i>=0;i--){auto z=p[i];if(!eligible(z.m,z.k)||t-z.t<waitbars*300||cf.d!=-z.d)continue;
     double x=exitquote(z),R=abs(z.ep-z.initial_sl);
     if((trigger==0||trend_at(t)==-z.d)&&z.d*(x-z.ep)<=-.25*R)close(i,x-z.d*slip[0],t,"early_structure");
   }
  }
  if((exitmode==3||exitmode==4)&&b[0]&&confirm.count(t)){
   auto cf=confirm.at(t);
   for(int i=int(p.size())-1;i>=0;i--){
    auto z=p[i];if(!exeligible(z.m,z.k)||t-z.t<age_min*60||cf.d!=-z.d)continue;
    double R=abs(z.ep-z.initial_sl),cur=z.d*(exitquote(z)-z.ep)/R,peakR=z.d*(z.best-z.ep)/R;
    if(exitmode==3&&peakR>=arm&&peakR-cur>=lockr&&cur>=0)close(i,exitquote(z)-z.d*slip[0],t,"profit_structure");
    if(exitmode==4&&peakR<arm&&cur<=-lockr&&trend_at(t)==-z.d)close(i,exitquote(z)-z.d*slip[0],t,"loss_structure");
   }
  }
  if(loss_rule&&b[0]&&confirm.count(t)){
   auto cf=confirm.at(t);
   for(int i=int(p.size())-1;i>=0;i--){auto z=p[i];if(z.m||z.k!=0||t-z.t<15*60||cf.d!=-z.d)continue;
     double R=abs(z.ep-z.initial_sl),cur=z.d*(exitquote(z)-z.ep)/R;
     if((loss_rule==1&&cur<=-.25)||(loss_rule==2&&cur<=0&&trend_at(t)==-z.d)||(loss_rule==3&&cur<=-.5))close(i,exitquote(z)-z.d*slip[0],t,"early_structure");
   }
  }
  if(preempt&&b[0]&&!g72.sw){
   bool native=false;
   for(int k=0;k<5;k++)if(!disabled71(0,k)&&b[0]->s[k]){
    if(k==4&&b[0]->s[k]<0&&(!s2flags.count(t)||!s2flags.at(t).at(gate_id-1)))continue;
    native=true;
   }
   if(!disabled71(1,0)&&b[1]&&b[1]->s[0]&&context.count(t)&&context.at(t).at(context_id-1))native=true;
   if(!disabled71(0,5)&&longs.count(t)&&longs.at(t).at(long_id-1)>0)native=true;
   if(!disabled71(0,6)&&candles.count(t)&&candles.at(t).at(candle_id-1).side)native=true;
   if(!disabled71(0,7)&&dailies.count(t)&&dailies.at(t).at(daily_id-1).side&&ndaily<modulecap67)native=true;
   if(!disabled71(0,8)&&extras.count(t)&&extras.at(t).at(extra_id-1).side)native=true;
   if(native)for(int i=int(p.size())-1;i>=0;i--)if(p[i].m==0&&(p[i].k==9||(pat_preempt&&(p[i].k==10||p[i].k==11||p[i].k==12))))close(i,exitquote(p[i])-p[i].d*slip[0],t,"native_priority");
  }
  // A new fill is allowed only on a completed M5 confirmation; all original caps preserved.
  if((mode==2||mode==3||mode==5)&&b[0]&&confirm.count(t)&&!halted&&q[0].age<=15&&q[0].fx>0&&ix[0]<hi[0]&&isfinite(b[0]->prev)&&q[0].sp<=2&&t%86400<21*3600){
   auto cf=confirm.at(t);auto spec=specs[0];double sp=q[0].sp,eq=mark();auto e=exposure();
   bool fresh=true;for(auto z:p)if(t-q[z.m].t>15*60||q[z.m].age>15)fresh=false;
   auto attempt=[&](Pos &z,bool retry)->bool{
    if(disabled71(0,z.k)||!fresh||eq<=0||z.legs>maxadds||z.budget<=0)return false;if(throttle&&(thmod==0?z.k==0:thmod==1?z.k==7:thmod==2?(z.k==4||z.k==5||z.k==10||z.k==11):true)&&pauseuntil[z.k]>t)return false;
    if(direction==0&&cf.d!=z.d)return false;
    if(direction==2&&cf.d==z.d)return false;
    if(quality==1&&!cf.wick)return false;
    if(quality==2&&!cf.impulse)return false;
    if(quality==3&&!(cf.wick||cf.impulse))return false;
    int d=cf.d;
    if(d>0&&lapply(z.k)&&lweak(t)&&lsize==0)return false;
    if(d>0&&rapply(z.k)&&rweak(t)&&rsize==0)return false;
    if(d>0&&z.k==0&&snweak(t))return false;
    if(retry&&trigger==1&&trend_at(t)!=d)return false;
    if(retry&&(phase64==6||phase64==9||phase64==11||(phase64==7&&z.k==7)||(phase64==8&&z.k==7&&weak64(d,t))||(phase64==10&&z.k==7)))return false;
    // Never preempt even a potential native signal from either market.
    if(retry){
     for(int m=0;m<2;m++)if(b[m]){for(int j=0;j<(m==0?5:1);j++)if(!disabled71(m,j)&&b[m]->s[j])return false;}
     if(!disabled71(0,5)&&longs.count(t)&&longs.at(t).at(long_id-1)>0)return false;
     if(!disabled71(0,6)&&candles.count(t)&&candles.at(t).at(candle_id-1).side)return false;
     if(!disabled71(0,7)&&dailies.count(t)&&dailies.at(t).at(daily_id-1).side)return false;
    }
    if(retry&&trigger==2){
     int signal=0;
     if(z.k<5)signal=b[0]->s[z.k];
     else if(z.k==5){auto it=longs.find(t);if(it!=longs.end()&&it->second.at(long_id-1)>0)signal=1;}
     else if(z.k==6){auto it=candles.find(t);if(it!=candles.end())signal=it->second.at(candle_id-1).side;}
     else if(z.k==7&&daily_id){auto it=dailies.find(t);if(it!=dailies.end())signal=it->second.at(daily_id-1).side;}
     if(z.k==4&&d<0){auto it=s2flags.find(t);if(it==s2flags.end()||!it->second.at(gate_id-1))signal=0;}
     if(signal!=d)return false;
    }
    if(retry&&dayfills67>=globalcap67)return false; if(retry&&z.k==7&&ndaily>=modulecap67)return false;
    double quote=b[0]->o+(d>0?sp:0),entry=quote+d*slip[0];
    double stop=retry?round_px(d>0?cf.lo-.1:cf.hi+sp+.1,spec.point,-d):z.sl;
    double dist=d*(entry-stop);
    if(!isfinite(dist)||dist<2*(sp+2*slip[0])||d*(b[0]->o+(d<0?sp:0)-stop)<=0)return false;
    // Do not chase; same-stop scaling only at a genuinely better entry and below original target.
    if(!retry&&(d*(entry-z.orig_ep)>-.25*z.orig_dist||d*(z.tp-entry)<=0))return false;
    if(z.k==7&&(sp+2*slip[0]+.07)/dist>(d>0&&lcost>0?lcost:daily_costlimit))return false;
    double unit=(dist+slip[0]+perfee(0,entry)+perfee(0,stop)+reserve_px76(0))*q[0].fx*1.1;
    double n=(b[0]->o+sp)*q[0].fx,immediate=(sp+slip[0]+perfee(0,entry)+perfee(0,quote))*q[0].fx;
    auto pol=policies[policy_id];double other=0;int other_n=0;
    for(auto a:p){if(!(a.m==0&&a.k==0)){other_n++;other+=a.q*(max(0.,a.d*(exitquote(a)-a.sl))+slip[a.m]+perfee(a.m,a.sl)+reserve_px76(a.m))*q[a.m].fx*1.1;}}
    if(retry){if(p.size()>=size_t(poscap67)||(z.k!=0&&pol.slot&&!extra_slot67(0,z.k,d,eq,e[2],(sp+2*slip[0]+2*perfee(0,entry))/dist)&&other_n>=1&&alloc_variant!=2&&alloc_variant!=8))return false;for(auto a:p)if(a.m==0&&(a.k==z.k||a.d!=d))return false;}
    double budget=min(z.budget/2,z.budget-z.used);
    double frac=z.k==7?daily_risk:z.k==6?candle_risk:z.k==5?reversal_risk:(z.k<3?.02:.01);
    if(z.k==6||z.k==7){
     bool good=context_grade(t,d)==2&&(sp+2*slip[0]+2*perfee(0,entry))/dist<=.05;
     double mult=alloc_variant==5?1.5:alloc_variant==6?2.:((alloc_variant==3||alloc_variant==7||alloc_variant==8||(alloc_variant==9&&e[2]<=.0075*eq))&&good)?1.5:(alloc_variant==4&&good)?2.:1.;
     if(riskmode61)mult=risk_mult(z.k,d,eq);frac=min(.01,frac*mult);
    }
    double newlim62=adjust62(frac,z.k,d,t,eq,peak,(sp+2*slip[0]+2*perfee(0,entry))/dist);
    frac=newlim62*session64(z.k,d,t)*quality65(z.k,d,t,(sp+2*slip[0]+2*perfee(0,entry))/dist,eq,peak);
    if(z.k==1&&d<0){if(phase62>=48&&phase62<=50)frac*=.5;if(phase62>=51&&phase62<=53)return false;}

    if(d>0&&lapply(z.k)&&lweak(t))frac*=lsize;
    if(d>0&&rapply(z.k)&&rweak(t))frac*=rsize;
    if(z.k!=0)frac=min(frac,z.k<3?pol.core:max(pol.extra,newlim62));
    frac*=adjustment71(0,z.k,d,t,(sp+2*slip[0]+2*perfee(0,entry))/dist,eq,peak,losses71)*trim77b_factor(0,z.k,d,t,eq,peak);if(frac<=0)return false;
    double lim71=cap71(0,d,eq);
    frac*=factor_test;double maxq=min({spec.maxq-(retry?0:z.q),budget/unit,eq*frac/(unit+frac*immediate),(lim71*eq-e[2])/(unit+lim71*immediate),(7.5*eq-e[0])/(n+7.5*immediate),(.5*eq-e[1])/(n*spec.margin+.5*immediate)});
    if(z.k!=0)maxq=min(maxq,(pol.total*eq-other)/(unit+pol.total*immediate));
    double size=qty_floor(maxq,spec.step);if(size<spec.minq-1e-9)return false;
    double risk=size*unit,fee=size*perfee(0,entry)*q[0].fx,posteq=eq-size*immediate;
    if((risk+e[2])/posteq>lim71+1e-9||(risk+e[2])/posteq>.020000001||(size*n*spec.margin+e[1])/posteq>.500000001||(size*n+e[0])/posteq>7.50000001)throw runtime_error("add entry gate");
    cash-=fee;z.used+=risk;z.legs++;z.last=t;
    if(retry){z.d=d;z.q=size;z.ep=entry;z.sl=stop;z.cost_ratio=(sp+2*slip[0]+.07)/dist;z.ctx=context_grade(t,d);z.target_extended=false;z.initial_sl=stop;z.tp=round_px(entry+d*(d>0&&lapply(z.k)&&lrr>0?lrr:(retryrr>0?retryrr:rr[z.k]))*dist*(scope72(0,z.k,d)?g72.target:1.),spec.point,d);z.risk=risk;z.fee=fee;z.swap=0;z.t=t;z.best=entry;z.mfe72=z.mae72=0;z.held72=false;z.pending_sl73=0;p.push_back(z);retries++;dayfills67++;if(z.k==7)ndaily++;}
    else{z.ep=(z.ep*z.q+entry*size)/(z.q+size);z.q+=size;z.risk+=risk;z.fee+=fee;adds++;}
    auto actual=exposure();double actualeq=mark();if(actual[1]>.5*actualeq+1e-6||actual[0]>7.5*actualeq+1e-6||risk+e[2]>.02*actualeq+1e-6)throw runtime_error("add postfill gate");
    maxrisk=max(maxrisk,(risk+e[2])/actualeq);maxmargin=max(maxmargin,actual[1]/actualeq);maxlev=max(maxlev,actual[0]/actualeq);observe(actualeq,false);return true;
   };
   if(mode==2){for(auto &z:p)if(z.m==0&&eligible(z.m,z.k)&&z.last>0&&t-z.last>=waitbars*300&&t-z.t<=120*60){if(attempt(z,false))break;}}
   if(mode==3||mode==5){for(int k=0;k<8;k++){auto &v=pending[k];if(!v.stop_t)continue;if(t-v.stop_t>expiry*60||t/86400!=v.stop_t/86400){v.stop_t=0;continue;}if(t-v.stop_t>=wait_for(k)*300&&attempt(v.p,true)){v.stop_t=0;break;}}}
  }
  observe(mark(),true);
  struct Candidate{int m,k;double score;bool raw;};
  vector<Candidate> candidates;
  auto process=[&](int m,int k,bool probe)->bool{
   if(disabled71(m,k)||!(mask&(1<<m))||!b[m])return false;auto x=*b[m];auto s=specs[m];
   double longstop=0;int d=0;auto log=[&](string why){if(auditing&&d)audit<<scenario67<<","<<cost<<","<<t<<","<<m<<","<<k<<","<<d<<","<<(probe?"probe":"commit")<<","<<why<<"\n";};if(k==12&&m<2&&hyp68[m]>0){
    auto it=sig68[m].find(t);if(it==sig68[m].end())return false;
    auto sig=it->second.at(hyp68[m]);d=sig.side;longstop=sig.stop;
    if(!d||longstop<=0||!isfinite(longstop))return false;
    if(hyp68[m]==7){long w=winner68[m][d>0];if(!w||w==usedwinner68[m][d>0]||t-w<15*60||t-w>90*60||t/86400!=w/86400)return false;}
   }else if(k>=8){
    CandleSignal sig;
    if(k==8){auto it=extras.find(t);if(it==extras.end())return false;sig=it->second.at(extra_id-1);}
    else if(k==9){if(omit9)return false;auto it=learned.find(t);if(it==learned.end())return false;sig=it->second.at(learn_id-1);if(!relax_hierarchy&&!disabled71(0,8)&&extras.count(t)&&extras.at(t).at(extra_id-1).side)return false;}
    else if(k==10){auto it=patterns.find(t);if(it==patterns.end())return false;sig=it->second.at(pat_id-1);if(!relax_hierarchy&&!disabled71(0,8)&&extras.count(t)&&extras.at(t).at(extra_id-1).side)return false;if(!relax_hierarchy&&!disabled71(0,9)&&!ignore9&&learned.count(t)&&learned.at(t).at(learn_id-1).side)return false;}
    else if(k==11){auto it=novel.find(t);if(it==novel.end())return false;sig=it->second.at(new_id-1);
     if(!relax_hierarchy&&!disabled71(0,8)&&extras.count(t)&&extras.at(t).at(extra_id-1).side)return false;if(!relax_hierarchy&&!disabled71(0,9)&&!ignore9&&learned.count(t)&&learned.at(t).at(learn_id-1).side)return false;if(!relax_hierarchy&&!disabled71(0,10)&&patterns.count(t)&&patterns.at(t).at(pat_id-1).side)return false;}
    else{auto it=repair.find(t);if(it==repair.end())return false;sig=it->second.at(repair_id-1);
     if(!relax_hierarchy&&!disabled71(0,8)&&extras.count(t)&&extras.at(t).at(extra_id-1).side)return false;if(!relax_hierarchy&&!disabled71(0,9)&&!ignore9&&learned.count(t)&&learned.at(t).at(learn_id-1).side)return false;if(!relax_hierarchy&&!disabled71(0,10)&&patterns.count(t)&&patterns.at(t).at(pat_id-1).side)return false;if(!relax_hierarchy&&!disabled71(0,11)&&novel.count(t)&&novel.at(t).at(new_id-1).side)return false;}
    if(!sig.side)return false;d=sig.side;longstop=sig.stop;
    bool native=false;for(int a=0;a<5;a++)if(!disabled71(0,a)&&x.s[a])native=true;if(!disabled71(1,0)&&b[1]&&b[1]->s[0])native=true;
    if(!disabled71(0,5)&&longs.count(t)&&longs.at(t).at(long_id-1)>0)native=true;
    if(!disabled71(0,6)&&candles.count(t)&&candles.at(t).at(candle_id-1).side)native=true;
    if(!disabled71(0,7)&&dailies.count(t)&&dailies.at(t).at(daily_id-1).side)native=true;
    if(native&&!relax_hierarchy){log("native_priority");return false;}
   }else if(k==7){auto it=dailies.find(t);if(it==dailies.end())return false;auto sig=it->second.at(daily_id-1);if(!sig.side||sig.stop<=0)return false;d=sig.side;longstop=sig.stop;}else if(k==6){if(!candle_id)return false;auto it=candles.find(t);if(it==candles.end())return false;auto sig=it->second.at(candle_id-1);if(!sig.side)return false;d=sig.side;longstop=sig.stop;}else if(k==5){if(!long_id)return false;auto it=longs.find(t);if(it==longs.end()||!(longstop=it->second.at(long_id-1)))return false;d=1;}else d=x.s[k];
   bool raw=m==0&&k==0&&!d&&raw_enabled&&supplemental.count(t);
   if(raw){auto a=supplemental.at(t);d=a.first;x.v[k]=a.second;}
   if(!d)return false;

   if(m==0&&d>0&&lapply(k)&&lweak(t)&&lsize==0)return false;
   if(m==0&&d>0&&rapply(k)&&rweak(t)&&rsize==0)return false;
   if(m==0&&d>0&&k==0&&snweak(t))return false;
   if(dayfills67>=globalcap67){log("global_daily_cap");return false;} if(m==0&&k==7&&ndaily>=modulecap67){log("daily_cap");return false;}
   bool alt=false;
   if(m==0&&k==4&&d<0&&gate_id){auto it=s2flags.find(t);if(it==s2flags.end()||!it->second.at(gate_id-1)){
    if(altgate>=0&&it!=s2flags.end()&&(altgate==0||it->second.at(altgate-1)))alt=true;
    else{blocked++;log("S2_filter");return false;}
   }}if(m==1&&k==0&&context_id){auto it=context.find(t);if(it==context.end()||!it->second.at(context_id-1)){blocked++;log("NAS_filter");return false;}}double eq=mark();bool bad=halted||p.size()>=size_t(poscap67)||eq<=0||q[m].age>15||q[m].fx<=0||ix[m]>=hi[m]||!isfinite(x.prev);
   for(auto z:p)if((z.m==m&&(z.k==k||z.d!=d))||t-q[z.m].t>15*60||q[z.m].age>15)bad=true;
   if(bad){blocked++;log(halted?"DD_lock":p.size()>=size_t(poscap67)?"positions_cap":eq<=0?"equity":q[m].age>15||q[m].fx<=0||ix[m]>=hi[m]||!isfinite(x.prev)?"data":"position_conflict_or_stale");return false;}double sp=q[m].sp;if(m==0&&sp>2){blocked++;log("spread");return false;}
   double quote=x.o+(d>0?sp:0),entry=quote+d*slip[m],stop;
   if(k==12&&m<2&&hyp68[m]>0){stop=entry-d*longstop;double fr=(sp+2*slip[m]+2*perfee(m,entry))/longstop;if(fr>.15){log("new_cost");return false;}}
   else if(m==0&&k>=8){if(t%86400<session_start*3600||t%86400>=session_end*3600){log("session_limit");return false;}stop=longstop+(d<0?sp:0);if((sp+2*slip[m]+.07)/max(1e-9,d*(entry-stop))>(k>=10?pat_cost:k==9?learn_cost:extra_cost)){blocked++;log("cost_stop_ratio");return false;}}else if(m==0&&k==7){double w=d>0&&lwidth>0?lwidth:daily_width;stop=entry-d*w*longstop;if((sp+2*slip[m]+.07)/(w*longstop)>(d>0&&lcost>0?lcost:daily_costlimit)){blocked++;log("daily_cost");return false;}}else if(m==0&&(k==5||k==6))stop=longstop+(k==6&&d<0?sp:0);else if(m==0){double pe=quote+d*.06;stop=(k==0||k==4)?x.v[k]-d*sp/2:pe-d*(k==2?6:2)*x.v[k];}
   else stop=entry-d*(m==1?2.5:2.)*x.v[k];
   stop=round_px(stop,s.point,-d);double dist=d*(entry-stop),Rtarget=(k==12&&m<2&&hyp68[m]>0?2.:(m==0?rr[k]:m==1?2.:1.5));
   if(optim==6&&m==0&&(k==7||k==8||k==9)){int g=context_grade(t,d);if(g==2)Rtarget*=1.25;else if(g<0&&k!=7)Rtarget*=.75;}
   if(m==0&&d>0&&lapply(k)&&lrr>0)Rtarget*=lrr/rr[k];
   
   if(m==0&&k==7){
     if(phase63==18)Rtarget*=.75;
     if(phase63==19)Rtarget*=1.25;
     if(phase63==20&&d>0)Rtarget*=.75;
     if(phase63==21&&d<0)Rtarget*=1.25;
     if(phase63==22&&context_grade(t,d)==2)Rtarget*=1.25;
   }
   if(m==0&&k>=8&&k<=11&&phase63==23)Rtarget*=1.25;
   if(m==0&&k>=8&&k<=11&&phase63==24)Rtarget*=.75;
   if(m==0&&k==2&&d>0&&phase63==25)Rtarget*=.75;
   if(scope72(m,k,d))Rtarget*=g72.target;double target=round_px(entry+d*Rtarget*dist,s.point,d);

   if(m==0&&(session_scope==1?k==11:session_scope==2?k==10:k>=8)){int hr=t%86400/3600,wd=(t/86400+3)%7;
     if(session_filter==1&&hr<8)return false;if(session_filter==2&&hr>=14){log("session_limit");return false;}if(session_filter==3&&(hr<8||hr>=14))return false;
     if(session_filter==4&&hr<14)return false;if(session_filter==5&&hr>=8&&hr<14)return false;
     if(weekday_filter==1&&wd==0)return false;if(weekday_filter==2&&wd==4)return false;if(weekday_filter==3&&(wd==0||wd==4))return false;
   }
   if(m==0&&k==0&&core_filter){
     int g=context_grade(t,d);
     if(core_filter==1&&g==-2)return false;
     if(core_filter==2&&g<0)return false;
     if(core_filter==3&&g<1)return false;
     if(core_filter==4&&g!=2)return false;
   }
   if(!isfinite(dist)||dist<2*(sp+2*slip[m])||d*(x.o+(d<0?sp:0)-stop)<=0){blocked++;log("invalid_stop");return false;}
   auto e=exposure();double unit=(dist+slip[m]+perfee(m,entry)+perfee(m,stop)+reserve_px76(m))*q[m].fx*1.1;
   double n=(x.o+sp)*q[m].fx, immediate=(sp+slip[m]+perfee(m,entry)+perfee(m,quote))*q[m].fx;
   // Size against post-entry equity: planned stop risk <=2%, gross notional <=7.5x,
   // margin <=50%, two positions total; preserve strict global DD lock.
   double frac=m==0&&k==12?repair_risk:m==0&&k==11?new_risk:m==0&&k==10?pat_risk:m==0&&k==9?learn_risk:m==0&&k==8?extra_risk:m==0&&k==7?daily_risk:m==0&&k==6?candle_risk:m==0&&k==5?reversal_risk:(m==0&&k<3?.02:.01);
   if(m==0&&(k==6||k>=7)){
    bool good=context_grade(t,d)==2&&(sp+2*slip[m]+2*perfee(m,entry))/dist<=.05;
    double mult=alloc_variant==5?1.5:alloc_variant==6?2.:((alloc_variant==3||alloc_variant==7||alloc_variant==8||(alloc_variant==9&&e[2]<=.0075*eq))&&good)?1.5:(alloc_variant==4&&good)?2.:1.;
    if(riskmode61)mult=risk_mult(k,d,eq);frac=min(.01,frac*mult);
   }
   double newlim62=m==0?adjust62(frac,k,d,t,eq,peak,(sp+2*slip[m]+2*perfee(m,entry))/dist):frac;
   frac=newlim62*(m==0?session64(k,d,t)*quality65(k,d,t,(sp+2*slip[m]+2*perfee(m,entry))/dist,eq,peak):1.);
   if(m==0&&k==1&&d<0){if(phase62>=48&&phase62<=50)frac*=.5;if(phase62>=51&&phase62<=53)return false;}
   if(m==1&&d>0&&phase62>=48&&phase62<=50)frac*=.5;
   if(m==0&&k==2&&d>0&&phase63==26)frac*=.5;
   if(m==0&&k==3&&phase63==27&&context_grade(t,d)<0)frac*=.5;
   if(m==0&&k==10&&phase63==28&&d<0)frac*=.75;
   if(m==0&&k==11&&phase63==29&&d>0)frac*=.5;
   if(m==0&&k==0&&phase63==30&&d>0&&context_grade(t,d)==2)frac=min(.02,frac*1.25);


   if(m==0&&d>0&&lapply(k)&&lweak(t))frac*=lsize;
   if(m==0&&d>0&&rapply(k)&&rweak(t))frac*=rsize;
   if(m==0&&k==0&&additional_times.count(t))frac=min(frac,additional_risk);if(alt)frac=min(frac,alt_risk);if(m==0&&k==0&&atrmode){auto it=atrh.find(t-t%3600);if(it!=atrh.end()&&it->second>0&&(dist/it->second<atrmin||dist/it->second>atrmax)){if(atrmode==1)return false;frac*=.5;}}
   if(m==0&&throttle&&(thmod==0?k==0:thmod==1?k==7:thmod==2?(k==4||k==5||k==10||k==11):true)&&pauseuntil[k]>t){if(throttle==1){log("loss_pause");return false;}frac*=.5;}
if(m==0&&k==0&&core_filter>=5&&context_grade(t,d)<(core_filter==5?0:1))frac*=.5;
   if(k==12&&m<2&&hyp68[m]>0){
    frac=risk68;newlim62=frac;
    if(guard68){double curdd=max(0.,1.-eq/max(peak,1.));double fr=(sp+2*slip[m]+2*perfee(m,entry))/dist;
     if(curdd>=.10||fr>.10)frac*=.5;
     if(curdd>=.15)return false;
     newlim62=frac;
    }
   }
   if(optim==3&&oeligible(m,k)&&context_grade(t,d)<=int(p1)){if(p2==0)return false;frac*=p2;}bool sniper=m==0&&k==0;auto pol=policies[policy_id];double other_risk=0;int other_n=0;
   if(!sniper&&policy_id){
      frac=min(frac,m==0&&k<3?pol.core:m==0?max(pol.extra,newlim62):pol.extra);
      for(auto z:p)if(!(z.m==0&&z.k==0)){
       other_n++;other_risk+=z.q*(max(0.,z.d*(exitquote(z)-z.sl))+slip[z.m]+perfee(z.m,z.sl)+reserve_px76(z.m))*q[z.m].fx*1.1;
      }
      if(pol.slot&&!extra_slot67(m,k,d,eq,e[2],(sp+2*slip[m]+2*perfee(m,entry))/dist)&&other_n>=1){
       bool other_same=false;
       for(auto z:p)if(!(z.m==0&&z.k==0)&&z.m==m)other_same=true;
       bool unlocked=alloc_variant==2||alloc_variant==8||((alloc_variant==1||alloc_variant==7)&&!other_same);
       if(slot61&&!other_same&&e[2]<=.005*eq&&(sp+2*slip[m]+2*perfee(m,entry))/dist<=.05){
        bool protected_existing=true;
        for(auto z:p)if(!(z.m==0&&z.k==0)){
         double locked=(z.d*(z.sl-z.ep)-slip[z.m]-perfee(z.m,z.sl))*z.q*q[z.m].fx-z.fee-z.swap;
         if(locked<0)protected_existing=false;
        }
        if(protected_existing)unlocked=true;
       }

       if(!unlocked){blocked++;log("strategy_slot");return false;}
      }
   }
   frac*=adjustment71(m,k,d,t,(sp+2*slip[m]+2*perfee(m,entry))/dist,eq,peak,losses71)*trim77b_factor(m,k,d,t,eq,peak);if(frac<=0){log("guard71");return false;}
   double lim71=cap71(m,d,eq);
   frac*=factor_test;double caps[]={s.maxq,eq*frac/(unit+frac*immediate),(lim71*eq-e[2])/(unit+lim71*immediate),(7.5*eq-e[0])/(n+7.5*immediate),(.5*eq-e[1])/(n*s.margin+.5*immediate),(!sniper&&policy_id)?(pol.total*eq-other_risk)/(unit+pol.total*immediate):1e99};
   int capidx=min_element(caps,caps+6)-caps;
   double maxq=min({s.maxq,eq*frac/(unit+frac*immediate),(lim71*eq-e[2])/(unit+lim71*immediate),(7.5*eq-e[0])/(n+7.5*immediate),(.5*eq-e[1])/(n*s.margin+.5*immediate)});
   if(!sniper&&policy_id)maxq=min(maxq,(pol.total*eq-other_risk)/(unit+pol.total*immediate));
   double fullsize=qty_floor(maxq,s.step);bool split=(mode==3||mode==5)&&eligible(m,k)&&!raw;
   double fraction=reserve==0?.5:reserve==1?(trend_at(t)==d?1.:.5):reserve>=2?1.:.75;
   double size=split?qty_floor(fullsize*fraction,s.step):fullsize;if(size+1e-9<s.minq){blocked++;log("min_lot_risk_margin");return false;}
   double fee=size*perfee(m,entry)*q[m].fx, risk=size*unit;
   double posteq=eq-size*immediate,pr=(risk+e[2])/posteq,pm=(e[1]+size*n*s.margin)/posteq,pl=(e[0]+size*n)/posteq;
   if(pr>lim71+1e-9||pr>.020000001||pm>.500000001||pl>7.50000001){breaches++;throw runtime_error("entry gate");}
   if(probe){
    double friction=(sp+2*slip[m]+2*perfee(m,entry))/dist;
    int g=m==0?context_grade(t,d):0; int sk=raw?13:k; 
    double learnedR=rsum[m][sk][d>0]/(rcount[m][sk][d>0]+20.0);
    double score=0.;
    if(rank_kind==1)score=-friction;
    else if(rank_kind==2)score=.1*g-friction;
    else if(rank_kind==3)score=learnedR-friction;
    else if(rank_kind==4)score=(learnedR-friction)*(risk/max(eq,1.));
    else if(rank_kind==5)score=learnedR+.1*g-friction;
    // Raw fallback ranks last, otherwise raw participates in the same constrained ranking.
    if(selection_variant==8&&raw)score=-1e9;
    candidates.push_back({m,k,score,raw});return true;
   }
   if(diag)sizeaudit<<setprecision(12)<<cost<<","<<t<<","<<m<<","<<k<<","<<d<<","<<eq<<","<<size<<","<<frac<<","<<risk/posteq<<","<<pr<<","<<pm<<","<<pl<<","<<capidx<<","<<caps[1]<<","<<caps[2]<<","<<caps[3]<<","<<caps[4]<<"\n";
   if(slot61&&!sniper&&pol.slot&&other_n>=1)slotfills61++;if(raw)raw_fills++;
   maxrisk=max(maxrisk,pr);maxmargin=max(maxmargin,pm);maxlev=max(maxlev,pl);
   log("filled");if(k==12&&m<2&&hyp68[m]==7)usedwinner68[m][d>0]=winner68[m][d>0];dayfills67++;if(m==0&&k==7)ndaily++;cash-=fee;p.push_back({m,k,d,size,entry,stop,target,risk,fee,0,t,stop,entry});p.back().cost_ratio=(sp+2*slip[m]+2*perfee(m,entry))/dist;p.back().ctx=context_grade(t,d);
   if(split){auto &z=p.back();z.budget=fullsize*unit;z.used=risk;z.orig_ep=entry;z.orig_dist=dist;z.last=t;if(m==0)pending[k].stop_t=0;}
   auto actual=exposure();double actualeq=mark();if(actual[1]>.5*actualeq+1e-6||actual[0]>7.5*actualeq+1e-6||risk+e[2]>.02*actualeq+1e-6)throw runtime_error("postfill gate");observe(actualeq,false);
   return true;
  };
  auto scan=[&](bool probe){for(int m=0;m<3;m++){if(!(mask&(1<<m))||!b[m])continue;
   for(int k=0;k<(m==0?(repair_id?13:new_id?12:pat_id?11:learn_id?10:extra_id?9:daily_id?8:(candle_id?7:(long_id?6:5))):1);k++)process(m,k,probe);}};
  if(g72.sw&&preempt&&b[0]&&!halted){
    auto native_probe72=[&](){int was=blocked;candidates.clear();for(int k=0;k<=8;k++)process(0,k,true);if(b[1])process(1,0,true);blocked=was;auto a=candidates;candidates.clear();stable_sort(a.begin(),a.end(),[](auto u,auto v){return u.score>v.score;});return a;};
    // If a core signal already fits, preserve fallbacks; normal scan handles it.
    if(native_probe72().empty())for(int i=int(p.size())-1;i>=0;i--){auto z=p[i];if(z.m!=0||!(z.k==9||(pat_preempt&&(z.k==10||z.k==11||z.k==12))))continue;
      double px=exitquote(z)-z.d*slip[z.m],locked=(z.d*(z.sl-z.ep)-slip[z.m]-perfee(z.m,z.sl))*z.q*q[z.m].fx-z.fee-z.swap;
      double gross=z.q*z.d*(px-z.ep)*q[z.m].fx,fee=z.q*perfee(z.m,px)*q[z.m].fx;
      if(g72.sw==2&&locked>0)continue;if(g72.sw==3&&gross-fee-z.fee-z.swap>=0)continue;
      double oldcash=cash;auto oldp=p;int oldblocked=blocked;cash+=gross-fee;p.erase(p.begin()+i);
      vector<Candidate> options;if(mark()>0&&1-mark()/peak<ddlock){switch_probes72++;options=native_probe72();}
      p=move(oldp);cash=oldcash;blocked=oldblocked;
      if(options.empty()||(g72.sw==3&&-options[0].score>z.cost_ratio))continue;
      auto a=options[0];close(i,px,t,"management_switch");observe(mark(),true);if(!process(a.m,a.k,false))throw runtime_error("switch commitment failed after validated probe");switches72++;break;
    }
  }
  if(selection_variant==0){scan(false);}
  else{
   int blocked_before=blocked;scan(true); // Probe never commits a trade or mutates portfolio.
   blocked=blocked_before;
   if(candidates.size()>1)priority_conflicts++;
   int firstm=candidates.empty()?-1:candidates[0].m,firstk=candidates.empty()?-1:candidates[0].k;
   stable_sort(candidates.begin(),candidates.end(),[](auto a,auto b){return a.score>b.score;});
   if(!candidates.empty()&&(candidates[0].m!=firstm||candidates[0].k!=firstk))reordered++;
   for(auto item:candidates)process(item.m,item.k,false);
  }
  // New candidates only after native fills, never re-order native signals.
  if(hyp68[0]||hyp68[1]){candidates.clear();int was=blocked;
    for(int m=0;m<2;m++)if(hyp68[m])process(m,12,true);
    blocked=was;stable_sort(candidates.begin(),candidates.end(),[](auto a,auto b){return a.score>b.score;});
    for(auto a:candidates)process(a.m,a.k,false);
  }
  // Synchronous conservative adverse marks; capped at stop, gap handled at open.
  double worst=cash,wmargin=0;
  for(auto z:p){double px=exitquote(z),high=q[z.m].bid;auto x=b[z.m];if(x){double sp=max(x->sp,.001)*spread_mult; if(z.m!=0)sp=max(sp,(z.m==1?1.5:.003)*spread_mult);px=z.d>0?max(x->l,z.sl-slip[z.m]):min(x->h+sp,z.sl+slip[z.m]);high=x->h+sp;
     if(shockmode76){double open=x->o+(z.d<0?sp:0),adverse=z.d>0?x->l:x->h+sp;
       if(z.d*(adverse-z.sl)<=0){double fill=(z.d*(open-z.sl)<=0?open:z.sl)-z.d*(slip[z.m]+shock_px76(z.m));px=z.d>0?min(px,fill):max(px,fill);}}
   }
   worst+=z.q*(z.d*(px-z.ep)-perfee(z.m,px))*q[z.m].fx;wmargin+=z.q*high*q[z.m].fx*specs[z.m].margin;}
  observe(worst,false);
  if(wmargin>0&&worst<=wmargin*.5&&!liquidating){stopouts++;halted=true;liquidating=true;}
  for(int i=int(p.size())-1;i>=0;i--){auto z=p[i];auto x=b[z.m];if(!x)continue;double sp=max(x->sp,.001)*spread_mult;if(z.m!=0)sp=max(sp,(z.m==1?1.5:.003)*spread_mult);double op=x->o+(z.d<0?sp:0),lo=x->l+(z.d<0?sp:0),h=x->h+(z.d<0?sp:0);
   if(z.d*(op-z.sl)<=0)close(i,op-z.d*slip[z.m],t,z.m==0&&z.sl!=z.initial_sl?"trail_gap":"spread_gap");
   else if((z.d>0?lo<=z.sl:h>=z.sl))close(i,z.sl-z.d*slip[z.m],t,z.m==0&&z.sl!=z.initial_sl?"trail_stop":"stop");
   else if((z.d>0?h>=z.tp:lo<=z.tp))close(i,z.tp-z.d*slip[z.m],t,"target");
   else if(ix[z.m]>=hi[z.m])close(i,x->c+(z.d<0?sp:0)-z.d*slip[z.m],t,"end");
  }
  if(stress65==7)for(auto &z:p)if(z.pending_sl73!=0&&b[z.m]){
   auto x=b[z.m];double sp=max(x->sp,z.m==0?.01:z.m==1?1.5:.003)*spread_mult;
   double cl=x->c+(z.d<0?sp:0);
   if(z.d*(z.pending_sl73-z.sl)>1e-8){
    if(z.d*(cl-z.pending_sl73)>=max(specs[z.m].point,sp)-1e-9){z.sl=z.pending_sl73;applied73++;}
    else late_reject73++;
   }
   z.pending_sl73=0;
  }
  vector<double> old_sl73;old_sl73.reserve(p.size());for(auto &z:p)old_sl73.push_back(z.sl);
  for(auto &z:p)if(b[z.m]){auto x=b[z.m];double R=abs(z.ep-z.initial_sl),sp=max(x->sp,z.m==0?.001:z.m==1?1.5:.003)*spread_mult;if(R<=0)continue;
    double favorable=z.d>0?x->h:x->l+sp,adverse=z.d>0?x->l:x->h+sp;
    z.mfe72=max(z.mfe72,z.d*(favorable-z.ep)/R);z.mae72=max(z.mae72,-z.d*(adverse-z.ep)/R);
    if(g72.lock&&scope72(z.m,z.k,z.d)&&z.mfe72>=g72.trigger&&(g72.lock!=4||z.d*(x->c+(z.d<0?sp:0)-z.ep)>=g72.trigger*R)&&(g72.lock!=2||context_grade(t+60,z.d)<=0)){
      double point=specs[z.m].point,cl=x->c+(z.d<0?sp:0),lock=g72.lock==3?g72.lockparam*z.mfe72:g72.lockparam;
      double desired=z.ep+z.d*lock*R;desired=z.d>0?min({desired,cl-point,z.tp-point}):max({desired,cl+point,z.tp+point});
      double prop=round_px(desired,point,-z.d);if(z.d*(prop-z.sl)>point*.5){z.sl=prop;locks72++;}
    }
  }
  if(optim==4)for(auto &z:p)if(oeligible(z.m,z.k)&&b[z.m]&&!z.target_extended){
   auto x=b[z.m];long nt=t+60;double R=abs(z.ep-z.initial_sl);
   double px=x->c+(z.d<0?max(x->sp,.001)*spread_mult:0);
   if(context_grade(nt,z.d)==2&&z.d*(px-z.ep)>=p1*R&&z.d*(z.tp-z.ep)>p1*R){
    z.tp=round_px(z.ep+(z.tp-z.ep)*p2,specs[z.m].point,z.d);z.target_extended=true;
   }
  }
  if(exitmode>=1&&exitmode<=4)for(auto &z:p)if(exeligible(z.m,z.k)&&b[z.m]){
   auto x=b[z.m];double sp=max(x->sp,.001)*spread_mult;
   double favorable=z.d>0?x->h:x->l+sp;
   if(z.d*(favorable-z.best)>0)z.best=favorable;
   double R=abs(z.ep-z.initial_sl);
   if(exitmode<=2&&z.d*(z.best-z.ep)>=(z.d>0&&lapply(z.k)&&larm>0?larm:(z.cost_ratio>cut?high_arm:arm))*R&&t-z.t>=age_min*60){
    double proposed=exitmode==1?z.ep+z.d*(z.d>0&&lapply(z.k)&&larm>0?llock:lockr)*R:z.best-z.d*lockr*R;
    proposed=round_px(proposed,specs[z.m].point,-z.d);
    // clamp below original target; avoid stops on the wrong side of target.
    proposed=z.d>0?min(proposed,z.tp-specs[z.m].point):max(proposed,z.tp+specs[z.m].point);
    if(z.d*(proposed-z.sl)>0)z.sl=proposed;
   }
  }
  if(sniper_rule>=3)for(auto &z:p)if(z.m==0&&z.k==0&&b[0]){
   auto x=b[0];double favorable=z.d>0?x->h:x->l+max(x->sp,.001)*spread_mult;
   if(z.d*(favorable-z.best)>0)z.best=favorable;
   double R=abs(z.ep-z.initial_sl);
   if(z.d*(z.best-z.ep)>=(sniper_rule==3?1.:1.5)*R){
    double proposed=round_px(z.ep+z.d*.25*R,specs[0].point,-z.d);
    if(z.d*(proposed-z.sl)>0)z.sl=proposed;
   }
  }
  if(protect_module>=0)for(auto &z:p)if(z.m==0&&z.k==protect_module&&b[0]){
   auto x=b[0];double favorable=z.d>0?x->h:x->l+max(x->sp,.001)*spread_mult;
   if(z.d*(favorable-z.best)>0)z.best=favorable;double R=abs(z.ep-z.initial_sl);
   if(z.d*(z.best-z.ep)>=p1*R){
    double proposed=round_px(z.ep+z.d*p2*R,specs[0].point,-z.d);
    proposed=z.d>0?min(proposed,z.tp-specs[0].point):max(proposed,z.tp+specs[0].point);
    if(z.d*(proposed-z.sl)>0)z.sl=proposed;
   }
  }
  if(orb_mode>=5)for(auto &z:p)if(z.m==0&&z.k==2&&b[0]){
   auto x=b[0];double sp=max(x->sp,.001)*spread_mult;
   double favorable=z.d>0?x->h:x->l+sp;
   if(z.d*(favorable-z.best)>0)z.best=favorable;
   double R=abs(z.ep-z.initial_sl);
   if(z.d*(z.best-z.ep)>=arm_r*R){
     double proposed=orb_mode==5?z.ep:z.best-z.d*trail_r*R;
     // Round conservatively and only tighten. If retraced through new stop, next quote exits.
     proposed=round_px(proposed,specs[0].point,-z.d);
     if(z.d*(proposed-z.sl)>0)z.sl=proposed;
   }
  }
  if(exit61==1||exit61==2)for(auto &z:p)if(z.m==0&&b[0]&&(z.k==0||z.k==2||z.k>=6)&&!z.target_extended){
   auto x=b[0]; double R=abs(z.ep-z.initial_sl),targetdist=z.d*(z.tp-z.ep);if(R<=0||targetdist<=0)continue;
   double px=x->c+(z.d<0?max(x->sp,.01)*cost:0);
   double progress=z.d*(px-z.ep)/targetdist;
   if(context_grade(t+60,z.d)==2&&progress>=.70&&progress<1.){
    double mult=exit61==1?1.25:1.5;
    // Lock half original target, but never move stop away. No change if already at better stop.
    double stop=round_px(z.ep+z.d*.50*targetdist,specs[0].point,-z.d);
    double target=round_px(z.ep+z.d*targetdist*mult,specs[0].point,z.d);
    if(z.d*(stop-z.sl)>0)z.sl=stop;
    z.tp=target;z.target_extended=true;ext61++;
   }
  }
  // Second diagnostic: extend only when near the original target, without tightening the stop.
  // This isolates a pure target extension from the stop change in the initial experiments.
  if(exit61>=4)for(auto &z:p)if(z.m==0&&b[0]&&!z.target_extended){
   bool scope_ok=exit61==4?z.k==0:exit61==5?z.k>=6:(z.k==0||z.k==2||z.k>=6);
   if(!scope_ok)continue;auto x=b[0];double dist=z.d*(z.tp-z.ep);if(dist<=0)continue;
   double px=x->c+(z.d<0?max(x->sp,.01)*cost:0);
   double progress=z.d*(px-z.ep)/dist;
   if(context_grade(t+60,z.d)!=2||progress<.85||progress>=1.)continue;
   if(exit61==7){
    double locked=(z.d*(z.sl-z.ep)-slip[0]-perfee(0,z.sl))*z.q*q[0].fx-z.fee-z.swap;
    if(locked<0)continue;
   }
   z.tp=round_px(z.ep+z.d*1.25*dist,specs[0].point,z.d);z.target_extended=true;ext61++;
  }
  // Trailing-only variant: after reaching 1.5R close, lock 0.5R, then trail by 1.0R off known close.
  if(exit61==3)for(auto &z:p)if(z.m==0&&b[0]&&(z.k==0||z.k==2||z.k>=6)){
   auto x=b[0];double R=abs(z.ep-z.initial_sl),px=x->c+(z.d<0?max(x->sp,.01)*cost:0);
   if(R>0&&context_grade(t+60,z.d)==2&&z.d*(px-z.ep)>=1.5*R){
    double stop=round_px(px-z.d*R,specs[0].point,-z.d);
    stop=z.d>0?min(stop,z.tp-specs[0].point):max(stop,z.tp+specs[0].point);
    if(z.d*(stop-z.sl)>0)z.sl=stop;
   }
  }
  if(g72.xlock)for(auto &z:p)if(b[z.m]&&scope74(z.m,z.k,z.d)){
    auto x=b[z.m];double R=abs(z.ep-z.initial_sl);if(R<=0||z.q<=0||q[z.m].fx<=0)continue;
    double sp=max(x->sp,z.m==0?.01:z.m==1?1.5:.003)*spread_mult;
    double cl=x->c+(z.d<0?sp:0),cur=z.d*(cl-z.ep)/R,pt=specs[z.m].point;
    if(z.mfe72<g72.xarm||(g72.xlock==4&&cur<g72.xarm))continue;
    double level=g72.xlevel;
    if(g72.xlock==1||g72.xlock==4)level+=(slip[z.m]+perfee(z.m,cl)+(z.fee+z.swap)/(z.q*q[z.m].fx))/R;
    if(g72.xlock==3)level=max(.25,z.mfe72-g72.xlevel);
    double prop=round_px(z.ep+z.d*level*R,pt,-z.d);
    if(z.d*(prop-z.sl)>pt*.5&&z.d*(cl-prop)>=max(pt,sp)-1e-9&&z.d*(z.tp-prop)>=pt-1e-9){z.sl=prop;locks74++;}
  }
  if(c77.mode)for(auto &z:p)if(b[z.m]&&scope77(z.m,z.k,c77.scope)){
    auto x=b[z.m]; double R=abs(z.ep-z.initial_sl),pt=specs[z.m].point;
    if(R<=0||z.q<=0||q[z.m].fx<=0)continue;
    double sp=max(x->sp,.01)*spread_mult,cl=x->c+(z.d<0?sp:0),cur=z.d*(cl-z.ep)/R;
    int ctx=context_grade(t+60,z.d);
    if(c77.ctx&&ctx>0)continue;
    if(c77.mode==3?(z.mfe72<c77.arm||cur<.25):(cur<c77.arm))continue;
    double level=.1*R+slip[z.m]+perfee(z.m,cl)+(z.fee+z.swap)/(z.q*q[z.m].fx);
    double desired=z.ep+z.d*level;
    if(c77.mode==2){
      auto &bars=feeds[z.m];size_t j=ix[z.m];if(j<15||bars[j-15].t<z.t||bars[j-1].t-bars[j-15].t!=14*60)continue;
      double edge=z.d>0?1e99:-1e99;
      for(size_t k=j-15;k<j;k++){auto &a=bars[k];edge=z.d>0?min(edge,a.l):max(edge,a.h+max(a.sp,.01)*spread_mult);}
      desired=edge-z.d*.05*R;
      if(z.d*(desired-z.ep)<level)continue;
    }
    double prop=round_px(desired,pt,-z.d);
    if(z.d*(prop-z.sl)>pt*.5&&z.d*(cl-prop)>=max(pt,sp)-1e-9&&z.d*(z.tp-prop)>=pt-1e-9){z.sl=prop;lock77++;}
  }
  // Check all net bar-end stop changes, including inherited management. No retroactive fill.
  for(size_t j=0;j<p.size();j++){auto &z=p[j];if(!b[z.m]||z.sl==old_sl73[j])continue;
   if(z.d*(z.sl-old_sl73[j])< -1e-8)throw runtime_error("stop loosened");
   auto x=b[z.m];double sp=max(x->sp,z.m==0?.01:z.m==1?1.5:.003)*spread_mult;
   double cl=x->c+(z.d<0?sp:0),dist=z.d*(cl-z.sl);
   bool bad=dist<=0,near=dist<max(specs[z.m].point,sp)-1e-9;
   if(bad)badstop73++;if(near)nearsl73++;
   if((stress65==6||stress65==7)&&near){z.sl=old_sl73[j];rejected73++;}
   else if(stress65==7){z.pending_sl73=z.sl;z.sl=old_sl73[j];queued73++;}
  }
  for(int m=0;m<3;m++)if(b[m]){q[m].bid=b[m]->c;q[m].sp=max(b[m]->sp,m==0?.01:m==1?1.5:.003)*spread_mult;}
  observe(mark(),true);
 }
 if(end-start>400L*86400)report();if(!p.empty())throw runtime_error("unclosed at end");
 return {cash,dd,gl?gp/gl:0,maxrisk,maxmargin,maxlev,int(tr.size()),halted,blocked,overruns,breaches,stopouts,tr,adds,retries,priority_conflicts,reordered,raw_fills,locks72,partials72,early72,holds72,switches72,switch_probes72,badstop73,nearsl73,rejected73,queued73,applied73,late_reject73,locks74,early74,maxdd_eur76,shock_eur76,shock_n76,lock77,early77};
}
#ifndef TEST_ENGINE
int main(int argc,char**argv){
 if(argc!=3)return 1;load(argv[1]);string out=argv[2];ofstream f(out+"/portfolio.csv"),l(out+"/portfolio_trades.csv");
 f<<"mask,period,cost,start_capital,end_equity,return_pct,dd_pct,pf,trades,halt,blocked,realized_risk_overruns,entry_gate_breaches,stopouts,max_entry_risk,max_entry_margin,max_entry_leverage\n";
 l<<"mask,period,cost,symbol,module,side,entry,exit,qty,entry_px,exit_px,planned_risk,pnl,reason\n";
 // Common historical overlap, dates expressed in broker wall clock as epoch seconds.
 vector<tuple<string,long,long>> periods={{"dev",1756684800,1767225600},{"validation",1767225600,1782864000},{"check",1782864000,1795219200},{"full",1756684800,1795219200}};
 for(int mask:{1,2,3})for(auto [sc,gc,mc,pc,oslot]:vector<tuple<int,int,int,int,bool>>{{0,1000000,6,2,false},{11,1000000,6,3,true},{12,1000000,6,3,true},{13,1000000,6,3,true},{14,1000000,6,3,true},{15,1000000,6,3,true},{16,1000000,6,3,true},{17,1000000,6,3,true},{18,1000000,6,3,true},{19,1000000,6,3,true}}){
 if(sc!=0&&sc!=18&&sc!=19)continue;scenario67=sc;globalcap67=gc;modulecap67=mc;poscap67=pc;allow_other67=oslot;
 for(auto [period,start,end]:periods)for(int cost:{1,2,3,5})for(double starting:{1500.,5000.,10000.}){
 if(stress65&&period!="extended")continue; if(!stress65&&period!="extended"&&starting!=5000.)continue;if(cost>3&&period!="extended")continue;
  auto r=run(mask,start,end,1500,cost);f<<setprecision(12)<<mask<<","<<period<<","<<cost<<",1500,"<<r.end<<","<<(r.end/1500-1)*100<<","<<r.dd*100<<","<<r.pf<<","<<r.trades<<","<<r.halt<<","<<r.blocked<<","<<r.overruns<<","<<r.entrybreaches<<","<<r.stopouts<<","<<r.maxrisk<<","<<r.maxmargin<<","<<r.maxlev<<","<<ext61<<","<<slotfills61<<"\n";
  if(period=="full")for(auto z:r.logs)l<<setprecision(12)<<mask<<","<<period<<","<<cost<<","<<starting<<","<<names[z.m]<<","<<z.k<<","<<z.d<<","<<z.start<<","<<z.end<<","<<z.q<<","<<z.ep<<","<<z.xp<<","<<z.risk<<","<<z.pnl<<","<<z.reason<<"\n";
 }cerr<<"36 scenarios completed\n";
}
#endif




int main(int argc,char**argv){
 if(argc<2)return 1;string dir=argv[1];int stage71=getenv("P77B_STAGE")?atoi(getenv("P77B_STAGE")):0;string tag=stage71==0?"dev_":stage71==1?"full_":stage71==2?"eval_":"diagnostic_";stress65=getenv("PHASE65_STRESS")?atoi(getenv("PHASE65_STRESS")):0;
 load(dir+"/MultiAsset_Phase11_Sessions/joint_feed");prepare_confirmation();prepare_ranges76();shockmode76=getenv("P76_SHOCK")?atoi(getenv("P76_SHOCK")):0;if(shockmode76<0||shockmode76>3)throw runtime_error("invalid shock");if(shockmode76==3)stress65=7;
 {ifstream z("Phase71_Reflection/regimes.csv");if(!z)throw runtime_error("regime missing");string row;while(getline(z,row)){auto a=split(row);reg71[stoi(a[0])][stol(a[1])]={stod(a[2]),stod(a[3]),stod(a[4])};}}
 auto flags=[&](string file,auto &dest){ifstream g(file);string row;while(getline(g,row)){auto a=split(row);vector<int> v;for(int i=1;i<a.size();i++)v.push_back(stoi(a[i]));dest[stol(a[0])]=v;}};
 flags(dir+"/MultiAsset_Phase18_MA50/nas_flags.csv",context);flags(dir+"/MultiAsset_Phase26_S2_Audit/s2_flags.csv",s2flags);context_id=12;gate_id=19;
 string row;ifstream g(dir+"/MultiAsset_Phase28_ReversalWindow/long_flags.csv");while(getline(g,row)){auto a=split(row);longs[stol(a[0])].at(stoi(a[1])-1)=stod(a[2]);}
 ifstream c(dir+"/MultiAsset_Phase40_ShockRetest/flags.csv");while(getline(c,row)){auto a=split(row);candles[stol(a[0])].at(stoi(a[1])-1)={stoi(a[2]),stod(a[3])};}
 ifstream df(dir+"/daily_flags.csv");while(getline(df,row)){auto a=split(row);dailies[stol(a[0])].at(stoi(a[1])-1)={stoi(a[2]),stod(a[3])};}
 rev_carry=1;hold[5]=1440;rr[5]=4;reversal_risk=.01;swapstress=3;long_id=5;carry_exit_mode=0;orb_mode=0;rr[2]=4;
 candle_id=3;rr[6]=3;hold[6]=180;candle_risk=.005;

 ifstream ns("Phase68_Regime/signals.csv");if(!ns)throw runtime_error("new flags missing");while(getline(ns,row)){auto a=split(row);int m=stoi(a[0]),h=stoi(a[2]);long t=stol(a[1]);if(stress65==1)t+=60;sig68[m][t].at(h)={stoi(a[3]),stod(a[4])};}
 ifstream ex("Phase49/flags.csv");while(getline(ex,row)){auto a=split(row);extras[stol(a[0])].at(stoi(a[1])-1)={stoi(a[2]),stod(a[3])};}
 ifstream ml("Phase50/flags.csv");while(getline(ml,row)){auto a=split(row);learned[stol(a[0])].at(stoi(a[1])-1)={stoi(a[2]),stod(a[3])};}
 ifstream pa("Phase52/patterns_flags.csv");while(getline(pa,row)){auto a=split(row);patterns[stol(a[0])].at(stoi(a[1])-1)={stoi(a[2]),stod(a[3])};}
 ifstream nv("Phase53/flags.csv");while(getline(nv,row)){auto a=split(row);novel[stol(a[0])].at(stoi(a[1])-1)={stoi(a[2]),stod(a[3])};}
 ifstream fp("Phase57/flags.csv");while(getline(fp,row)){auto a=split(row);repair[stol(a[0])].at(stoi(a[1])-1)={stoi(a[2]),stod(a[3])};}
 ifstream af("Phase55_Audit/atr/atr.csv");while(getline(af,row)){auto a=split(row);atrh[stol(a[0])]=stod(a[1]);}
 ifstream fe("Phase57/features.csv");while(getline(fe,row)){auto a=split(row);lfeatures[stol(a[0])]={stod(a[1]),stod(a[2]),stod(a[3])};}
 audit.open(string(getenv("SNOW_OUT"))+"/run_signals_audit_"+to_string(shockmode76)+"_"+to_string(stress65)+".csv");audit<<"scenario,cost,t,market,module,side,stage,status\n";
 sizeaudit.open(string(getenv("SNOW_OUT"))+"/run_size_audit_"+to_string(shockmode76)+"_"+to_string(stress65)+".csv");sizeaudit<<"cost,t,market,module,side,equity,quantity,nominal_risk_fraction,new_risk_fraction,total_risk_fraction,margin_fraction,notional_multiple,binding_limit,module_cap,portfolio_cap,notional_cap,margin_cap\n";
 ofstream f(string(getenv("SNOW_OUT"))+"/"+tag+"results_"+to_string(shockmode76)+"_"+to_string(stress65)+".csv"),l(string(getenv("SNOW_OUT"))+"/"+tag+"trades_"+to_string(shockmode76)+"_"+to_string(stress65)+".csv");
 f<<"case_id,disabled_module,regime_guard,cost_guard,dd_guard,streak_guard,concentration_guard,eur_cap,scenario,global_cap,module7_cap,position_cap,other_slot_unlocked,variant,config,scope,filter,size,rr,arm,lock,add,add_risk,add_rr,width,costcap,rscope,rtype,rthreshold,rsize,snroom,period,cost,start_equity,end_equity,return_pct,dd_pct,pf,trades,wins,halt,overruns,entrybreaches,stopouts,priority_conflicts,reordered,raw_fills,max_entry_risk,max_entry_margin,max_entry_notional,target_extensions,free_slot_fills,management_locks,management_partials,management_early,management_extensions,management_switches,switch_probes,wrong_side_stop_updates,near_stop_updates,rejected_stop_updates,queued_stop_updates,applied_stop_updates,late_rejected_stop_updates,extra_locks74,extra_early74,reserve_factor,shock_mode,max_marked_dd_eur,shock_extra_eur,shock_fills,locks77,early77,execution_stress,trim77b\n";
 l<<"case_id,scenario,variant,config,period,cost,start_equity,symbol,module,side,entry,exit,qty,entry_px,exit_px,planned_risk,pnl,sl,tp,reason,leg,mfe_R,mae_R,partial_qty\n";
 vector<tuple<string,long,long>> periods={{"dev",1756684800,1767225600},{"validation",1767225600,1782864000},{"check",1782864000,1795219200},{"new",1795219200,1797033600},{"extended",1756684800,1797033600}};
 struct C{int scope=0,filter=9;double size=.5,rr=0.,arm=0.,lock=.25;int add=0;double addr=.0025,addrr=2.,width=0.,costcap=0.;int rs=0,rt=0;double th=0,sz=1.,sn=0.;};
 vector<C> configs={{}};
 for(double cap:{0.,.05})for(auto [rt,th,sz]:vector<tuple<int,double,double>>{{0,0.,1.},{1,.6,.5},{2,1.5,0.},{2,1.5,.5}})for(double sn:{0.,1.}){C c;c.rs=1;c.rt=rt;c.th=th;c.sz=sz;c.costcap=cap;c.sn=sn;configs.push_back(c);}
 if(argc>2){periods.clear();long t=1756684800; for(long end:{1759276800L,1761955200L,1764547200L,1767225600L,1769904000L,1772323200L,1775001600L,1777593600L,1780272000L,1782864000L,1785542400L,1788220800L,1790812800L,1793491200L,1796083200L,1797033600L}){periods.emplace_back(to_string(t),t,end);t=end;}periods.emplace_back("extended",1756684800,1797033600);}
 
 if(stress65==1){
   for(int m=0;m<2;m++){auto &v=feeds[m];for(size_t i=v.size();i-->0;){if(i>0&&v[i].t==v[i-1].t+60){copy(std::begin(v[i-1].s),end(v[i-1].s),std::begin(v[i].s));copy(std::begin(v[i-1].v),end(v[i-1].v),std::begin(v[i].v));}else{fill(std::begin(v[i].s),end(v[i].s),0);fill(std::begin(v[i].v),end(v[i].v),0.);}}}
   auto shift=[](auto &map){auto shifted=map;shifted.clear();for(const auto &pair:map)shifted[pair.first+60]=pair.second;map.swap(shifted);};
   shift(context);shift(s2flags);shift(longs);shift(candles);shift(dailies);shift(extras);shift(learned);shift(patterns);shift(novel);shift(repair);
 }
 vector<Bar> original=feeds[0]; unordered_map<long,pair<int,double>> open_signals;
 ifstream ss("Phase58/open_signals.csv");while(getline(ss,row)){auto a=split(row);open_signals[stol(a[0])]={stoi(a[1]),stod(a[2])};}

 ifstream base("Phase58/round1_trades.csv");getline(base,row);
 while(getline(base,row)){auto a=split(row);if(a.size()<18||stoi(a[0])!=0)continue;double risk=stod(a[12]);if(risk<=0)continue;
 prior_trades.push_back({a[4]=="GOLD.pro"?0:a[4]=="US100.pro"?1:2,stoi(a[5]),stoi(a[6]),stoi(a[3]),stol(a[8]),stod(a[13])/risk});}
 // Variant 0: baseline; 1–3 add previously rejected raw signals with respective maximum opening risks.
 // No changes to total exposure, 20% drawdown lock, stop, target, or global risk limit.
 // 0=P59; 1=P60 .75; 2=P60 1%; 3=DD allocation; 4=online R; 5=combined.
 // 6/7=protected slot on .75/1%; 8/9=target extension on .75/1%; 10=trailing on 1%;
 // 11=DD+small extension; 12=DD+slot+small extension; 13=1%+slot+small extension.
 dailylog.open(string(getenv("SNOW_OUT"))+"/"+tag+"daily_"+to_string(shockmode76)+"_"+to_string(stress65)+".csv");dailylog<<"case_id,cost,start_equity,date_epoch,balance,equity,open_positions,quotes_present,last_quote_epoch,drawdown_to_date_pct\n";
 for(int variant:{1}){
  phase65=variant;phase64=variant%2?13:4;phase63=variant%2?7:16;phase62=variant%2?50:49;
  if(getenv("PHASE65_VARIANTS")){auto v=split(getenv("PHASE65_VARIANTS"));bool yes=false;for(auto a:v)if(stoi(a)==variant)yes=true;if(!yes)continue;}
  alloc_variant=6; riskmode61=0; exit61=0; slot61=0;
  selection_variant=1;rank_kind=1;relax_hierarchy=false;raw_enabled=false;seed_prior=false;
  feeds[0]=original;additional_times.clear();supplemental.clear();
 int id=-1;
 for(auto cfg:configs){id++;if(id!=14)continue;if(argc>2){bool yes=false;for(int j=2;j<argc;j++)if(id==stoi(argv[j]))yes=true;if(!yes)continue;}
 lscope=cfg.scope;lf=cfg.filter;lsize=cfg.size;lrr=cfg.rr;larm=cfg.arm;llock=cfg.lock;lwidth=cfg.width;lcost=cfg.costcap;rscope=cfg.rs;rtype=cfg.rt;rthreshold=cfg.th;rsize=cfg.sz;snroom=cfg.sn;
 daily_id=1;daily_risk=.005;daily_costlimit=.07;daily_width=2;rr[7]=3;hold[7]=360;
 mode=3;scope=2;waitbars=0;maxadds=1;direction=0;expiry=90;quality=0;retryrr=0;reserve=2;trigger=1;
 expiry=phase63==31?240:180; if(phase63==32)quality=3; if(phase63==33)trigger=1,expiry=120;
 extra_id=4;extra_risk=.005;rr[8]=2;hold[8]=180;extra_cost=.1;session_start=1;session_end=21;
 learn_id=6;learn_risk=.005;rr[9]=3;hold[9]=120;learn_cost=.10;preempt=1;altgate=-1;
 exitmode=1;exscope=0;arm=.75;lockr=.25;age_min=0;cut=.055;high_arm=1.;
 
 
 
 
 

 optim=6;os=0;p1=1.5;p2=.25;protect_module=9;
 pat_id=3;pat_risk=.005;rr[10]=2;hold[10]=180;pat_preempt=1;pat_cost=.10;
 new_id=8;new_risk=.005;rr[11]=3;hold[11]=180;
 partial_scope=0;session_filter=2;weekday_filter=0;session_scope=1;core_filter=0;
 repair_id=cfg.add;repair_risk=cfg.addr;rr[12]=cfg.addrr;hold[12]=180;
 atrmode=2;atrmin=1.;atrmax=3.;throttle=0;sniper_rule=0;loss_rule=0;rr[0]=4;
 vector<Manage72> cases;{ifstream z("Phase77_ParetoWave2/engine_cases.csv");if(!z)throw runtime_error("cases missing");string row;while(getline(z,row)){auto a=split(row);if(a.size()!=20)throw runtime_error("invalid cases");cases.push_back({stoi(a[0]),stoi(a[1]),stoi(a[2]),stoi(a[3]),stod(a[4]),stod(a[5]),stoi(a[6]),stoi(a[7]),stod(a[8]),stod(a[9]),stoi(a[10]),stod(a[11]),stoi(a[12]),stoi(a[13]),stoi(a[14]),stoi(a[15]),stoi(a[16]),stod(a[17]),stod(a[18]),stoi(a[19])});}}
 set<int> selected;if(stage71>=2){ifstream z(stage71==2?"Phase77_ParetoWave2/selected.txt":"Phase77_ParetoWave2/diagnostic_selected.txt");if(!z)throw runtime_error("selected missing");int id;while(z>>id)selected.insert(id);}
 unordered_map<int,double> reserves;{ifstream z("Phase77_ParetoWave2/reserves.csv");if(!z)throw runtime_error("reserves missing");string row;while(getline(z,row)){auto a=split(row);reserves[stoi(a[0])]=stod(a[1]);}}
 unordered_map<int,Config77> cfg77;{ifstream z("Phase77_ParetoWave2/config77.csv");if(!z)throw runtime_error("P77 config missing");string row;while(getline(z,row)){auto a=split(row);cfg77[stoi(a[0])]={stoi(a[1]),stoi(a[2]),stoi(a[3]),stoi(a[4]),stod(a[5])};}}
 unordered_map<int,int> trims;{ifstream z("Phase77_ParetoWave2/trims.csv");if(!z)throw runtime_error("trims missing");string row;while(getline(z,row)){auto a=split(row);trims[stoi(a[0])]=stoi(a[1]);}}
 for(auto c:cases){g72=c;reserve76=reserves.at(c.id);c77=cfg77.at(c.id);trim77b=trims.at(c.id);if(stage71>=2&&!selected.count(c.id))continue;int cid=c.id,sc=c.ref==1?18:21;g71={cid,sc,-1,0,0,c.ddguard,0,0,0};
 id68=cid;scenario67=sc;globalcap67=1000000;modulecap67=6;poscap67=3;allow_other67=true;hyp68[0]=hyp68[1]=0;guard68=0;risk68=.0035;
 if(cid!=202 && cid!=203)continue;
 for(string job:split(getenv("SNOW_JOBS"))){
  istringstream line(job);
  int model,cost,rule;long start,end;double starting;
  if(!(line>>model>>cost>>rule>>start>>end>>starting))throw runtime_error("job");
  if(cid!=model)continue;
  string period="job"+to_string(rule)+"_"+to_string(start)+"_"+to_string(end);
  lcost=cfg.costcap;daily_costlimit=.07;pat_cost=learn_cost=extra_cost=.10;
  trim77b=0;
  factor_test=(rule&8)?.25:1.;ignore9=(rule&64)!=0;omit9=(rule&32)!=0||ignore9;
  if(rule&16)daily_costlimit=.05;
  if(rule==1)lcost=daily_costlimit=.10;
  if(rule==2)lcost=daily_costlimit=.15;
  if(rule==3)pat_cost=learn_cost=extra_cost=.15;
  if(rule==4||rule==5){lcost=daily_costlimit=.10;pat_cost=learn_cost=extra_cost=.15;}
  if(rule==5||rule==6)trim77b=1;
  diag=false;auditing=false;
  auto r=run(3,start,end,starting,cost,.20);int wins=0;for(auto z:r.logs)wins+=z.pnl>0;
  f<<setprecision(12)<<id68<<","<<g71.off<<","<<g71.regime<<","<<g71.cost<<","<<g71.dd<<","<<g71.streak<<","<<g71.concentration<<","<<g71.eur<<","<<scenario67<<","<<(globalcap67==1000000?0:globalcap67)<<","<<modulecap67<<","<<poscap67<<","<<allow_other67<<","<<variant<<","<<id<<","<<cfg.scope<<","<<cfg.filter<<","<<cfg.size<<","<<cfg.rr<<","<<cfg.arm<<","<<cfg.lock<<","<<cfg.add<<","<<cfg.addr<<","<<cfg.addrr<<","<<cfg.width<<","<<cfg.costcap<<","<<cfg.rs<<","<<cfg.rt<<","<<cfg.th<<","<<cfg.sz<<","<<cfg.sn<<","<<period<<","<<cost<<","<<starting<<","<<r.end<<","<<(r.end/starting-1)*100<<","<<r.dd*100<<","<<r.pf<<","<<r.trades<<","<<wins<<","<<r.halt<<","<<r.overruns<<","<<r.entrybreaches<<","<<r.stopouts<<","<<r.priority_conflicts<<","<<r.reordered<<","<<r.raw_fills<<","<<r.maxrisk<<","<<r.maxmargin<<","<<r.maxlev<<","<<ext61<<","<<slotfills61<<","<<r.locks72<<","<<r.partials72<<","<<r.early72<<","<<r.holds72<<","<<r.switches72<<","<<r.switch_probes72<<","<<r.badstop73<<","<<r.nearsl73<<","<<r.rejected73<<","<<r.queued73<<","<<r.applied73<<","<<r.late_reject73<<","<<r.locks74<<","<<r.early74<<","<<reserve76<<","<<shockmode76<<","<<r.maxdd_eur76<<","<<r.shock_eur76<<","<<r.shock_n76<<","<<r.lock77<<","<<r.early77<<","<<stress65<<","<<trim77b<<"\n";
  for(auto z:r.logs)l<<setprecision(12)<<id68<<","<<scenario67<<","<<variant<<","<<id<<","<<period<<","<<cost<<","<<starting<<","<<names[z.m]<<","<<z.k<<","<<z.d<<","<<z.start<<","<<z.end<<","<<z.q<<","<<z.ep<<","<<z.xp<<","<<z.risk<<","<<z.pnl<<","<<z.sl<<","<<z.tp<<","<<z.reason<<","<<z.leg<<","<<z.mfe72<<","<<z.mae72<<","<<z.partial_qty72<<"\n";
 }f.flush();l.flush();cerr<<"case "<<id68<<" done\n";}
 }
}
}
