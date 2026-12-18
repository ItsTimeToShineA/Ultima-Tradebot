#property strict
#property version "12.00"
#property description "SNOW5 RiskModerate TESTER ONLY - module diagnostics and paired direction control"
#include <Trade/Trade.mqh>
#include "SNOW5_Signals.mqh"

input string GoldSymbol="GOLD.pro";
input string NasdaqSymbol="US100.pro";
input string EurUsdSymbol="EURUSD";
input bool EnableTesterOrders=true; // simulated only; OnInit refuses chart/live/demo operation
input bool EnableNasdaq=true;
input double RiskScale=0.25; // 25% of research risk; cannot exceed 100%
input double GoldRoundTripEURPerLot=8.0;
input double NasdaqRoundTripEURPerLot=2.0;
input int SlippagePoints=10;
input double MaxGoldSpread=2.0;
input double MaxNasdaqSpread=5.0;
input int BrokerUTCOffset=2;
input int VWAPResetBrokerHour=0;
input int NY08BrokerHour=15;
input ulong MagicBase=20377000;
input uint EnabledModuleMask=8191; // bits 0..12, all permitted by default
input bool LogSignals=false;
input int TestModule=-1; // -1 portfolio; 0..12 single module
input bool CompareCoinFlip=true; // Gold paired signal/anti-signal shadow test
input int ExitPolicy=0; // 0 R0 management; 1 initial SL/TP plus timeout
input bool RestoreAllocation=true;
input bool ContextDiscount=false;
input bool ResearchReverse=false;
input bool ResearchRank=false;
input bool ResearchOverlapDiscount=false;
input bool ResearchSideEvidence=false;
input bool ResearchStaleExit=false;
input bool ResearchRunnerTrail=false;
input bool AdaptiveRiskRecovery=false;
input bool DrawdownTaper=true; // reduce new position risk as equity drawdown grows
input bool AdaptiveEntryEvidence=false;
input bool AdaptiveRisk=false; // volatility adjustment from completed bars
input bool AdaptiveRegimeFilter=false; // independent hypothesis; default disabled
input bool ResearchCostGate=true; // separate test hypothesis, default R0 thresholds
input int FxMaxAgeSeconds=120;
input bool UseTickSpread=true;
input bool WickTrendGuard=false; // Skip K7 against aligned M15 and H1 context.
long wickBlockedLong=0,wickBlockedShort=0;
input bool UseNewYorkClock=true;
input bool UseStagnation=false;
input bool UsePriority=false;
input bool UseTrailing=true;
input bool UseFridayExit=false;
input string AuditTag="RiskModerate_local01"; // unique for every run
#include "SNOW5_Validation.mqh"

CTrade trade;
// This EA is attached only to the tester. No trade path outside individual tests.
datetime quoteMinute=0,quoteTime=0;
double currentSpread=0,previousSpread=0;
long usedTickSpread=0,missingTickSpread=0;
void CaptureSpread(datetime t)
{
   if(t!=quoteMinute)
   {
      previousSpread=(quoteMinute==t-60 && quoteTime>=t-15 && quoteTime<t)?currentSpread:0;
      quoteMinute=t;currentSpread=0;quoteTime=0;
   }
   MqlTick q;
   if(SymbolInfoTick(GoldSymbol,q)&&q.time>=t&&q.time<t+60&&q.bid>0&&q.ask>q.bid)
   {currentSpread=q.ask-q.bid;quoteTime=q.time;}
}
// NY 08:15 in Central European broker time. US/EU transitions differ.
int Sunday(int year,int month,int week)
{
   MqlDateTime z={};z.year=year;z.mon=month;z.day=week==0?31:1;z.hour=12;
   datetime noon=StructToTime(z);TimeToStruct(noon,z);
   if(week==0)return 31-z.day_of_week;
   return 1+(7-z.day_of_week)%7+7*(week-1);
}
int NewYorkHour(datetime t)
{
   MqlDateTime z;TimeToStruct(t,z);
   int m=z.mon,d=z.day,y=z.year;
   bool usa=(m>3&&m<11)||(m==3&&d>=Sunday(y,3,2))||(m==11&&d<Sunday(y,11,1));
   bool eu=(m>3&&m<10)||(m==3&&d>=Sunday(y,3,0))||(m==10&&d<Sunday(y,10,0));
   return 14+(eu?1:0)-(usa?1:0);
}
string root,lease;
bool owned=false,halted=false,allowed=false,tester=false;
double peak=0;
datetime lastMinute=0,lastGold=0,lastNas=0,lastManagement=0,firstObserved=0,lastObserved=0;
bool needGold=true,needNas=true,needEUR=true,needNasFilter=true;
bool ModuleOn(int k){return k>=0&&k<13&&(EnabledModuleMask&(1<<k))!=0&&(TestModule<0||TestModule==k)&&(k!=12||EnableNasdaq);}
int holdMins[13]={7200,60,480,180,720,1440,180,360,180,120,180,180,180};
string moduleNames[13]={"Sniper","Impulse","ORB","Predator","S2","Long reversal","Shock retest","Daily wick","Impulse reclaim","ML","H1 failed sweep","Double fake","NAS NY08"};
string Key(ulong ticket,string field){return root+"."+IntegerToString((long)ticket)+"."+field;}
bool SaveGV(string key,double val){return GlobalVariableSet(key,val)!=0;}
bool ReadGV(string key,double &val){return GlobalVariableGet(key,val);}
void Latch(string why)
{
   if(!halted){Print("SNOW5 ENTRY LOCK: ",why);entryLocks++;AuditEvent(TimeCurrent(),-1,0,"LOCK",why);}
   halted=true;
   if(!SaveGV(root+".halt",1))Print("Could not persist entry lock; stop EA and inspect account.");
}
bool Demo()
{
   return MQLInfoInteger(MQL_TESTER)!=0;
}
bool CanAct()
{
   return EnableTesterOrders&&allowed&&Demo()&&owned;
}
bool GetQuote(string s,MqlTick &q)
{
   if(!SymbolInfoTick(s,q)||q.bid<=0||q.ask<q.bid||q.time<=0)return false;
   datetime now=TimeCurrent();return now>=q.time&&now-q.time<=15;
}
bool IsOurs()
{
   long m=PositionGetInteger(POSITION_MAGIC);
   if(m<(long)MagicBase||m>(long)MagicBase+12)return false;
   return PositionGetString(POSITION_SYMBOL)==(m==(long)MagicBase+12?NasdaqSymbol:GoldSymbol);
}
double Fee(string s){return s==GoldSymbol?GoldRoundTripEURPerLot:NasdaqRoundTripEURPerLot;}
double TickSize(string s){return SymbolInfoDouble(s,SYMBOL_TRADE_TICK_SIZE);}
double RoundPrice(string s,double p,int dir)
{
   double tick=TickSize(s);if(tick<=0)return 0;
   double v=dir>0?MathCeil(p/tick-1e-8):MathFloor(p/tick+1e-8);
   return NormalizeDouble(v*tick,(int)SymbolInfoInteger(s,SYMBOL_DIGITS));
}
bool StopValid(string s,int d,double sl,double tp,MqlTick &q,bool change)
{
   double point=SymbolInfoDouble(s,SYMBOL_POINT);
   double ticks=TickSize(s);
   long n=SymbolInfoInteger(s,SYMBOL_TRADE_STOPS_LEVEL);
   if(change)n=(long)MathMax(n,SymbolInfoInteger(s,SYMBOL_TRADE_FREEZE_LEVEL));
   double minDist=MathMax(ticks,n*point);
   if(point<=0||ticks<=0||sl<=0||tp<=0)return false;
   return d>0?(q.bid-sl>=minDist&&tp-q.bid>=minDist):(sl-q.ask>=minDist&&q.ask-tp>=minDist);
}
double StopRisk(string s,int d,double lots,double entry,double sl)
{
   double slippage=SlippagePoints*SymbolInfoDouble(s,SYMBOL_POINT),p=0;
   ENUM_ORDER_TYPE type=d>0?ORDER_TYPE_BUY:ORDER_TYPE_SELL;
   if(!OrderCalcProfit(type,s,lots,entry+d*slippage,sl-d*slippage,p))return DBL_MAX;
   return 1.10*(MathMax(0,-p)+lots*Fee(s));
}
double Notional(string s,double lots,double price)
{
   MqlTick fx;
   if(!SymbolInfoTick(EurUsdSymbol,fx)||fx.bid<=0||fx.ask<fx.bid||fx.time<=0||fx.time>TimeCurrent()||TimeCurrent()-fx.time>FxMaxAgeSeconds||SymbolInfoString(s,SYMBOL_CURRENCY_PROFIT)!="USD")return DBL_MAX;
   long mode=SymbolInfoInteger(s,SYMBOL_TRADE_CALC_MODE);
   if(mode!=SYMBOL_CALC_MODE_CFD&&mode!=SYMBOL_CALC_MODE_CFDLEVERAGE&&mode!=SYMBOL_CALC_MODE_CFDINDEX&&mode!=SYMBOL_CALC_MODE_FOREX&&mode!=SYMBOL_CALC_MODE_FOREX_NO_LEVERAGE)return DBL_MAX;
   double c=SymbolInfoDouble(s,SYMBOL_TRADE_CONTRACT_SIZE);
   if(c<=0||lots<=0||price<=0)return DBL_MAX;
   return lots*c*price/fx.bid;
}
bool Exposure(double &risk,double &nom,int &count)
{
   risk=0;nom=0;count=0;
   // This EA is for an exclusive demo account. Never manage foreign orders.
   if(OrdersTotal()!=0)return false;
   for(int i=PositionsTotal()-1;i>=0;i--)
   {
      ulong ticket=PositionGetTicket(i);if(ticket==0||!IsOurs())return false;
      string sym=PositionGetString(POSITION_SYMBOL);
      int d=PositionGetInteger(POSITION_TYPE)==POSITION_TYPE_BUY?1:-1;
      double sl=PositionGetDouble(POSITION_SL),tp=PositionGetDouble(POSITION_TP);
      double v=PositionGetDouble(POSITION_VOLUME),ep=PositionGetDouble(POSITION_PRICE_OPEN);
      MqlTick q;double initial,oldMfe;
      if(sl<=0||tp<=0||!GetQuote(sym,q)||!ReadGV(Key(ticket,"r"),initial)||initial<=0||!ReadGV(Key(ticket,"m"),oldMfe))return false;
      double at=StopRisk(sym,d,v,d>0?q.bid:q.ask,sl),planned=StopRisk(sym,d,v,ep,sl);
      double nn=Notional(sym,v,q.ask);
      if(at==DBL_MAX||planned==DBL_MAX||nn==DBL_MAX)return false;
      risk+=MathMax(at,planned);nom+=nn;count++;
   }
   return MathIsValidNumber(risk)&&MathIsValidNumber(nom);
}
void CheckDD()
{
   double eq=AccountInfoDouble(ACCOUNT_EQUITY);
   if(eq<=0){Latch("Non-positive equity");return;}
   if(eq>peak)
   {
      peak=eq; // Tester-only: no disk write for every tick high; peak remains in memory.
   }
   if(peak>0 && eq<=.8*peak)Latch("20% equity drawdown");
}
bool Success(uint ret){return ret==TRADE_RETCODE_DONE||ret==TRADE_RETCODE_DONE_PARTIAL;}
int DailyWickCount(datetime now)
{
   if(!HistorySelect(SnowDay(now),now))return 999;
   int count=0;
   for(int i=0;i<HistoryDealsTotal();i++)
   {
      ulong tk=HistoryDealGetTicket(i);
      if(tk>0&&HistoryDealGetInteger(tk,DEAL_MAGIC)==(long)MagicBase+7&&HistoryDealGetInteger(tk,DEAL_ENTRY)==DEAL_ENTRY_IN)count++;
   }
   return count;
}
// Phase 77 allocation, with broker risk and margin limits applied at entry.
double VolatilityMultiplier(int k,datetime t)
{
   const int count=50;
   const bool nasdaq=k==12;
   if(nasdaq ? !na5.Fresh(t) : !g15.Fresh(t))return 0.5;
   double history[50];
   for(int i=0;i<count;i++)history[i]=nasdaq?na5.atr[i+1]:g15.atr[i+1];
   ArraySort(history);
   const double median=(history[24]+history[25])/2;
   const double current=nasdaq?na5.atr[0]:g15.atr[0];
   if(median<=0||current<=0)return 0.5;
   return MathMax(0.5,MathMin(1.0,median/current));
}
double RiskFrac(int k,int d,datetime t,double friction)
{
   double dd=MathMax(0,1-AccountInfoDouble(ACCOUNT_EQUITY)/MathMax(peak,1));
   double b=.02;
   if(k==12)b=d>0?.005:.01;
   else if(k==1&&d<0)b=.01;
   else if(k>=3&&k<=11)
   {
      // Phase 63 allocation follows the base adjustment in the research engine.
      b=dd<.05?.015:(dd<.075?.0125:(dd<.12?.01:.0075));
      if(RestoreAllocation)
      {
         if(k!=7&&dd<.05&&friction<=.05)b=.02;
         if(ContextDiscount&&g15.Fresh(t)&&g60.Fresh(t)&&ContextGrade(d)==-2)b*=.5;
      }
      else if(k==7)b=MathMin(.01,b);
      if(k==7)
      {
         int h=SnowHour(t);
         if(RestoreAllocation&&d>0&&h>=8&&h<19)b*=.5;
         if(d>0?(h>=8&&h<17):((h>=8&&h<13)||h>=17))b*=.5;
      }
   }
   if(!RestoreAllocation&&k==1&&d<0)b*=.5;
   const double volatility = AdaptiveRisk ? VolatilityMultiplier(k,t) : 1.0;
   const double evidence=AdaptiveEntryEvidence?EntryEvidenceMultiplier(k):1.0;
   // Linear reduction from 5% to 15% drawdown, with a 25% floor.
   // The existing 20% hard entry lock remains unchanged.
   double taper=DrawdownTaper?MathMax(.25,1.0-7.5*MathMax(0.0,dd-.05)):1.0;
   return b*RiskScale*volatility*evidence*taper*(ResearchSideEvidence?SideMultiplier(k,d):1.0);
}
bool ExistingConflict(string sym,int module,int d)
{
   for(int i=PositionsTotal()-1;i>=0;i--)
   {
      if(PositionGetTicket(i)==0||!IsOurs())return true;
      if(PositionGetInteger(POSITION_MAGIC)==(long)MagicBase+module)return true;
      if(PositionGetString(POSITION_SYMBOL)==sym&&
         (PositionGetInteger(POSITION_TYPE)==POSITION_TYPE_BUY?1:-1)!=d)return true;
   }
   return false;
}
// Tester-only diagnostic. Keep pending tickets across minutes until confirmed flat.
ulong pendingClose[3]={0,0,0};
bool Waiting(ulong id)
{
   for(int i=0;i<3;i++)if(pendingClose[i]==id)return true;
   return false;
}
bool AnyPending()
{
   bool busy=false;
   for(int i=0;i<3;i++)if(pendingClose[i]!=0)
   {
      if(PositionSelectByTicket(pendingClose[i]))busy=true;
      else pendingClose[i]=0;
   }
   return busy;
}
// Reconstructed rule: a qualified core setup may displace conflicting
// K9-K11 positions. Never remove stops or bypass the subsequent sizing limits.
bool ResolvePriority(string sym,int k,int d,datetime t)
{
   if(!UsePriority||ExitPolicy!=0||(k>=9&&k<=11))return true;
   ulong ids[3];int n=0;
   for(int i=PositionsTotal()-1;i>=0;i--)
   {
      ulong id=PositionGetTicket(i);if(id==0||!IsOurs())return false;
      int old=(int)(PositionGetInteger(POSITION_MAGIC)-(long)MagicBase);
      bool opposite=PositionGetString(POSITION_SYMBOL)==sym&&
        (PositionGetInteger(POSITION_TYPE)==POSITION_TYPE_BUY?1:-1)!=d;
      if(old==k)return true;
      if(old>=9&&old<=11)
      {
         if(opposite&&n<3)ids[n++]=id;
      }
      else if(opposite)return true;
   }
   for(int j=0;j<n;j++)
   {
      if(!PositionSelectByTicket(ids[j]))return false;
      long magic=PositionGetInteger(POSITION_MAGIC);
      trade.SetExpertMagicNumber((ulong)magic);trade.SetTypeFillingBySymbol(sym);
      bool ok=trade.PositionClose(ids[j],(ulong)SlippagePoints);
      uint ret=trade.ResultRetcode();
      if(!ok||ret!=TRADE_RETCODE_DONE||PositionSelectByTicket(ids[j]))
      {
         if(ret!=TRADE_RETCODE_MARKET_CLOSED)Latch("Priority close failed "+IntegerToString(ret));
         return false;
      }
      AuditEvent(t,(int)(magic-(long)MagicBase),-d,"PRIORITY_EXIT",IntegerToString(k));
   }
   return true;
}
// Compare simultaneous signals using only completed shadow pairs.
double RankScore(int k,int d)
{
   if(k<0||k>=12||d==0)return 0;
   int side=d>0?0:1,n=sideCount[k][side];
   if(n<8)return 0;
   return (sideSum[k][side]+sideDelta[k][side])/(2.0*(n+16.0));
}
bool ReverseSignal(int k,int d)
{
   if(k<0||k>=12||d==0)return false;
   int side=d>0?0:1,n=sideCount[k][side];
   if(n<32)return false;
   double signal=sideSum[k][side],delta=sideDelta[k][side];
   return signal<0&&delta<-.15*n&&(signal-2*delta)>0;
}
double OverlapMultiplier(string sym,int d)
{
   int n=0;
   for(int i=PositionsTotal()-1;i>=0;i--)
   {
      if(PositionGetTicket(i)==0||!IsOurs())continue;
      if(PositionGetString(POSITION_SYMBOL)==sym&&
         (PositionGetInteger(POSITION_TYPE)==POSITION_TYPE_BUY?1:-1)==d)n++;
   }
   return n>=2?.5:(n==1?.65:1.0);
}
void Enter(SnowSignal &s,datetime t)
{
   int k=s.k,native=s.d,d=s.d;
   if(ResearchReverse&&ReverseSignal(k,native))d=-native;
   if(d==0||!ModuleOn(k))return;
   AuditEvent(t,k,d,"SIGNAL","native",0,s.stop,0,0,0,0);
   if(LogSignals)PrintFormat("SNOW5 signal %s %s %s sl=%.5f dist=%.5f rr=%.2f",TimeToString(t,TIME_DATE|TIME_MINUTES),moduleNames[k],d>0?"BUY":"SELL",s.stop,s.dist,s.rr);
   string sym=k==12?NasdaqSymbol:GoldSymbol;
   MqlTick q;if(!GetQuote(sym,q)||q.time<t||q.time>t+15){Skip(t,k,d,"QUOTE");return;}
   double spread=q.ask-q.bid;
   if(spread>(k==12?MaxNasdaqSpread:MaxGoldSpread)){Skip(t,k,d,"SPREAD");return;}
   double entry=d>0?q.ask:q.bid,signalEntry=native>0?q.ask:q.bid;
   double rawSL=s.dist>0?signalEntry-native*s.dist:s.stop;
   if(k==0||k==4)rawSL-=native*spread/2;
   if(((k>=8&&k<=11)||k==6)&&native<0)rawSL+=spread;
   if(d!=native)
   {
      double distanceNative=native*(signalEntry-rawSL);
      if(distanceNative<=0){Skip(t,k,d,"REVERSE_DISTANCE");return;}
      rawSL=entry-d*distanceNative;
      AuditEvent(t,k,d,"RESEARCH_REVERSED","native="+IntegerToString(native));
   }
   double sl=RoundPrice(sym,rawSL,-d);
   double distance=d*(entry-sl);
   if(distance<=0||sl<=0){Skip(t,k,d,"DISTANCE");return;}
   double slip=SlippagePoints*SymbolInfoDouble(sym,SYMBOL_POINT),worst=entry+d*slip;
   double rr=s.rr;
   if(k==7||k==8||k==9){int c=ContextGrade(d);if(c==2)rr*=1.25;else if(c<0&&k!=7)rr*=.75;}
   double tp=RoundPrice(sym,entry+d*distance*rr,d);
   if(!StopValid(sym,d,sl,tp,q,false)){Skip(t,k,d,"BROKER_STOPS");return;}
   double unit=StopRisk(sym,d,1,entry,sl),entryPnl=0;
   ENUM_ORDER_TYPE type=d>0?ORDER_TYPE_BUY:ORDER_TYPE_SELL;
   if(unit<=0||unit==DBL_MAX||!OrderCalcProfit(type,sym,1,worst,d>0?q.bid:q.ask,entryPnl))
   {Skip(t,k,d,"PROFIT_CALC");return;}
   double entryCost=MathMax(0,-entryPnl)+Fee(sym),friction=(spread+2*slip)/distance+Fee(sym)/unit;
   double costLimit=k==7?.05:.10;
   // Optional separately registered hypothesis: restore original K7 asymmetric gate.
   // Core modules remain guarded in R1; no blanket relaxation.
   if(ResearchCostGate&&k==7&&(!RestoreAllocation||d<0))costLimit=.07;
   if(friction>costLimit||distance<2*(spread+2*slip))
   {AuditEvent(t,k,d,"SKIP_FRICTION","cost gate",entry,sl,tp,0,friction,0);return;}
   // Closed bars only. Do not change unrelated modules, leverage or exposure caps.
   if(k==7&&WickTrendGuard)
   {
      if(!g15.Fresh(t)||!g60.Fresh(t)){Skip(t,k,d,"WICK_DATA");return;}
      if(ContextGrade(d)==-2)
      {
         if(d>0)wickBlockedLong++;else wickBlockedShort++;
         AuditEvent(t,k,d,"SKIP_WICK_TREND","M15 and H1 opposed",entry,sl,tp,0,friction,0);
         return;
      }
   }
   if(AdaptiveRegimeFilter&&k!=12&&g15.Fresh(t)&&g60.Fresh(t))
   {
      double prior[];ArrayResize(prior,50);for(int j=0;j<50;j++)prior[j]=g15.atr[j+1];
      ArraySort(prior);double med=(prior[24]+prior[25])/2;
      if(med<=0){Skip(t,k,d,"REGIME_DATA");return;}
      double ratio=g15.atr[0]/med;
      int grade=ContextGrade(d);
      bool trendModule=(k==0||k==1||k==2||k==8);
      // Fixed hypothesis: trend continuation not against context, and no structural/reversal entry against
      // both trends during a volatility shock. Never choose by future PnL or in-sample rank.
      if((trendModule&&grade<0)||(!trendModule&&grade==-2&&ratio>1.75))
      {AuditEvent(t,k,d,"SKIP_REGIME","grade="+IntegerToString(grade)+" atr_ratio="+DoubleToString(ratio,4),entry,sl,tp,0,friction,0);return;}
   }
   AuditEvent(t,k,d,"ELIGIBLE","pre-portfolio",entry,sl,tp,0,friction,0);
   StartPair(t,k,native,distance,rr,holdMins[k],q);
   if(!CanAct()){Skip(t,k,d,"ORDERS_DISABLED");return;}
   if(halted){Skip(t,k,d,"DD_OR_LOCK");return;}
   if(AnyPending()){Skip(t,k,d,"PENDING_CLOSE");return;}
   if(k==7&&DailyWickCount(t)>=6){Skip(t,k,d,"CONFLICT_OR_DAILY_CAP");return;}
   if(!ResolvePriority(sym,k,d,t)){Skip(t,k,d,"PRIORITY_CLOSE");return;}
   if(ExistingConflict(sym,k,d)){Skip(t,k,d,"CONFLICT_OR_DAILY_CAP");return;}
   double risk,nom;int count;
   if(!Exposure(risk,nom,count)){Skip(t,k,d,"EXPOSURE","position, FX or metadata unavailable");return;}
   if(count>=3){Skip(t,k,d,"POSITION_CAP");return;}
   double eq=AccountInfoDouble(ACCOUNT_EQUITY),margin=AccountInfoDouble(ACCOUNT_MARGIN);
   if(eq<=0||margin<0){Skip(t,k,d,"EQUITY");return;}
   double unitNom=Notional(sym,1,MathMax(worst,q.ask)),unitMargin=0;
   if(unitNom<=0||unitNom==DBL_MAX||!OrderCalcMargin(type,sym,1,worst,unitMargin)||unitMargin<=0)
   {Skip(t,k,d,"MARGIN_OR_FX");return;}
   double frac=RiskFrac(k,d,t,friction);
   double originalFrac=frac;
   int sideIndex=d>0?0:1;
   double sideFactor=ResearchSideEvidence?SideMultiplier(k,d):1.0;
   // Recover part of the directional discount when one measurement of the shadow evidence is positive.
   if(AdaptiveRiskRecovery&&ResearchSideEvidence&&k<12&&sideFactor==.5&&
      sideCount[k][sideIndex]>=16&&eq>.95*peak&&
      (sideSum[k][sideIndex]>0||sideDelta[k][sideIndex]>0))
      frac*=1.5;
   double recoveredFrac=frac;
   if(ResearchOverlapDiscount)frac*=OverlapMultiplier(sym,d);
   if(k==0&&(distance<g60.atr[0]||distance>3*g60.atr[0]))frac*=.5;
   // All limits based on conservative equity immediately after estimated entry costs.
   double budget=frac*eq/(unit+frac*entryCost);
   double volumes[6]={};
   volumes[0]=budget;
   volumes[1]=(.02*eq-risk)/(unit+.02*entryCost);
   volumes[2]=(.5*eq-margin)/(unitMargin+.5*entryCost);
   volumes[3]=(7.5*eq-nom)/(unitNom+7.5*entryCost);
   volumes[4]=AccountInfoDouble(ACCOUNT_MARGIN_FREE)/(unitMargin+entryCost);
   volumes[5]=SymbolInfoDouble(sym,SYMBOL_VOLUME_MAX);
   double step=SymbolInfoDouble(sym,SYMBOL_VOLUME_STEP),minV=SymbolInfoDouble(sym,SYMBOL_VOLUME_MIN),maxV=volumes[5];
   int binding=0;
   for(int i=1;i<6;i++)if(volumes[i]<volumes[binding])binding=i;
   double v=volumes[binding];
   if(step<=0||minV<=0||maxV<minV||v<=0||!MathIsValidNumber(v)){Skip(t,k,d,"SIZE_ZERO_OR_SPEC");return;}
   double continuous=v;
   v=NormalizeDouble(MathFloor(MathMin(v,maxV)/step+1e-10)*step,8);
   AuditEvent(t,k,d,"RISK_SIZE",StringFormat("%d|%.8f|%.8f|%.8f|%.4f|%.8f|%.8f|%.8f",
              binding,originalFrac,recoveredFrac,frac,sideFactor,continuous,budget,unit),
              entry,sl,tp,v,friction,unit*v);
   if(v<minV||v>maxV){AuditEvent(t,k,d,"SKIP_MIN_LOT","rounded down",entry,sl,tp,v,friction,unit*v);return;}
   double after=eq-v*entryCost;
   if(after<=0||risk+v*unit>.02*after+1e-7||margin+v*unitMargin>.5*after+1e-7||nom+v*unitNom>7.5*after+1e-7){Skip(t,k,d,"PRE_CAP");return;}
   MqlTradeRequest req={};MqlTradeCheckResult chk={};MqlTradeResult res={};
   req.action=TRADE_ACTION_DEAL;req.symbol=sym;req.magic=MagicBase+k;req.volume=v;req.type=type;
   req.price=entry;req.sl=sl;req.tp=tp;req.deviation=(ulong)SlippagePoints;req.comment="SNOW5 RiskModerate K"+IntegerToString(k);
   long filling=SymbolInfoInteger(sym,SYMBOL_FILLING_MODE);
   if((filling&SYMBOL_FILLING_FOK)!=0)req.type_filling=ORDER_FILLING_FOK;
   else if((filling&SYMBOL_FILLING_IOC)!=0)req.type_filling=ORDER_FILLING_IOC;
   else {Skip(t,k,d,"FILL_MODE");return;} // No RETURN/queued order risk.
   if(!OrderCheck(req,chk)||(chk.retcode!=0&&chk.retcode!=TRADE_RETCODE_DONE))
   {Skip(t,k,d,"ORDER_CHECK",IntegerToString(chk.retcode)+" "+chk.comment);return;}
   if(chk.equity<=0||chk.margin>.5*chk.equity||risk+unit*v>.02*chk.equity||nom+unitNom*v>7.5*chk.equity){Skip(t,k,d,"CHECK_CAP");return;}
   // No repeat on failure or uncertain result; operator must reconcile before new entries.
   if(!CanAct())return;
   if(!OrderSend(req,res)||!Success(res.retcode))
   {Skip(t,k,d,"ORDER_SEND",IntegerToString(res.retcode)+" "+res.comment);Latch("OrderSend status "+IntegerToString(res.retcode)+" "+res.comment);return;}
   ulong ticket=0;
   for(int i=PositionsTotal()-1;i>=0;i--)
      if(PositionGetTicket(i)>0&&PositionGetInteger(POSITION_MAGIC)==(long)req.magic&&PositionGetString(POSITION_SYMBOL)==sym)
         {ticket=(ulong)PositionGetInteger(POSITION_TICKET);break;}
   if(ticket==0||!PositionSelectByTicket(ticket)){Latch("Fill not found; reconcile broker history");return;}
   double actualSL=PositionGetDouble(POSITION_SL),actualTP=PositionGetDouble(POSITION_TP),actualEP=PositionGetDouble(POSITION_PRICE_OPEN);
   double actualR=d*(actualEP-actualSL);
   AuditEvent(t,k,d,"FILL",IntegerToString(PositionGetInteger(POSITION_IDENTIFIER)),actualEP,actualSL,actualTP,PositionGetDouble(POSITION_VOLUME),friction,unit*v);
   if(actualSL<=0||actualTP<=0||actualR<=0)
   {
      Latch("Missing initial protective order; attempting close");
      trade.SetTypeFillingBySymbol(sym);trade.PositionClose(ticket,(ulong)SlippagePoints);
      Print("Emergency close result ",trade.ResultRetcode());return;
   }
   if(!SaveGV(Key(ticket,"r"),actualR)||!SaveGV(Key(ticket,"m"),0)||
      !SaveGV(Key(ticket,"cost"),friction)||!SaveGV(Key(ticket,"seen"),(double)t))
   {Latch("Could not persist fill metadata");return;}
   double pr,pn;int pc;
   bool verified=Exposure(pr,pn,pc);
   if(!verified||pr>.02*AccountInfoDouble(ACCOUNT_EQUITY)||pn>7.5*AccountInfoDouble(ACCOUNT_EQUITY)||
      AccountInfoDouble(ACCOUNT_MARGIN)>.5*AccountInfoDouble(ACCOUNT_EQUITY)||pc>3)
      {postFillBreaches++;AuditEvent(t,k,d,verified?"CAP_BREACH":"CAP_UNKNOWN","postfill");Latch("Post-fill exposure cannot be confirmed within limits");}
   if(res.retcode==TRADE_RETCODE_DONE_PARTIAL)Latch("Partial fill; verify and reconcile manually");
   PrintFormat("SNOW5 FILLED %s ticket=%I64u lots=%.4f SL=%.5f TP=%.5f planned risk=%.2f EUR",moduleNames[k],ticket,PositionGetDouble(POSITION_VOLUME),actualSL,actualTP,unit*v);
}
void Manage(datetime t)
{
   AnyPending();
   if(!CanAct())return;
   for(int i=PositionsTotal()-1;i>=0;i--)
   {
      ulong ticket=PositionGetTicket(i);if(ticket==0||!IsOurs())continue;
      int k=(int)(PositionGetInteger(POSITION_MAGIC)-(long)MagicBase);
      int d=PositionGetInteger(POSITION_TYPE)==POSITION_TYPE_BUY?1:-1;
      string sym=PositionGetString(POSITION_SYMBOL);MqlTick q;
      if(!GetQuote(sym,q))continue;
      double ep=PositionGetDouble(POSITION_PRICE_OPEN),sl=PositionGetDouble(POSITION_SL),tp=PositionGetDouble(POSITION_TP),r,mfe,seen;
      datetime opened=(datetime)PositionGetInteger(POSITION_TIME);
      if(!ReadGV(Key(ticket,"r"),r)||!ReadGV(Key(ticket,"m"),mfe)||!ReadGV(Key(ticket,"seen"),seen)||r<=0||sl<=0||tp<=0)
      {Latch("Position metadata/protective stop missing; inspect ticket "+IntegerToString((long)ticket));continue;}
      // Use all completely elapsed M1 bars since entry and last assessment, no forming bar.
      MqlRates bars[];ArraySetAsSeries(bars,false);
      bool mfeReady=true;
      datetime start=(datetime)MathMax(seen,((opened+59)/60)*60);
      if(start<=t-60)
      {
         int n=CopyRates(sym,PERIOD_M1,start,(datetime)(t-60),bars);
         if(n>0)
         {
            for(int j=0;j<n;j++)
            {
               double px=d>0?bars[j].high:bars[j].low+bars[j].spread*SymbolInfoDouble(sym,SYMBOL_POINT);
               mfe=MathMax(mfe,d*(px-ep)/r);
            }
            if(!SaveGV(Key(ticket,"m"),mfe)||!SaveGV(Key(ticket,"seen"),(double)t))Latch("Could not persist MFE");
         }
         else mfeReady=false;
      }
      double px=d>0?q.bid:q.ask,cur=d*(px-ep)/r,age=(double)(t-opened)/60.0;
      bool context=k!=12&&g15.Fresh(t)&&g60.Fresh(t)&&g1.Fresh(t);
      int ctx=context?ContextGrade(d):0;
      bool adverse=ExitPolicy==0&&mfeReady&&context&&mfe<.5&&cur<=-.5&&ctx<=-1&&
         ((k==11&&age>=30)||((k==0||k==4||k==5)&&age>=60));
      bool lateRule=UseStagnation?((k==10&&age>=135)||(k==7&&age>=270)):
                    (k==11&&age>=135);
      if(UseTrailing)lateRule=((k==11||k==10)&&age>=135)||(k==7&&age>=270);
      bool late=ExitPolicy==0&&mfeReady&&lateRule&&mfe<.5&&cur<=-.25;
      // Hypothesis evaluated only on elapsed time and observed excursion.
      bool stale=ResearchStaleExit&&ExitPolicy==0&&mfeReady&&mfe<.25&&cur<=-.35&&
         (((k==7||k==10)&&age>=90)||(k==11&&age>=60));
      MqlDateTime z;TimeToStruct(t,z);
      bool friday=UseFridayExit&&ExitPolicy==0&&k==5&&z.day_of_week==5&&z.hour>=22;
      int limit=holdMins[k];
      if(ExitPolicy==0&&(k==7||k==10)&&context&&ctx==2&&cur>=.5&&SnowDay(t)==SnowDay(opened)&&SnowHour(t)<21)limit+=60;
      trade.SetExpertMagicNumber(MagicBase+k);trade.SetTypeFillingBySymbol(sym);
      bool sessionEnd=UseTrailing&&ExitPolicy==0&&k>=3&&k!=5&&
         (SnowDay(t)!=SnowDay(opened)||z.hour*60+z.min>=(k==6?1350:1260));
      if(Waiting(ticket)||adverse||late||stale||friday||sessionEnd||age>=limit)
      {
         bool sent=trade.PositionClose(ticket,(ulong)SlippagePoints);
         uint ret=trade.ResultRetcode();
         if(ret==TRADE_RETCODE_MARKET_CLOSED)
         {
            if(!Waiting(ticket))
            {
               for(int j=0;j<3;j++)if(pendingClose[j]==0){pendingClose[j]=ticket;break;}
               if(!Waiting(ticket))Latch("Pending close capacity");
               AuditEvent(t,k,d,"CLOSE_DEFERRED",IntegerToString((long)ticket),ep,sl,tp);
            }
         }
         else if(!sent||ret!=TRADE_RETCODE_DONE)Latch("Close failed "+IntegerToString(ret));
         else if(Waiting(ticket))AuditEvent(t,k,d,"CLOSE_RETRIED",IntegerToString((long)ticket),ep,sl,tp);
         else AuditEvent(t,k,d,"CLOSE_REQUEST_DONE",friday?"friday":(adverse?"adverse":((late||stale)?"stagnation":"timeout")),ep,sl,tp);
         continue;
      }
      if(ExitPolicy==1)continue;
      double desired=sl;
      double entryFriction=0;
      if(UseTrailing&&!ReadGV(Key(ticket,"cost"),entryFriction))
      {Latch("Entry cost unavailable");continue;}
      const bool lockQuarter=(k==7)||(UseTrailing&&k==10&&d<0);
      const double trigger=UseTrailing&&(k==10||entryFriction>.055)?1.0:.75;
      if(lockQuarter&&mfe>=trigger)
      {
         double candidate=ep+d*.25*r;
         if(d*(candidate-desired)>0)desired=candidate;
      }
      if(UseTrailing&&(k==7||k==10||k==11)&&cur>=1.25&&mfe>=1.25)
      {
         double cashR=0;
         if(OrderCalcProfit(d>0?ORDER_TYPE_BUY:ORDER_TYPE_SELL,sym,1,ep,ep+d*r,cashR)&&cashR>0)
         {
            double costPrice=Fee(sym)*r/cashR+SlippagePoints*SymbolInfoDouble(sym,SYMBOL_POINT);
            double protectedStop=ep+d*(.1*r+costPrice);
            if(d*(protectedStop-desired)>0)desired=protectedStop;
         }
      }
      if(ResearchRunnerTrail&&(k==7||k==10||k==11)&&mfeReady&&mfe>=1.5)
      {
         // Trail one initial risk unit behind the completed-bar excursion.
         double candidate=ep+d*(mfe-1.0)*r;
         if(d*(candidate-desired)>0)desired=candidate;
      }
      desired=RoundPrice(sym,desired,-d);
      if(d*(desired-sl)>TickSize(sym)*.5&&StopValid(sym,d,desired,tp,q,true))
      {
         if(!trade.PositionModify(ticket,desired,tp)||!Success(trade.ResultRetcode()))
            Print("SNOW5 stop modification rejected ",ticket," retcode=",trade.ResultRetcode());
         else AuditEvent(t,k,d,"STOP_TIGHTENED",IntegerToString((long)ticket),ep,desired,tp);
      }
   }
}
bool UpdateGold()
{
   bool ok1=g1.Update(GoldSymbol,PERIOD_M1),ok5=g5.Update(GoldSymbol,PERIOD_M5);
   bool ok15=g15.Update(GoldSymbol,PERIOD_M15),ok30=g30.Update(GoldSymbol,PERIOD_M30);
   bool ok60=g60.Update(GoldSymbol,PERIOD_H1),ok240=g240.Update(GoldSymbol,PERIOD_H4);
   gd1.Update(GoldSymbol,PERIOD_D1,2);
   return ok1&&ok5&&ok15&&ok30&&ok60&&ok240;
}
bool UpdateNas()
{
   bool ok1=na1.Update(NasdaqSymbol,PERIOD_M1),ok5=na5.Update(NasdaqSymbol,PERIOD_M5);
   bool ok60=na60.Update(NasdaqSymbol,PERIOD_H1),ok240=na240.Update(NasdaqSymbol,PERIOD_H4);
   return ok1&&ok5&&ok60&&ok240;
}
int OnInit()
{
   tester=MQLInfoInteger(MQL_TESTER)!=0;
   if(!Demo()||MQLInfoInteger(MQL_OPTIMIZATION)){Print("RiskModerate runs ONLY in individual Strategy Tester passes, no account trading or optimization.");return INIT_FAILED;}
   if((AdaptiveEntryEvidence||ResearchSideEvidence||ResearchRank||ResearchReverse)&&!CompareCoinFlip)return INIT_PARAMETERS_INCORRECT;
   if(TestModule< -1||TestModule>12||ExitPolicy<0||ExitPolicy>1||FxMaxAgeSeconds<15||FxMaxAgeSeconds>300||!CleanTag(AuditTag))return INIT_PARAMETERS_INCORRECT;
   if(AccountInfoString(ACCOUNT_CURRENCY)!="EUR"||AccountInfoInteger(ACCOUNT_MARGIN_MODE)!=ACCOUNT_MARGIN_MODE_RETAIL_HEDGING)
   {Print("SNOW5 RiskModerate requires EUR hedging account.");return INIT_FAILED;}
   if(RiskScale<=0||RiskScale>1||GoldRoundTripEURPerLot<0||NasdaqRoundTripEURPerLot<0||SlippagePoints<0||
      MaxGoldSpread<=0||MaxNasdaqSpread<=0||BrokerUTCOffset< -12||BrokerUTCOffset>14||
      VWAPResetBrokerHour<0||VWAPResetBrokerHour>23||NY08BrokerHour<0||NY08BrokerHour>23||
      GoldSymbol==NasdaqSymbol||GoldSymbol==EurUsdSymbol||NasdaqSymbol==EurUsdSymbol||MagicBase==0||MagicBase>2000000000)
      return INIT_PARAMETERS_INCORRECT;
   if(TestModule>=0&&!ModuleOn(TestModule))return INIT_PARAMETERS_INCORRECT;
   needGold=TestModule!=12;needNas=ModuleOn(12);needEUR=ModuleOn(0)||ModuleOn(2);needNasFilter=ModuleOn(1);
   if(!SymbolSelect(GoldSymbol,true)||!SymbolSelect(EurUsdSymbol,true)||((needNas||needNasFilter)&&!SymbolSelect(NasdaqSymbol,true))||_Symbol!=(TestModule==12?NasdaqSymbol:GoldSymbol))
   {Print("Tester symbol must match GoldSymbol (K12 alone: NasdaqSymbol); configure exact broker names.");return INIT_FAILED;}
   if(SymbolInfoString(EurUsdSymbol,SYMBOL_CURRENCY_BASE)!="EUR"||SymbolInfoString(EurUsdSymbol,SYMBOL_CURRENCY_PROFIT)!="USD"||
      SymbolInfoString(GoldSymbol,SYMBOL_CURRENCY_PROFIT)!="USD"||(needNas&&SymbolInfoString(NasdaqSymbol,SYMBOL_CURRENCY_PROFIT)!="USD"))
   {Print("Unexpected contract currencies.");return INIT_FAILED;}
   root="S203RiskModerate."+IntegerToString(AccountInfoInteger(ACCOUNT_LOGIN))+"."+IntegerToString((long)MagicBase);
   if(tester)root+=".T";
   lease="S203RiskModerate.lease."+IntegerToString(AccountInfoInteger(ACCOUNT_LOGIN));
   if(tester)lease+=".T";
   if(!GlobalVariableCheck(lease))GlobalVariableTemp(lease);
   if(!GlobalVariableSetOnCondition(lease,1,0)){Print("Duplicate instance or stale lease; inspect first.");return INIT_FAILED;}
   owned=true;allowed=true;
   if(!AuditInit(AuditTag)){Print("Cannot create unique audit files; choose unused AuditTag and local tester.");return INIT_FAILED;}
   AuditEvent(TimeCurrent(),-1,0,"RUN","gold="+GoldSymbol+" nas="+NasdaqSymbol+" fx="+EurUsdSymbol+" build="+IntegerToString(TerminalInfoInteger(TERMINAL_BUILD)));
   if(tester){GlobalVariableDel(root+".peak");GlobalVariableDel(root+".halt");}
   double saved=0;
   halted=ReadGV(root+".halt",saved)&&saved>0;
   peak=AccountInfoDouble(ACCOUNT_EQUITY);
   CheckDD();
   // Start after current bar, never replay historical entries on attachment.
   lastMinute=TimeCurrent()-TimeCurrent()%60;
   lastGold=lastNas=lastManagement=lastMinute;
   if(needGold)UpdateGold();if(needNas)UpdateNas();
   if(needEUR)eu5.Update(EurUsdSymbol,PERIOD_M5);
   if(needNasFilter&&!needNas)na5.Update(NasdaqSymbol,PERIOD_M5);
   Print("SNOW5 RiskModerate TESTER ONLY tag=",AuditTag," module=",TestModule," simulated orders=",EnableTesterOrders," halted=",halted);
   return INIT_SUCCEEDED;
}
double OnTester()
{
   if(auditReady)
   {
      for(int i=0;i<ArraySize(pairTrials);i++)if(pairTrials[i].active)WritePair(i,true);
      AuditDeals(MagicBase);
      Metric("wick_guard",-1,WickTrendGuard);
      Metric("wick_blocked_long",-1,wickBlockedLong);
      Metric("wick_blocked_short",-1,wickBlockedShort);
      Metric("used_tick_spread",-1,usedTickSpread);Metric("missing_tick_spread",-1,missingTickSpread);
      Metric("ml_scored",-1,scored9);Metric("ml_passed",-1,passed9);
      Metric("ny_clock",-1,UseNewYorkClock);Metric("priority",-1,UsePriority);
      Metric("stagnation",-1,UseStagnation);Metric("trailing",-1,UseTrailing);
      Metric("friday",-1,UseFridayExit);Metric("tick_spread",-1,UseTickSpread);
      Metric("test_module",-1,TestModule);Metric("module_mask",-1,EnabledModuleMask);
      Metric("restore_allocation",-1,RestoreAllocation?1:0);
      Metric("context_discount",-1,ContextDiscount?1:0);
      Metric("adaptive_entry_evidence",-1,AdaptiveEntryEvidence?1:0);
      Metric("adaptive_risk",-1,AdaptiveRisk?1:0);Metric("adaptive_regime_filter",-1,AdaptiveRegimeFilter?1:0);Metric("exit_policy",-1,ExitPolicy);Metric("risk_scale",-1,RiskScale);
      Metric("drawdown_taper",-1,DrawdownTaper?1:0);
      Metric("research_cost_gate",-1,ResearchCostGate?1:0);Metric("compare_coin_flip",-1,CompareCoinFlip?1:0);
      Metric("enable_tester_orders",-1,EnableTesterOrders?1:0);
      Metric("minutes_observed",-1,minuteCount);Metric("minutes_late_first_tick",-1,missedWindows);
      Metric("gold_processed",-1,goldDoneCount);Metric("nas_processed",-1,nasDoneCount);
      Metric("gold_unprocessed",-1,missGold);Metric("nas_unprocessed",-1,missNas);
      Metric("gold_wait_ticks",-1,waitGoldTicks);Metric("nas_wait_ticks",-1,waitNasTicks);
      Metric("intermarket_missing_minutes",-1,missingCross);
      Metric("entry_locks",-1,entryLocks);Metric("postfill_unknown_or_breach",-1,postFillBreaches);
      Metric("profit",-1,TesterStatistics(STAT_PROFIT));
      Metric("profit_factor",-1,TesterStatistics(STAT_PROFIT_FACTOR));
      Metric("equity_dd_pct",-1,TesterStatistics(STAT_EQUITY_DDREL_PERCENT));
      Metric("total_trades",-1,TesterStatistics(STAT_TRADES));
      Metric("initial_deposit",-1,TesterStatistics(STAT_INITIAL_DEPOSIT));
      Metric("first_observed_epoch",-1,(double)firstObserved);Metric("last_observed_epoch",-1,(double)lastObserved);
      Metric("slippage_points",-1,SlippagePoints);Metric("gold_roundtrip_fee",-1,GoldRoundTripEURPerLot);
      Metric("nas_roundtrip_fee",-1,NasdaqRoundTripEURPerLot);Metric("fx_max_age",-1,FxMaxAgeSeconds);
      Metric("broker_utc_offset",-1,BrokerUTCOffset);Metric("vwap_reset_hour",-1,VWAPResetBrokerHour);
      Metric("ny08_broker_hour",-1,NY08BrokerHour);Metric("gold_max_spread",-1,MaxGoldSpread);
      Metric("nas_max_spread",-1,MaxNasdaqSpread);Metric("gold_point",-1,SymbolInfoDouble(GoldSymbol,SYMBOL_POINT));
      Metric("gold_contract_size",-1,SymbolInfoDouble(GoldSymbol,SYMBOL_TRADE_CONTRACT_SIZE));
      Metric("gold_min_lot",-1,SymbolInfoDouble(GoldSymbol,SYMBOL_VOLUME_MIN));
      Metric("leverage",-1,AccountInfoInteger(ACCOUNT_LEVERAGE));
      for(int k=0;k<13;k++)
      {
         Metric("signals",k,signals[k]);Metric("fills",k,filled[k]);Metric("rejects",k,rejects[k]);
         Metric("pairs_started",k,pairsStarted[k]);Metric("pairs_finished",k,pairsFinished[k]);Metric("pairs_censored",k,pairsCensored[k]);
      }
      FileFlush(eventFile);FileFlush(pairFile);FileFlush(summaryFile);FileFlush(dealFile);
      Print("SNOW5 RiskModerate audit: ",TerminalInfoString(TERMINAL_COMMONDATA_PATH),"\\Files\\",prefix,"*.csv");
   }
   return TesterStatistics(STAT_PROFIT);
}
void OnDeinit(const int reason)
{
   AuditClose();
   if(owned){GlobalVariableSetOnCondition(lease,0,1);owned=false;}
}
void OnTick()
{
   if(!Demo()||!allowed||!owned)return;
   StepPairs();
   CheckDD();
   datetime now=TimeCurrent(),t=now-now%60;
   if(firstObserved==0)firstObserved=now;lastObserved=now;
   if(UseTickSpread&&needGold)CaptureSpread(t);
   if(t>lastMinute)
   {
      if(minuteCount>0)
      {
         if(needGold&&lastGold!=lastMinute)missGold++;
         if(needNas&&lastNas!=lastMinute)missNas++;
      }
      lastMinute=t;minuteCount++;if(now-t>15)missedWindows++;
   }
   // Manage once per observed minute even when entry data is unavailable/late.
   bool gold=false,nas=false;
   if(needGold&&(lastGold<t||lastManagement<t))gold=UpdateGold();
   if(lastManagement<t)
   {
      lastManagement=t;Manage(t);
   }
   if(now-t>15)return;
   if(needGold&&lastGold<t)
   {
      if(!gold||!g1.Fresh(t)||!g5.Fresh(t)||!g15.Fresh(t)||!g30.Fresh(t)||!g60.Fresh(t)||!g240.Fresh(t)||g1.End(0)!=t)
      {waitGoldTicks++;}
      else
      {
         if(needEUR)eu5.Update(EurUsdSymbol,PERIOD_M5);
         if(needNasFilter)na5.Update(NasdaqSymbol,PERIOD_M5);
         bool missing=(needEUR&&!eu5.Fresh(t))||(needNasFilter&&!na5.Fresh(t));
         // Give cross-market series a short chance to sync, then allow unrelated modules.
         if(!(missing&&t%300==0&&now-t<5))
         {
            if(missing&&t%300==0)missingCross++;
            lastGold=t;goldDoneCount++;
            SnowSignal sig[13];for(int i=0;i<13;i++)sig[i].d=0;
            double spread=g1.r[0].spread*SymbolInfoDouble(GoldSymbol,SYMBOL_POINT);
            if(UseTickSpread&&spread<=0)
            {
               spread=previousSpread;
               if(spread>0)usedTickSpread++;else missingTickSpread++;
            }
            GoldSignals(t,BrokerUTCOffset,VWAPResetBrokerHour,spread,sig);
            if(!ResearchRank)
               {for(int k=0;k<12;k++)if(sig[k].d!=0)Enter(sig[k],t);}
            else
            {
               int order[12],n=0;
               for(int k=0;k<12;k++)if(sig[k].d!=0)
               {
                  int j=n;
                  while(j>0&&RankScore(k,sig[k].d)>RankScore(order[j-1],sig[order[j-1]].d))
                  {order[j]=order[j-1];j--;}
                  order[j]=k;n++;
               }
               for(int j=0;j<n;j++)Enter(sig[order[j]],t);
            }
         }
      }
   }
   if(needNas&&lastNas<t)
   {
      // Only the NAS module waits for NAS data. Gold modules never need NAS H1/H4.
      nas=UpdateNas();MqlTick q;
      if(nas&&na1.Fresh(t)&&na5.Fresh(t)&&na60.Fresh(t)&&na240.Fresh(t)&&GetQuote(NasdaqSymbol,q)&&q.time>=t)
      {
         lastNas=t;nasDoneCount++;
         SnowSignal sig;sig.d=0;NasdaqSignal(t,UseNewYorkClock?NewYorkHour(t):NY08BrokerHour,sig);if(sig.d!=0)Enter(sig,t);
      }
      else waitNasTicks++;
   }
}
