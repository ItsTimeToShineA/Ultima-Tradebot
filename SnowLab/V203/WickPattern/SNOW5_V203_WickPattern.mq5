#property strict
#property version "1.03"
#property description "SNOW5 R1 TESTER ONLY - module diagnostics and paired direction control"
#include <Trade/Trade.mqh>
#define K9_STUDY
input int K9Mode=0; // 0 original, 1 wider, 2 weighted, 3 confirmed near misses, 4 wider longs
long k9Added=0,k9Removed=0,k9Compared=0;
#include "SNOW5_Signals.mqh"

input string GoldSymbol="GOLD.pro";
input int GateModules=3; // bit 0 K7, bit 1 K10, bit 2 session, bit 3 slot, bit 4 spread, bit 5 second entry, bit 6 H1 freshness
// Additional flags: 128 reference levels, 256 K7 long extension filter,
 // 512 track actual exit-side ticks, including the entry minute.
long rankChanges=0,k9Locks=0; // 1024: order concurrent signals and protect K9
// 2048: signal reference for management only. 4096: completed-minute clock.
// 8192: wait for a tradable spread. 16384: single remaining execution on open trades.
long waitedWindows=0,spreadRecovered=0,windowTimeout=0,openRiskChecks=0;
int fundedMonth=0,topUps=0;
long stepLocks=0,fadeLocks=0;
long extendedTargets=0;
long turnLocks=0;
long longLocks=0,swingLocks=0,halfLocks=0;
long momentumSkips=0,daySkips=0,fastLocks=0;
long counterTrendSkips=0,waitK10=0,waitK7=0;
long earlySignals=0; // 32768: additional M5 modules after session gaps
long anchorCount=0,clockCount=0;
long extensionSkips=0,quoteMinutes=0,quoteGaps=0;
long slotRejected=0,sessionSignals=0,gateSamples=0,gateFallbacks=0;
// Reconstruct the minimum spread from the preceding completed minute.
double SignalSpread(datetime t,double current)
{
   gateSamples++;
   MqlTick quotes[];
   ulong end=(ulong)t*1000;
   int count=CopyTicksRange(GoldSymbol,quotes,COPY_TICKS_ALL,end-60000,end-1);
   double best=DBL_MAX;
   for(int i=0;i<count;i++)
      if(quotes[i].bid>0&&quotes[i].ask>quotes[i].bid)
         best=MathMin(best,quotes[i].ask-quotes[i].bid);
   if(best==DBL_MAX){gateFallbacks++;return current;}
   return MathMax(best,SymbolInfoDouble(GoldSymbol,SYMBOL_POINT));
}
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
input int NY08BrokerHour=14;
input ulong MagicBase=20377000;
input uint EnabledModuleMask=8191; // bits 0..12, all permitted by default
input bool LogSignals=false;
input int TestModule=-1; // -1 portfolio; 0..12 single module
input bool CompareCoinFlip=true; // Gold paired signal/anti-signal shadow test
input int ExitPolicy=0; // 0 R0 management; 1 initial SL/TP plus timeout
input bool AdaptiveRisk=false; // predeclared past-only volatility and trend discount
input bool AdaptiveRegimeFilter=false; // independent hypothesis; default disabled
input bool ResearchCostGate=false; // separate test hypothesis, default R0 thresholds
input int FxMaxAgeSeconds=120;
input string AuditTag="R1_run01"; // unique for every run
#include "SNOW5_Validation.mqh"

CTrade trade;
string root,lease;
ulong pendingClose[13];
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
// A filled trade no longer faces entry slippage. Keep the full fee
// buffer and 10% reserve, with one execution buffer on the closing side.
double OpenRisk(string sym,int d,double volume,double quote,double stop)
{
   double value=0;
   double slip=SlippagePoints*SymbolInfoDouble(sym,SYMBOL_POINT);
   double distance=MathMax(0,d*(quote-stop))+slip;
   if(!OrderCalcProfit(d>0?ORDER_TYPE_BUY:ORDER_TYPE_SELL,sym,volume,quote,quote-d*distance,value))return DBL_MAX;
   openRiskChecks++;
   return 1.10*(MathMax(0,-value)+volume*Fee(sym));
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
      double mark=d>0?q.bid:q.ask;
      double at=(GateModules&16384)!=0?OpenRisk(sym,d,v,mark,sl):StopRisk(sym,d,v,mark,sl);
      double planned=StopRisk(sym,d,v,ep,sl);
      double nn=Notional(sym,v,q.ask);
      if(at==DBL_MAX||planned==DBL_MAX||nn==DBL_MAX)return false;
      // Mark-to-stop as in C++ exposure(). Include fees and the MT5 slip buffer.
      risk+=at;nom+=nn;count++;
   }
   return MathIsValidNumber(risk)&&MathIsValidNumber(nom);
}
input bool RebuildMode=false;
datetime brakeSince=0;
long rebuildTrades=0;
input bool DepthOnly=false;
input bool SelectiveBrake=false;
input bool RecoveryBrake=false; // tester only
double paidCapital=0,closedHigh=0;
datetime highTime=0;
bool braking=false;
long brakeStarts=0,brakedTrades=0;
bool RebuildReady()
{
   return tester && RebuildMode && braking && TimeCurrent()-brakeSince>=7*86400
          && AccountInfoDouble(ACCOUNT_EQUITY)>.90*paidCapital;
}
void UpdateBrake(double equity)
{
   double cash=AccountInfoDouble(ACCOUNT_BALANCE);
   if(highTime==0)
   {
      highTime=TimeCurrent();
      paidCapital=closedHigh=cash;
   }
   if(cash>closedHigh){closedHigh=cash;highTime=TimeCurrent();}
   bool prolonged=TimeCurrent()-highTime>=28*86400 && cash<=.94*closedHigh;
   if(SelectiveBrake)prolonged=TimeCurrent()-highTime>=21*86400 && cash<=.90*closedHigh;
   if(DepthOnly)prolonged=false;
   bool deep=equity<=.86*peak;
   bool loss=cash<=(SelectiveBrake ? .94 : .97)*paidCapital;
   if(!braking && (loss || prolonged || deep))
   {
      braking=true;brakeStarts++;brakeSince=TimeCurrent();
      AuditEvent(TimeCurrent(),-1,0,"BRAKE_ON",loss?"capital":(deep?"equity":"duration"));
   }
   else if(braking && cash>=paidCapital && cash>=.96*closedHigh && equity>=.90*peak)
   {
      braking=false;
      AuditEvent(TimeCurrent(),-1,0,"BRAKE_OFF","recovery");
   }
}
void CheckDD()
{
   double eq=AccountInfoDouble(ACCOUNT_EQUITY);
   if(eq<=0){Latch("Non-positive equity");return;}
   if(eq>peak)
   {
      peak=eq; // Tester-only: no disk write for every tick high; peak remains in memory.
   }
   if(RecoveryBrake && tester)UpdateBrake(eq);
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
// Record effective margin observed at sizing. Do not infer it from ACCOUNT_LEVERAGE.
double goldMarginTotal=0,goldMarginMin=DBL_MAX,goldMarginMax=0;
long goldMarginSamples=0,goldMarginBinding=0;
double RiskFrac(int k,int d,datetime t,double friction)
{
   double dd=1-AccountInfoDouble(ACCOUNT_EQUITY)/MathMax(peak,1),b=.02;
   if(k==12)b=d>0?.005:.01;
   else if(k==1&&d<0)b=.01;
   else if(k>=3)
   {
      b=dd<.05?.015:(dd<.075?.0125:(dd<.12?.01:.0075));
      if(dd<.05&&k!=7&&friction<=.05)b=.02;
      int h=SnowHour(t);
      if(k==7&&(d>0?(h>=8&&h<17):((h>=8&&h<13)||h>=17)))b*=.5;
   }
   // Phase 65, variant 1: no general friction discount. Phase 77 case 203
   // halves the K7 long budget in a weak context, on top of session64.
   if(k==7&&d>0)
   {
      // Phase 77 configuration 14 uses lf=9 on K7 longs.
      int hour=SnowHour(t);
      if((GateModules&4)!=0 ? (hour>=8&&hour<19) : ContextGrade(d)<0)b*=.5;
   }
   if(AdaptiveRisk&&k!=12&&g15.Fresh(t)&&g60.Fresh(t))
   {
      double prior[];ArrayResize(prior,50);for(int j=0;j<50;j++)prior[j]=g15.atr[j+1];
      ArraySort(prior);double med=(prior[24]+prior[25])/2;
      if(med>0&&(g15.atr[0]/med>1.75||g15.atr[0]/med<.50))b*=.5;
      if(ContextGrade(d)<0)b*=.5;
   }
   return b*RiskScale*(braking ? .20 : 1.0);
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
// At most one second entry after a losing stop. Never use reference trades.
struct Campaign {ulong ticket,id; int side; double budget,available; datetime stopped;};
Campaign campaign[8];
double secondLimit=0;
long secondFills=0;
void Enter(SnowSignal &s,datetime t)
{
   int k=s.k,d=s.d;
   if(d==0||!ModuleOn(k))return;
   AuditEvent(t,k,d,"SIGNAL","native",0,s.stop,0,0,0,0);
   if(SelectiveBrake && braking && (k==4 || k==5)){Skip(t,k,d,"BRAKE");return;}
   // Phase 77 configuration 14: reject an extended K7 long, including
   // retries. Recompute from closed MT5 bars, never from reference files.
   if((GateModules&256)!=0&&k==7&&d>0)
   {
      if(g5.End(0)!=t||!g15.Fresh(t)||g15.atr[1]<=0){Skip(t,k,d,"EXTENSION_DATA");return;}
      // Use the existing 08:00 start of reduced K7 long exposure.
      if((GateModules&1048576)!=0&&SnowHour(t)>=8)
      {
         daySkips++;
         Skip(t,k,d,"DAY_LONG");
         return;
      }
      if((GateModules&524288)!=0&&g60.Fresh(t)&&ContextGrade(d)>0)
      {
         momentumSkips++;
         Skip(t,k,d,"MOMENTUM");
         return;
      }
      if((GateModules&65536)!=0&&g60.Fresh(t)&&ContextGrade(d)<0)
      {
         counterTrendSkips++;
         Skip(t,k,d,"COUNTERTREND");
         return;
      }
      if(g5.C(1)-g15.e20[0]>1.5*g15.atr[1])
      {
         extensionSkips++;
         Skip(t,k,d,"EXTENSION");
         return;
      }
   }
   if(LogSignals)PrintFormat("SNOW5 signal %s %s %s sl=%.5f dist=%.5f rr=%.2f",TimeToString(t,TIME_DATE|TIME_MINUTES),moduleNames[k],d>0?"BUY":"SELL",s.stop,s.dist,s.rr);
   string sym=k==12?NasdaqSymbol:GoldSymbol;
   MqlTick q;if(!GetQuote(sym,q)||q.time<t||q.time>t+15){Skip(t,k,d,"QUOTE");return;}
   double spread=q.ask-q.bid;
   if(spread>(k==12?MaxNasdaqSpread:MaxGoldSpread)){Skip(t,k,d,"SPREAD");return;}
   // Use reference prices only to place levels. Fills, risk, margin and
   // order checks always use the current executable broker quote.
   bool reference=(GateModules&128)!=0&&k!=12;
   double slip=SlippagePoints*SymbolInfoDouble(sym,SYMBOL_POINT);
   double entry=d>0?q.ask:q.bid;
   double modelSpread=reference?SignalSpread(t,spread):spread;
   double anchor=reference?q.bid+(d>0?modelSpread:0)+d*slip:entry;
   double rawSL=s.dist>0?anchor-d*s.dist:s.stop;
   if(reference&&secondLimit>0)
   {
      if(d<0)rawSL+=modelSpread;
   }
   else
   {
      if(k==0||k==4)rawSL-=d*modelSpread/2;
      if(k==1||k==2||k==3)rawSL+=d*(.06-(reference?slip:0));
      if(((k>=8&&k<=11)||k==6)&&d<0)rawSL+=modelSpread;
   }
   double sl=RoundPrice(sym,rawSL,-d);
   double distance=d*(entry-sl);
   if(distance<=0||sl<=0){Skip(t,k,d,"DISTANCE");return;}
   double worst=entry+d*slip;
   double modelDistance=d*(anchor-sl);
   if(modelDistance<=0){Skip(t,k,d,"MODEL_DISTANCE");return;}
   double rr=s.rr;
   if(secondLimit<=0&&(k==7||k==8||k==9)){int c=ContextGrade(d);if(c==2)rr*=1.25;else if(c<0&&k!=7)rr*=.75;}
   double tp=RoundPrice(sym,anchor+d*modelDistance*rr,d);
   if(!StopValid(sym,d,sl,tp,q,false)){Skip(t,k,d,"BROKER_STOPS");return;}
   double unit=StopRisk(sym,d,1,entry,sl),entryPnl=0;
   ENUM_ORDER_TYPE type=d>0?ORDER_TYPE_BUY:ORDER_TYPE_SELL;
   if(unit<=0||unit==DBL_MAX||!OrderCalcProfit(type,sym,1,worst,d>0?q.bid:q.ask,entryPnl))
   {Skip(t,k,d,"PROFIT_CALC");return;}
   double entryCost=MathMax(0,-entryPnl)+Fee(sym),friction=(spread+2*slip)/distance+Fee(sym)/unit;
   // K0..6: retain the spread, stop validity and distance guards.
   double costLimit=k==7?.05:((k>=8&&k<=11)?.10:DBL_MAX);
   // Optional separately registered hypothesis: restore original K7 asymmetric gate.
   // Core modules remain guarded in R1; no blanket relaxation.
   if(ResearchCostGate&&k==7&&d<0)costLimit=.07;
   bool selected=(k==7&&(GateModules&1)!=0)||(k==10&&(GateModules&2)!=0);
   if((GateModules&16)!=0&&(k==8||k==9||k==11))selected=true;
   if(selected)
   {
      // Use reference friction in the gate, risk tier and profit protection.
      // Keep actual execution, sizing and an upper bound on tick cost.
      if(friction>.15){AuditEvent(t,k,d,"SKIP_FRICTION","tick cap",entry,sl,tp,0,friction,0);return;}
      double prior=reference?modelSpread:SignalSpread(t,spread);
      double width=k==7&&secondLimit<=0?s.dist:(reference?modelDistance:distance+spread-prior+slip);
      if(width<=0){Skip(t,k,d,"DISTANCE");return;}
      friction=(prior+2*slip+.07)/width;
   }
   if(friction>costLimit||distance<2*(spread+2*slip))
   {AuditEvent(t,k,d,"SKIP_FRICTION","cost gate",entry,sl,tp,0,friction,0);return;}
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
   StartPair(t,k,d,distance,rr,holdMins[k],q);
   if(!CanAct()){Skip(t,k,d,"ORDERS_DISABLED");return;}
   for(int j=0;j<13;j++)if(pendingClose[j]!=0){Skip(t,k,d,"PENDING_CLOSE");return;}
   if(halted){Skip(t,k,d,"DD_OR_LOCK");return;}
   if(ExistingConflict(sym,k,d)){Skip(t,k,d,"CONFLICT");return;}
   if(k==7&&DailyWickCount(t)>=6){Skip(t,k,d,"DAILY_CAP");return;}
   double risk,nom;int count;
   if(!Exposure(risk,nom,count)){Skip(t,k,d,"EXPOSURE","position, FX or metadata unavailable");return;}
   if(count>=3){Skip(t,k,d,"POSITION_CAP");return;}
   double eq=AccountInfoDouble(ACCOUNT_EQUITY),margin=AccountInfoDouble(ACCOUNT_MARGIN);
   if(eq<=0||margin<0){Skip(t,k,d,"EQUITY");return;}
   double unitNom=Notional(sym,1,MathMax(worst,q.ask)),unitMargin=0;
   if(unitNom<=0||unitNom==DBL_MAX||!OrderCalcMargin(type,sym,1,worst,unitMargin)||unitMargin<=0)
   {Skip(t,k,d,"MARGIN_OR_FX");return;}
   double riskCost=reference?(modelSpread+2*slip+.07)/modelDistance:friction;
   bool rebuild=RebuildReady();
   if(rebuild && count>0){Skip(t,k,d,"REBUILD_POSITION");return;}
   double frac=RiskFrac(k,d,t,riskCost);
   if(rebuild)frac*=2.5; // 20% to 50% of normal budget, before caps and lot flooring
   // Phase 77 policy 8, scenario 21. K0 has a separate slot.
   // For any other open module, allow only K10 or a low-cost K7
   // while retaining every portfolio, stop and margin check.
   if((GateModules&8)!=0&&k!=0&&count>0)
   {
      bool occupied=false;
      for(int j=PositionsTotal()-1;j>=0;j--)
      {
         if(PositionGetTicket(j)==0||!IsOurs()){Skip(t,k,d,"EXPOSURE");return;}
         if(PositionGetInteger(POSITION_MAGIC)!=(long)MagicBase)occupied=true;
      }
      if(occupied&&k!=10&&!(k==7&&riskCost<=.05&&risk<=.01*eq))
      {
         slotRejected++;
         Skip(t,k,d,"STRATEGY_SLOT");
         return;
      }
   }
   if(k==0&&(distance<g60.atr[0]||distance>3*g60.atr[0]))frac*=.5;
   // All limits based on conservative equity immediately after estimated entry costs.
   double v=MathMin(frac*eq/(unit+frac*entryCost),
                    (.02*eq-risk)/(unit+.02*entryCost));
   double byMargin=(.5*eq-margin)/(unitMargin+.5*entryCost);
   if(sym==GoldSymbol)
   {
      double rate=unitMargin/unitNom;
      goldMarginTotal+=rate;goldMarginSamples++;
      goldMarginMin=MathMin(goldMarginMin,rate);
      goldMarginMax=MathMax(goldMarginMax,rate);
      if(byMargin>0&&byMargin<v&&byMargin<(7.5*eq-nom)/(unitNom+7.5*entryCost))
         goldMarginBinding++;
   }
   v=MathMin(v,byMargin);
   v=MathMin(v,(7.5*eq-nom)/(unitNom+7.5*entryCost));
   v=MathMin(v,AccountInfoDouble(ACCOUNT_MARGIN_FREE)/(unitMargin+entryCost));
   double step=SymbolInfoDouble(sym,SYMBOL_VOLUME_STEP),minV=SymbolInfoDouble(sym,SYMBOL_VOLUME_MIN),maxV=SymbolInfoDouble(sym,SYMBOL_VOLUME_MAX);
   if(step<=0||minV<=0||maxV<minV||v<=0||!MathIsValidNumber(v)){Skip(t,k,d,"SIZE_ZERO_OR_SPEC");return;}
   if(secondLimit>0)v=MathMin(v,secondLimit/unit);
   v=NormalizeDouble(MathFloor(MathMin(v,maxV)/step+1e-10)*step,8);
   if(v<minV||v>maxV){AuditEvent(t,k,d,"SKIP_MIN_LOT","rounded down",entry,sl,tp,v,friction,unit*v);return;}
   double after=eq-v*entryCost;
   if(after<=0||risk+v*unit>.02*after+1e-7||margin+v*unitMargin>.5*after+1e-7||nom+v*unitNom>7.5*after+1e-7){Skip(t,k,d,"PRE_CAP");return;}
   MqlTradeRequest req={};MqlTradeCheckResult chk={};MqlTradeResult res={};
   req.action=TRADE_ACTION_DEAL;req.symbol=sym;req.magic=MagicBase+k;req.volume=v;req.type=type;
   req.price=entry;req.sl=sl;req.tp=tp;req.deviation=(ulong)SlippagePoints;req.comment="SNOW5 R1 K"+IntegerToString(k);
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
   if((GateModules&32)!=0&&k<8)
   {
      ZeroMemory(campaign[k]);
      if(secondLimit>0)
      {
         secondFills++;
         AuditEvent(t,k,d,"SECOND_ENTRY",IntegerToString(PositionGetInteger(POSITION_IDENTIFIER)),actualEP,actualSL,actualTP,v,secondLimit,unit*v);
      }
      else
      {
         campaign[k].ticket=ticket;
         campaign[k].id=(ulong)PositionGetInteger(POSITION_IDENTIFIER);
         campaign[k].side=d;
         campaign[k].budget=unit*v;
      }
   }
   if(braking)brakedTrades++;
   if(rebuild){
      rebuildTrades++;
      AuditEvent(t,k,d,"REBUILD_FILL",IntegerToString(PositionGetInteger(POSITION_IDENTIFIER)));
   }
   AuditEvent(t,k,d,"FILL",IntegerToString(PositionGetInteger(POSITION_IDENTIFIER)),actualEP,actualSL,actualTP,PositionGetDouble(POSITION_VOLUME),friction,unit*v);
   if(actualSL<=0||actualTP<=0||actualR<=0)
   {
      Latch("Missing initial protective order; attempting close");
      trade.SetTypeFillingBySymbol(sym);trade.PositionClose(ticket,(ulong)SlippagePoints);
      Print("Emergency close result ",trade.ResultRetcode());return;
   }
   if((GateModules&2048)!=0&&k!=12)
   {
      if(!SaveGV(Key(ticket,"anchor"),anchor)||!SaveGV(Key(ticket,"width"),modelDistance))
      {Latch("Missing management reference");return;}
      anchorCount++;
   }
   if((GateModules&67108864)!=0&&k!=12&&!SaveGV(Key(ticket,"originalTP"),actualTP))
   {Latch("Missing target reference");return;}
   if(!SaveGV(Key(ticket,"fr"),friction)||!SaveGV(Key(ticket,"r"),actualR)||!SaveGV(Key(ticket,"m"),0)||
      !SaveGV(Key(ticket,"seen"),(double)t))
   {Latch("Could not persist fill metadata");return;}
   double pr,pn;int pc;
   bool verified=Exposure(pr,pn,pc);
   if(!verified||pr>.02*AccountInfoDouble(ACCOUNT_EQUITY)||pn>7.5*AccountInfoDouble(ACCOUNT_EQUITY)||
      AccountInfoDouble(ACCOUNT_MARGIN)>.5*AccountInfoDouble(ACCOUNT_EQUITY)||pc>3)
      {postFillBreaches++;AuditEvent(t,k,d,verified?"CAP_BREACH":"CAP_UNKNOWN","postfill");Latch("Post-fill exposure cannot be confirmed within limits");}
   if(res.retcode==TRADE_RETCODE_DONE_PARTIAL)Latch("Partial fill; verify and reconcile manually");
   PrintFormat("SNOW5 FILLED %s ticket=%I64u lots=%.4f SL=%.5f TP=%.5f planned risk=%.2f EUR",moduleNames[k],ticket,PositionGetDouble(POSITION_VOLUME),actualSL,actualTP,unit*v);
}
void ReadClosedStop(Campaign &c)
{
   if(c.ticket==0||PositionSelectByTicket(c.ticket)||!HistorySelectByPosition(c.id))return;
   double net=0;
   int n=HistoryDealsTotal();
   if(n!=2)return; // require an unambiguous single fill and close
   for(int i=0;i<n;i++)
   {
      ulong deal=HistoryDealGetTicket(i);
      if(deal==0||HistoryDealGetInteger(deal,DEAL_ENTRY)!=(i==0?DEAL_ENTRY_IN:DEAL_ENTRY_OUT))return;
      net+=HistoryDealGetDouble(deal,DEAL_PROFIT)+HistoryDealGetDouble(deal,DEAL_SWAP)
          +HistoryDealGetDouble(deal,DEAL_COMMISSION)+HistoryDealGetDouble(deal,DEAL_FEE);
      if(i==1)
      {
         c.ticket=0;
         if(HistoryDealGetInteger(deal,DEAL_REASON)!=DEAL_REASON_SL||net>=0)return;
         c.available=MathMin(c.budget*.5,c.budget+net);
         c.stopped=(datetime)HistoryDealGetInteger(deal,DEAL_TIME);
      }
   }
}
void SecondEntry(SnowSignal &sig[],datetime t)
{
   if((GateModules&32)==0||SnowHour(t)>=21||g5.End(0)!=t||!g5.Continuous(0,3)||!g15.Fresh(t))return;
   for(int i=0;i<8;i++)if(sig[i].d!=0)return;
   int d=g5.C(1)>g5.O(1)?1:-1;
   if(g5.C(d)<=g5.O(d)||g5.C(d)<=g5.H(d,1)||!g15.Trend(d)||g15.C(d)<=d*g15.e20[0]||
      d*(g15.e20[0]-g15.e20[1])<=0)return;
   double targets[8]={4,4,4,2.25,4.8,4,3,3};
   for(int k=0;k<8;k++)
   {
      ReadClosedStop(campaign[k]);
      datetime when=campaign[k].stopped;
      int waitBars=(k==1||k==3||k==6)?2:((k==2||k==5)?5:3);
      if(!when||campaign[k].side!=d||campaign[k].available<=0||SnowDay(t)!=SnowDay(when)||
         t-when<waitBars*300||t-when>180*60)continue;
      SnowSignal candidate;
      candidate.k=k;candidate.d=d;candidate.dist=0;candidate.rr=targets[k];candidate.hold=holdMins[k];
      candidate.stop=d*(g5.Lo(d,0,3)-.10);
      secondLimit=campaign[k].available;
      long before=secondFills;
      Enter(candidate,t);
      secondLimit=0;
      if(secondFills>before)break;
   }
}
// All concurrent gold candidates share the same spread and fee. The
// widest planned stop has the lowest cost ratio. Preserve ties and the
// existing hierarchy. Enter still validates every order independently.
void RankCore(SnowSignal &sig[],datetime t,int &order[])
{
   MqlTick q;
   if(!GetQuote(GoldSymbol,q))return;
   double sp=SignalSpread(t,q.ask-q.bid),slip=SlippagePoints*SymbolInfoDouble(GoldSymbol,SYMBOL_POINT);
   double widths[8];
   for(int k=0;k<8;k++)
   {
      int d=sig[k].d;
      widths[k]=0;
      if(d==0||!ModuleOn(k))continue;
      double anchor=q.bid+(d>0?sp:0)+d*slip;
      double sl=sig[k].dist>0?anchor-d*sig[k].dist:sig[k].stop;
      if(k==0||k==4)sl-=d*sp/2;
      if(k>=1&&k<=3)sl+=d*(.06-slip);
      if(k==6&&d<0)sl+=sp;
      widths[k]=d*(anchor-RoundPrice(GoldSymbol,sl,-d));
   }
   int first=-1;
   for(int i=0;i<8;i++)
   {
      if(first<0&&widths[i]>0)first=i;
      int j=i;
      while(j>0&&widths[order[j-1]]<widths[i])
      {
         order[j]=order[j-1];j--;
      }
      order[j]=i;
   }
   if(first>=0&&first!=order[0])rankChanges++;
}
// Closed-bar signals only. Gold K0..K8 take precedence over K9..K11.
// Never preempt an unrelated symbol or another expert's position.
void EnterWithPriority(SnowSignal &sig[],datetime t)
{
   bool core=false,preempt=false;
   for(int k=0;k<=8;k++)
   {
      if(!ModuleOn(k)||sig[k].d==0)continue;
      if(k<8)core=true;
      if(k!=7||DailyWickCount(t)<6)preempt=true;
   }
   if(preempt&&CanAct()&&!halted)
   {
      for(int i=PositionsTotal()-1;i>=0;i--)
      {
         ulong ticket=PositionGetTicket(i);
         if(ticket==0||!IsOurs()||PositionGetString(POSITION_SYMBOL)!=GoldSymbol)continue;
         int k=(int)(PositionGetInteger(POSITION_MAGIC)-(long)MagicBase);
         if(k<9||k>11||pendingClose[k]!=0)continue;
         int d=PositionGetInteger(POSITION_TYPE)==POSITION_TYPE_BUY?1:-1;
         trade.SetExpertMagicNumber(MagicBase+k);
         trade.SetTypeFillingBySymbol(GoldSymbol);
         bool sent=trade.PositionClose(ticket,(ulong)SlippagePoints);
         uint rc=trade.ResultRetcode();
         if(rc==TRADE_RETCODE_MARKET_CLOSED)
         {
            pendingClose[k]=ticket;
            AuditEvent(t,k,d,"CLOSE_DEFERRED",IntegerToString((long)ticket));
         }
         else if(!sent||rc!=TRADE_RETCODE_DONE||PositionSelectByTicket(ticket))
         {Latch("Priority close failed "+IntegerToString(rc));return;}
         else AuditEvent(t,k,d,"CLOSE_REQUEST_DONE","priority");
      }
   }
   bool prior=core;
   int order[12]={0,1,2,3,4,5,6,7,8,9,10,11};
   if((GateModules&1024)!=0&&core)
   {
      int active=0;
      for(int j=0;j<8;j++)if(sig[j].d!=0&&ModuleOn(j))active++;
      if(active>1)RankCore(sig,t,order);
   }
   for(int index=0;index<12;index++)
   {
      int k=order[index];
      if(sig[k].d==0||!ModuleOn(k))continue;
      if(k>=8&&prior)
      {
         AuditEvent(t,k,sig[k].d,"SIGNAL","secondary");
         Skip(t,k,sig[k].d,"PRIORITY");
         continue;
      }
      Enter(sig[k],t);
      if(k>=8)prior=true;
   }
}
void Manage(datetime t)
{
   for(int j=0;j<13;j++)if(pendingClose[j]!=0&&!PositionSelectByTicket(pendingClose[j]))pendingClose[j]=0;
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
      // Keep the fill in the audit and all risk checks. Only the management
      // thresholds use the original price and stop distance of the signal.
      double fillPrice=ep;
      if((GateModules&2048)!=0&&k!=12)
      {
         if(!ReadGV(Key(ticket,"anchor"),ep)||!ReadGV(Key(ticket,"width"),r)||ep<=0||r<=0)
         {Latch("Management reference unavailable");continue;}
      }
      bool byMinute=(GateModules&4096)!=0&&k!=12;
      double lastExit=0;
      // Use all completely elapsed M1 bars since entry and last assessment, no forming bar.
      MqlRates bars[];ArraySetAsSeries(bars,false);
      bool mfeReady=true;
      datetime start=(datetime)MathMax(seen,((opened+59)/60)*60);
      if((GateModules&512)!=0&&k!=12)
      {
         // Evaluate only completed intervals, never pre-entry ticks.
         ulong fromMsc=(ulong)MathMax(seen*1000,(double)PositionGetInteger(POSITION_TIME_MSC));
         ulong until=(ulong)t*1000;
         if(fromMsc<until)
         {
            MqlTick path[];
            int n=CopyTicksRange(sym,path,COPY_TICKS_ALL,fromMsc,until-1);
            bool valid=false;
            for(int j=0;j<n;j++)
            {
               if(path[j].bid<=0||path[j].ask<path[j].bid)continue;
               double exitPrice=d>0?path[j].bid:path[j].ask;
               lastExit=exitPrice;
               mfe=MathMax(mfe,d*(exitPrice-ep)/r);
               valid=true;
            }
            if(valid)quoteMinutes++;
            else {quoteGaps++;mfeReady=false;}
            if(!SaveGV(Key(ticket,"m"),mfe)||!SaveGV(Key(ticket,"seen"),(double)t))Latch("Could not persist tick MFE");
         }
      }
      else if(start<=t-60)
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
      // Count broker minute boundaries. A fill delayed by a few seconds
      // no longer postpones a timed exit by an entire additional minute.
      if(byMinute)
      {
         age=(double)(t-(opened-opened%60))/60.0;
         if(lastExit>0)clockCount++;
      }
      bool context=k!=12&&g15.Fresh(t)&&g60.Fresh(t)&&g1.Fresh(t);
      int ctx=context?ContextGrade(d):0;
      bool adverse=ExitPolicy==0&&mfeReady&&context&&mfe<.5&&cur<=-.5&&ctx<=-1&&
         ((k==11&&age>=30)||((k==0||k==4||k==5)&&age>=60));
      bool late=ExitPolicy==0&&mfeReady&&(((k==11||k==10)&&age>=135)||(k==7&&age>=270))&&mfe<.5&&cur<=-.25;
      int limit=holdMins[k];
      // Phase 72 hscope=0 uses scope 3. Extend only when the stop locks a net gain.
      double locked=0;
      bool extendSide=(k==7&&d>0)||(k==10&&d<0);
      if(ExitPolicy==0&&extendSide&&context&&ctx==2&&cur>=.5&&SnowDay(t)==SnowDay(opened)&&SnowHour(t)<21&&
         OrderCalcProfit(d>0?ORDER_TYPE_BUY:ORDER_TYPE_SELL,sym,1,fillPrice,sl-d*SlippagePoints*SymbolInfoDouble(sym,SYMBOL_POINT),locked)&&locked>Fee(sym))
         limit+=60;
      MqlDateTime timeParts;TimeToStruct(t,timeParts);
      bool endSession=(k==5)?(timeParts.day_of_week==5&&SnowHour(t)>=22):
                      (k>=3&&(SnowDay(t)>SnowDay(opened)||SnowMinute(t)>=(k==6?1350:1260)));
      trade.SetExpertMagicNumber(MagicBase+k);trade.SetTypeFillingBySymbol(sym);
      if(pendingClose[k]==ticket||endSession||adverse||late||age>=limit)
      {
         bool sent=trade.PositionClose(ticket,(ulong)SlippagePoints);
         uint rc=trade.ResultRetcode();
         if(rc==TRADE_RETCODE_MARKET_CLOSED)
         {
            if(pendingClose[k]==0)AuditEvent(t,k,d,"CLOSE_DEFERRED",IntegerToString((long)ticket));
            pendingClose[k]=ticket;
         }
         else if(!sent||rc!=TRADE_RETCODE_DONE||PositionSelectByTicket(ticket))Latch("Close failed "+IntegerToString(rc));
         else
         {
            AuditEvent(t,k,d,"CLOSE_REQUEST_DONE",pendingClose[k]!=0?"retry":(endSession?"session":(adverse?"adverse":(late?"stagnation":"timeout"))),ep,sl,tp);
            pendingClose[k]=0;
         }
         continue;
      }
      if(ExitPolicy==1)continue;
      double desired=sl;
      if((GateModules&1024)!=0&&k==9&&mfe>=1.5)desired=ep+d*.25*r;
      // Phase 77 K7 profit protection on closed bars. When a quote has
      // already retraced past the proposed stop, do not claim a fictional fill.
      double paid=0;
      if(k==7&&!ReadGV(Key(ticket,"fr"),paid)){Latch("Missing entry cost");continue;}
      double closeR=byMinute&&lastExit>0?d*(lastExit-ep)/r:cur;
      // Confirm the 0.25 R lock on a completed minute. Existing stops never loosen.
      double trigger=k==7?(paid>.055?1.0:.75):1.0;
      bool fast=k==7&&(GateModules&2097152)!=0&&paid<=.055&&mfe>=.5&&mfe<trigger;
      if(fast)desired=ep+d*.25*r;
      if((k==7||(k==10&&d<0))&&mfe>=trigger)
      {
         bool confirm=(GateModules&(k==7?262144:131072))!=0;
         if(!confirm||(lastExit>0&&closeR>=trigger))desired=ep+d*.25*r;
         else if(d*(ep+d*.25*r-sl)>TickSize(sym)*.5)
         {
            if(k==7)waitK7++;else waitK10++;
         }
      }
      // Close10 experiments: closed minutes only, never loosen the original stop.
      bool longLock=(GateModules&4194304)!=0&&k==10&&d>0&&lastExit>0&&closeR>=1.0;
      bool swingLock=(GateModules&8388608)!=0&&(k==4||k==5)&&lastExit>0&&closeR>=1.5;
      bool halfLock=(GateModules&16777216)!=0&&(k==7||k==10||k==11)&&lastExit>0&&
                    age>=holdMins[k]/2&&closeR>=.5&&closeR<1.25;
      // Require a previous excursion and current weakness on fresh M15/H1 data.
      bool turnLock=(GateModules&33554432)!=0&&(k==4||k==5)&&context&&ctx<0&&
                    lastExit>0&&mfe>=1.5&&closeR>=.5;
      if(longLock||swingLock||turnLock)desired=ep+d*.25*r;
      bool fadeLock=(GateModules&536870912)!=0&&k==11&&context&&ctx<=0&&lastExit>0&&
                    age>=holdMins[k]/2&&closeR>=.5&&closeR<1.25;
      bool halfApplied=false;
      if(((k==7||k==10||k==11)&&closeR>=1.25)||halfLock||fadeLock)
      {
         double one=0;
         if(OrderCalcProfit(d>0?ORDER_TYPE_BUY:ORDER_TYPE_SELL,sym,1,ep,ep+d*r,one)&&one>0)
         {
            double cost=(Fee(sym)/one)*r+SlippagePoints*SymbolInfoDouble(sym,SYMBOL_POINT);
            double lock=ep+d*(.1*r+cost);
            if(d*(lock-desired)>0){desired=lock;halfApplied=halfLock;}
         }
      }
      // Second K7 step after the normal initial profit lock.
      bool stepLock=(GateModules&134217728)!=0&&k==7&&lastExit>0&&closeR>=1.5;
      if(stepLock)desired=ep+d*.75*r;
      // Extend once in a confirmed trend, only together with a tighter stop.
      double nextTP=tp;
      if((GateModules&67108864)!=0&&context&&ctx==2&&lastExit>0)
      {
         double original=0;
         if(!ReadGV(Key(ticket,"originalTP"),original)){Latch("Missing target reference");continue;}
         double span=d*(original-fillPrice);
         if(span>0&&MathAbs(tp-original)<TickSize(sym)*.5&&d*(lastExit-fillPrice)>=.8*span)
         {
            double secure=RoundPrice(sym,fillPrice+d*.6*span,-d);
            double stretch=RoundPrice(sym,fillPrice+d*1.25*span,d);
            if(d*(secure-desired)>0&&StopValid(sym,d,secure,stretch,q,true))
            {desired=secure;nextTP=stretch;}
         }
      }
      desired=RoundPrice(sym,desired,-d);
      if(d*(desired-sl)>TickSize(sym)*.5&&StopValid(sym,d,desired,nextTP,q,true))
      {
         if(!trade.PositionModify(ticket,desired,nextTP)||!Success(trade.ResultRetcode()))
            Print("SNOW5 stop modification rejected ",ticket," retcode=",trade.ResultRetcode());
         else
         {
            if(stepLock&&nextTP==tp)stepLocks++;
            if(nextTP!=tp)extendedTargets++;
            else if(k==9)k9Locks++;
            if(fast)fastLocks++;
            if(longLock)longLocks++;
            if(swingLock)swingLocks++;
            if(turnLock)turnLocks++;
            if(halfApplied)halfLocks++;
            if(fadeLock)fadeLocks++;
            AuditEvent(t,k,d,"STOP_TIGHTENED",IntegerToString((long)ticket),ep,desired,nextTP);
         }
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
   if(!tester)return INIT_FAILED;
   if(K9Mode<0||K9Mode>4)return INIT_PARAMETERS_INCORRECT;
   if(!Demo()||MQLInfoInteger(MQL_OPTIMIZATION)){Print("R1 runs ONLY in individual Strategy Tester passes, no account trading or optimization.");return INIT_FAILED;}
   if(TestModule< -1||TestModule>12||ExitPolicy<0||ExitPolicy>1||FxMaxAgeSeconds<15||FxMaxAgeSeconds>300||!CleanTag(AuditTag))return INIT_PARAMETERS_INCORRECT;
   if(AccountInfoString(ACCOUNT_CURRENCY)!="EUR"||AccountInfoInteger(ACCOUNT_MARGIN_MODE)!=ACCOUNT_MARGIN_MODE_RETAIL_HEDGING)
   {Print("SNOW5 R1 requires EUR hedging account.");return INIT_FAILED;}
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
   root="S203R1."+IntegerToString(AccountInfoInteger(ACCOUNT_LOGIN))+"."+IntegerToString((long)MagicBase);
   if(tester)root+=".T";
   lease="S203R1.lease."+IntegerToString(AccountInfoInteger(ACCOUNT_LOGIN));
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
   Print("SNOW5 R1 TESTER ONLY tag=",AuditTag," module=",TestModule," simulated orders=",EnableTesterOrders," halted=",halted);
   return INIT_SUCCEEDED;
}
double OnTester()
{
   if(auditReady)
   {
      for(int i=0;i<ArraySize(pairTrials);i++)if(pairTrials[i].active)WritePair(i,true);
      AuditDeals(MagicBase);
      Metric("fallback_count",-1,fallbackCount);Metric("valid_k9",-1,validK9);Metric("mask_k9",-1,maskK9);Metric("enabled_k9",-1,enabledK9);
      Metric("test_module",-1,TestModule);Metric("module_mask",-1,EnabledModuleMask);
      Metric("adaptive_risk",-1,AdaptiveRisk?1:0);Metric("adaptive_regime_filter",-1,AdaptiveRegimeFilter?1:0);Metric("exit_policy",-1,ExitPolicy);Metric("risk_scale",-1,RiskScale);
      Metric("research_cost_gate",-1,ResearchCostGate?1:0);Metric("compare_coin_flip",-1,CompareCoinFlip?1:0);
      Metric("enable_tester_orders",-1,EnableTesterOrders?1:0);
      Metric("minutes_observed",-1,minuteCount);Metric("minutes_late_first_tick",-1,missedWindows);
      Metric("gold_processed",-1,goldDoneCount);Metric("nas_processed",-1,nasDoneCount);
      Metric("gold_unprocessed",-1,missGold);Metric("nas_unprocessed",-1,missNas);
      Metric("gold_wait_ticks",-1,waitGoldTicks);Metric("nas_wait_ticks",-1,waitNasTicks);
      Metric("intermarket_missing_minutes",-1,missingCross);
      Metric("entry_locks",-1,entryLocks);Metric("postfill_unknown_or_breach",-1,postFillBreaches);
      Metric("visual_mode",-1,MQLInfoInteger(MQL_VISUAL_MODE));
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
      Metric("rank_changes",-1,rankChanges);
      Metric("k9_locks",-1,k9Locks);
      Metric("waited_windows",-1,waitedWindows);
      Metric("spread_recovered",-1,spreadRecovered);
      Metric("window_timeout",-1,windowTimeout);
      Metric("open_risk_checks",-1,openRiskChecks);
      Metric("rebuild_mode",-1,RebuildMode?1:0);
      Metric("rebuild_trades",-1,rebuildTrades);
      Metric("depth_only",-1,DepthOnly?1:0);
      Metric("selective_brake",-1,SelectiveBrake?1:0);
      Metric("recovery_brake",-1,RecoveryBrake?1:0);
      Metric("brake_starts",-1,brakeStarts);
      Metric("braked_trades",-1,brakedTrades);
      Metric("monthly_payments",-1,topUps);
      Metric("final_balance",-1,AccountInfoDouble(ACCOUNT_BALANCE));
      Metric("k9_mode",-1,K9Mode);
      Metric("k9_added",-1,k9Added);
      Metric("k9_removed",-1,k9Removed);
      Metric("k9_compared",-1,k9Compared);
      Metric("fade_locks",-1,fadeLocks);
      Metric("step_locks",-1,stepLocks);
      Metric("extended_targets",-1,extendedTargets);
      Metric("turn_locks",-1,turnLocks);
      Metric("long_locks",-1,longLocks);
      Metric("swing_locks",-1,swingLocks);
      Metric("half_locks",-1,halfLocks);
      Metric("fast_locks",-1,fastLocks);
      Metric("day_skips",-1,daySkips);
      Metric("momentum_skips",-1,momentumSkips);
      Metric("countertrend_skips",-1,counterTrendSkips);
      Metric("wait_k10",-1,waitK10);
      Metric("wait_k7",-1,waitK7);
      Metric("early_signals",-1,earlySignals);
      Metric("anchor_count",-1,anchorCount);
      Metric("clock_count",-1,clockCount);
      Metric("extension_skips",-1,extensionSkips);
      Metric("quote_minutes",-1,quoteMinutes);
      Metric("quote_gaps",-1,quoteGaps);
      Metric("second_fills",-1,secondFills);
      Metric("slot_rejected",-1,slotRejected);
      Metric("session_signals",-1,sessionSignals);
      Metric("gate_modules",-1,GateModules);
      Metric("gate_samples",-1,gateSamples);
      Metric("gate_fallbacks",-1,gateFallbacks);
      Metric("gold_margin_samples",-1,goldMarginSamples);
      Metric("gold_margin_binding",-1,goldMarginBinding);
      if(goldMarginSamples>0)
      {
         Metric("gold_margin_pct",-1,100*goldMarginTotal/goldMarginSamples);
         Metric("gold_margin_min_pct",-1,100*goldMarginMin);
         Metric("gold_margin_max_pct",-1,100*goldMarginMax);
      }
      for(int k=0;k<13;k++)
      {
         Metric("signals",k,signals[k]);Metric("fills",k,filled[k]);Metric("rejects",k,rejects[k]);
         Metric("pairs_started",k,pairsStarted[k]);Metric("pairs_finished",k,pairsFinished[k]);Metric("pairs_censored",k,pairsCensored[k]);
      }
      FileFlush(eventFile);FileFlush(pairFile);FileFlush(summaryFile);FileFlush(dealFile);
      Print("SNOW5 R1 audit: ",TerminalInfoString(TERMINAL_COMMONDATA_PATH),"\\Files\\",prefix,"*.csv");
   }
   return TesterStatistics(STAT_PROFIT);
}
void OnDeinit(const int reason)
{
   AuditClose();
   if(owned){GlobalVariableSetOnCondition(lease,0,1);owned=false;}
}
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
   return NY08BrokerHour+(eu?1:0)-(usa?1:0);
}

// K7 and K10 use M5/M15/H1. Evaluate only those modules if a session
// break prevents the common M30/H4 check from completing.
void SessionSignals(datetime t)
{
   if(g5.End(0)!=t||!g5.Continuous(0,2)||g15.atr[1]<=0)return;
   SnowSignal sig[13];
   for(int i=0;i<13;i++){sig[i].d=0;sig[i].k=i;}
   if((GateModules&32768)!=0)
   {
      MqlTick q;
      if(!GetQuote(GoldSymbol,q)||q.time<t)return;
      double best=-DBL_MAX,spread=SignalSpread(t,q.ask-q.bid);
      for(int d=1;d>=-1;d-=2)
         ShortFrameSignals(t,d,g15.atr[1],spread,sig,best,(GateModules&64)!=0);
      bool any=false;
      for(int k=6;k<=11;k++)if(sig[k].d!=0)
      {
         any=true;
         if(k!=7&&k!=10)earlySignals++;
      }
      if(any){sessionSignals++;EnterWithPriority(sig,t);}
      return;
   }
   double am=g15.atr[1];
   int hour=SnowHour(t);
   for(int d=1;d>=-1;d-=2)
   {
         if(WickSignal(d,0)&&!WickSignal(d,1))MakeSignal(sig[7],7,d,0,2*am,3,360,t);
         if(hour>=1&&hour<21&&g5.Continuous(0,9)&&Confirm5(d,0,3,.5)&&Cool(10,d,t,90))
         {
            bool swept=false;
            for(int j=1;j<=4;j++)
            {
               int z=g60.At(g5.End(j));if(z<0||z+5>=g60.n)continue;
               if((GateModules&64)!=0&&g5.End(j)-g60.End(z)>=3600)continue;
               double ref=g60.Lo(d,z+1,4),rg=g5.H(d,j)-g5.L(d,j);
               if(g5.L(d,j)<ref&&g5.C(d,j)>ref&&MathMin(g5.O(d,j),g5.C(d,j))-g5.L(d,j)>=.4*rg)swept=true;
            }
            double sl=g5.Lo(d,0,5)-.15*am,dist=g5.C(d)-sl;
            if(swept&&dist>=.6*am&&dist<=3*am)MakeSignal(sig[10],10,d,d*sl,0,2,180,t);
         }
   }
   if(sig[7].d!=0||sig[10].d!=0)
   {
      sessionSignals++;
      EnterWithPriority(sig,t);
   }
}
// No future quotes: take the first tick meeting the previous minute's
// spread, or the first available quote after 5 s inside the 15 s window.
bool SpreadReady(datetime t,datetime now)
{
   if((GateModules&8192)==0||t%300!=0)return true;
   static datetime minute=0;
   static double target=0;
   static bool waiting=false;
   MqlTick q;
   if(!GetQuote(GoldSymbol,q)||q.time<t)return false;
   if(minute!=t)
   {
      minute=t;waiting=false;
      target=SignalSpread(t,q.ask-q.bid)+0.5*SymbolInfoDouble(GoldSymbol,SYMBOL_POINT);
   }
   if(q.ask-q.bid<=target)
   {
      if(waiting)spreadRecovered++;
      return true;
   }
   if(now>=t+5)
   {
      if(waiting)windowTimeout++;
      return true;
   }
   if(!waiting)waitedWindows++;
   waiting=true;
   return false;
}
void OnTick()
{
   if(!Demo()||!allowed||!owned)return;
   // Dedicated monthly funding scenario. TesterDeposit affects virtual funds only.
   if((GateModules&268435456)!=0&&TimeCurrent()/60!=lastMinute/60)
   {
      MqlDateTime nowParts;TimeToStruct(TimeCurrent(),nowParts);
      int month=nowParts.year*12+nowParts.mon;
      if(fundedMonth==0)fundedMonth=month;
      if(month!=fundedMonth)
      {
         if(month!=fundedMonth+1||!TesterDeposit(100.0))
         {Latch("Tester deposit failed or missing month");TesterStop();return;}
         fundedMonth=month;topUps++;peak+=100.0;
         if(RecoveryBrake){paidCapital+=100.0;closedHigh+=100.0;}
         AuditEvent(TimeCurrent(),-1,0,"TEST_DEPOSIT","100 EUR");
      }
   }
   static datetime lastPanel=0;
   if(MQLInfoInteger(MQL_VISUAL_MODE)&&TimeCurrent()!=lastPanel)
   {
      lastPanel=TimeCurrent();
      Comment("SNOW5  |  V203 Validation R1  |  SIMULATION", "\n",
              TimeToString(lastPanel,TIME_DATE|TIME_SECONDS),"  |  ",_Symbol,
              "\nSaldo   ",DoubleToString(AccountInfoDouble(ACCOUNT_BALANCE),2)," EUR",
              "   |   Equity   ",DoubleToString(AccountInfoDouble(ACCOUNT_EQUITY),2)," EUR",
              "\nPositionen   ",PositionsTotal(),"   |   Spread   ",
              DoubleToString(SymbolInfoDouble(_Symbol,SYMBOL_ASK)-SymbolInfoDouble(_Symbol,SYMBOL_BID),_Digits));
   }
   StepPairs();
   CheckDD();
   datetime now=TimeCurrent(),t=now-now%60;
   if(firstObserved==0)firstObserved=now;lastObserved=now;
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
      {
         waitGoldTicks++;
         if((GateModules&4)!=0&&gold&&g1.Fresh(t)&&g1.End(0)==t&&g5.Fresh(t)&&
            g15.Fresh(t)&&g60.Fresh(t)&&(!g30.Fresh(t)||!g240.Fresh(t))&&t%300==0&&now-t>=5)
         {
            lastGold=t;goldDoneCount++;
            SessionSignals(t);
         }
      }
      else
      {
         if(needEUR)eu5.Update(EurUsdSymbol,PERIOD_M5);
         if(needNasFilter)na5.Update(NasdaqSymbol,PERIOD_M5);
         bool missing=(needEUR&&!eu5.Fresh(t))||(needNasFilter&&!na5.Fresh(t));
         // Give cross-market series a short chance to sync, then allow unrelated modules.
         if(!(missing&&t%300==0&&now-t<5)&&SpreadReady(t,now))
         {
            if(missing&&t%300==0)missingCross++;
            lastGold=t;goldDoneCount++;
            SnowSignal sig[13];for(int i=0;i<13;i++)sig[i].d=0;
            double spread=g1.r[0].spread*SymbolInfoDouble(GoldSymbol,SYMBOL_POINT);
            if(spread<=0){
               MqlTick quote;
               if(GetQuote(GoldSymbol,quote)&&quote.time>=t&&quote.time<=t+15){spread=quote.ask-quote.bid;fallbackCount++;}
            }
            // K9 evaluates the spread feature only on the M5 boundary.
            if((GateModules&16)!=0&&g5.End(0)==t&&spread>0)
               spread=SignalSpread(t,spread);
            GoldSignals(t,BrokerUTCOffset,VWAPResetBrokerHour,spread,sig,(GateModules&64)!=0);
            SecondEntry(sig,t);
            EnterWithPriority(sig,t);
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
         SnowSignal sig;sig.d=0;NasdaqSignal(t,NewYorkHour(t),sig);if(sig.d!=0)Enter(sig,t);
      }
      else waitNasTicks++;
   }
}
