#ifndef SNOW5_VALIDATION_MQH
#define SNOW5_VALIDATION_MQH
// Diagnostic helpers. All writes are test output only. No trades in this header.
int eventFile=INVALID_HANDLE,pairFile=INVALID_HANDLE,summaryFile=INVALID_HANDLE,dealFile=INVALID_HANDLE;
long signals[13],filled[13],rejects[13],pairsStarted[13],pairsFinished[13],pairsCensored[13];
long minuteCount=0,missedWindows=0,goldDoneCount=0,nasDoneCount=0,missGold=0,missNas=0,waitGoldTicks=0,waitNasTicks=0,missingCross=0,entryLocks=0,postFillBreaches=0;
string prefix="";
bool auditReady=false;
bool CleanTag(string tag)
{
   if(StringLen(tag)<1||StringLen(tag)>40)return false;
   for(int i=0;i<StringLen(tag);i++)
   {
      ushort c=StringGetCharacter(tag,i);
      if(!((c>=48&&c<=57)||(c>=65&&c<=90)||(c>=97&&c<=122)||c==45||c==95))return false;
   }
   return true;
}
bool AuditInit(string tag)
{
   if(!CleanTag(tag))return false;
   prefix="SNOW5_R12_"+tag+"_";
   if(FileIsExist(prefix+"events.csv",FILE_COMMON)||FileIsExist(prefix+"pairs.csv",FILE_COMMON)||FileIsExist(prefix+"summary.csv",FILE_COMMON)||FileIsExist(prefix+"deals.csv",FILE_COMMON))
   {Print("AuditTag already exists; choose a NEW tag to avoid overwriting.");return false;}
   eventFile=FileOpen(prefix+"events.csv",FILE_WRITE|FILE_CSV|FILE_ANSI|FILE_COMMON,',');
   pairFile=FileOpen(prefix+"pairs.csv",FILE_WRITE|FILE_CSV|FILE_ANSI|FILE_COMMON,',');
   summaryFile=FileOpen(prefix+"summary.csv",FILE_WRITE|FILE_CSV|FILE_ANSI|FILE_COMMON,',');
   dealFile=FileOpen(prefix+"deals.csv",FILE_WRITE|FILE_CSV|FILE_ANSI|FILE_COMMON,',');
   if(eventFile==INVALID_HANDLE||pairFile==INVALID_HANDLE||summaryFile==INVALID_HANDLE||dealFile==INVALID_HANDLE)return false;
   FileWrite(eventFile,"minute","now","module","signal_side","stage","details","entry","sl","tp","lots","friction","planned_risk_cash","equity");
   FileWrite(pairFile,"signal_epoch","module","signal_side","entry_epoch","exit_actual_epoch","exit_opposite_epoch","distance","rr","R_actual","R_opposite","actual_reason","opposite_reason","overnight","status");
   FileWrite(summaryFile,"metric","module","value");
   FileWrite(dealFile,"time","deal","position_id","module","symbol","side","entry_type","reason","price","volume","profit","commission","swap","fee","comment");
   auditReady=true;return true;
}
string CsvSafe(string x){StringReplace(x,",",";");StringReplace(x,"\r"," ");StringReplace(x,"\n"," ");return x;}
void AuditEvent(datetime t,int k,int d,string stage,string details="",double ep=0,double sl=0,double tp=0,double lots=0,double friction=0,double risk=0)
{
   if(k>=0&&k<13)
   {
      if(stage=="SIGNAL")signals[k]++;
      if(stage=="FILL")filled[k]++;
      if(StringFind(stage,"SKIP_")==0)rejects[k]++;
   }
   if(auditReady)FileWrite(eventFile,(long)t,(long)TimeCurrent(),k,d,stage,CsvSafe(details),ep,sl,tp,lots,friction,risk,AccountInfoDouble(ACCOUNT_EQUITY));
}
void Skip(datetime t,int k,int d,string stage,string details="")
{AuditEvent(t,k,d,"SKIP_"+stage,details);}
void Metric(string m,int k,double v)
{if(summaryFile!=INVALID_HANDLE)FileWrite(summaryFile,m,k,v);}
struct PairTrial
{
   bool active,doneA,doneB;
   int k,d,hold;
   datetime signal,opened,exitA,exitB;
   double distance,rr,epA,epB,riskA,riskB,a,b;
   string whyA,whyB;
};
PairTrial pairTrials[];
int activePairs=0;
double PairExitR(string symbol,int d,double ep,double px,double risk)
{
   double profit=0;
   if(risk<=0||!OrderCalcProfit(d>0?ORDER_TYPE_BUY:ORDER_TYPE_SELL,symbol,1,ep,px,profit))return EMPTY_VALUE;
   return (profit-(symbol==GoldSymbol?GoldRoundTripEURPerLot:NasdaqRoundTripEURPerLot))/risk;
}
double PairRisk(string symbol,int d,double ep,double distance)
{
   double profit=0,slip=SlippagePoints*SymbolInfoDouble(symbol,SYMBOL_POINT);
   if(!OrderCalcProfit(d>0?ORDER_TYPE_BUY:ORDER_TYPE_SELL,symbol,1,ep,ep-d*(distance+slip),profit))return 0;
   return MathMax(0,-profit)+(symbol==GoldSymbol?GoldRoundTripEURPerLot:NasdaqRoundTripEURPerLot);
}
void StartPair(datetime t,int k,int d,double distance,double rr,int hold,MqlTick &q)
{
   if(!CompareCoinFlip||(k==12&&TestModule!=12)||!auditReady||distance<=0||rr<=0||hold<=0)return;
   const string symbol=k==12?NasdaqSymbol:GoldSymbol;
   double slip=SlippagePoints*SymbolInfoDouble(symbol,SYMBOL_POINT);
   double a=(d>0?q.ask:q.bid)+d*slip,b=(d>0?q.bid:q.ask)-d*slip;
   double ra=PairRisk(symbol,d,a,distance),rb=PairRisk(symbol,-d,b,distance);
   if(ra<=0||rb<=0)return;
   int i=-1;
   for(int j=0;j<ArraySize(pairTrials);j++)if(!pairTrials[j].active){i=j;break;}
   if(i<0){i=ArraySize(pairTrials);if(ArrayResize(pairTrials,i+1,64)!=i+1)return;}
   pairTrials[i].active=true;pairTrials[i].doneA=false;pairTrials[i].doneB=false;
   pairTrials[i].signal=t;pairTrials[i].opened=q.time;pairTrials[i].k=k;pairTrials[i].d=d;pairTrials[i].hold=hold;
   pairTrials[i].distance=distance;pairTrials[i].rr=rr;pairTrials[i].epA=a;pairTrials[i].epB=b;
   pairTrials[i].riskA=ra;pairTrials[i].riskB=rb;pairTrials[i].a=EMPTY_VALUE;pairTrials[i].b=EMPTY_VALUE;
   pairTrials[i].exitA=0;pairTrials[i].exitB=0;pairTrials[i].whyA="";pairTrials[i].whyB="";
   pairsStarted[k]++;activePairs++;
}
void StepOne(string symbol,int d,double ep,double risk,double distance,double rr,datetime opened,int hold,MqlTick &q,
             bool &done,double &value,datetime &end,string &why)
{
   if(done||q.time<opened)return;
   double px=d>0?q.bid:q.ask,progress=d*(px-ep);
   string reason="";
   if(progress<=-distance)reason="stop";
   else if(progress>=rr*distance)reason="target";
   else if(q.time-opened>=hold*60)reason="timeout";
   if(reason=="")return;
   double slip=SlippagePoints*SymbolInfoDouble(symbol,SYMBOL_POINT);
   // No favourable gap improvement on a target; adverse gaps at observed quote.
   if(reason=="target")px=ep+d*rr*distance;
   value=PairExitR(symbol,d,ep,px-d*slip,risk);
   done=true;end=q.time;why=reason;
}
// The rolling window contains only completed intraday pairs in exit order.
const int EvidenceWindow=32;
int evidenceCount[13],evidenceNext[13];
double evidenceReturns[13][32],evidenceDeltas[13][32];
double sumReturns[13],sumDeltas[13];
void RecordEntryEvidence(int k,double signalR,double oppositeR)
{
   const int index=evidenceNext[k];
   const double net=MathMax(-3.0,MathMin(3.0,signalR));
   const double edge=MathMax(-3.0,MathMin(3.0,(signalR-oppositeR)*0.5));
   sumReturns[k]+=net-evidenceReturns[k][index];
   sumDeltas[k]+=edge-evidenceDeltas[k][index];
   evidenceReturns[k][index]=net;
   evidenceDeltas[k][index]=edge;
   if(evidenceCount[k]<EvidenceWindow)evidenceCount[k]++;
   evidenceNext[k]=(index+1)%EvidenceWindow;
}
double EntryEvidenceMultiplier(int k)
{
   // Keep the original weight during warmup or without a dedicated tick stream.
   if(evidenceCount[k]<16)return 1.0;
   const bool negativeReturn=sumReturns[k]<0;
   const bool negativeEdge=sumDeltas[k]<0;
   if(negativeReturn&&negativeEdge)return 0.25;
   if(negativeReturn||negativeEdge)return 0.5;
   return 1.0;
}
// Only completed intraday shadow pairs enter the side-specific history.
const int SideWindow=32;
int sideCount[13][2],sideNext[13][2];
double sideReturns[13][2][32],sideEdges[13][2][32];
double sideSum[13][2],sideDelta[13][2];
void RecordSide(int k,int d,double signalR,double oppositeR)
{
   if(k<0||k>=12||d==0)return;
   int side=d>0?0:1,idx=sideNext[k][side];
   double value=MathMax(-3.0,MathMin(3.0,signalR));
   double edge=MathMax(-3.0,MathMin(3.0,(signalR-oppositeR)*0.5));
   sideSum[k][side]+=value-sideReturns[k][side][idx];
   sideDelta[k][side]+=edge-sideEdges[k][side][idx];
   sideReturns[k][side][idx]=value;sideEdges[k][side][idx]=edge;
   if(sideCount[k][side]<SideWindow)sideCount[k][side]++;
   sideNext[k][side]=(idx+1)%SideWindow;
}
double SideMultiplier(int k,int d)
{
   if(k<0||k>=12||d==0)return 1.0;
   int side=d>0?0:1;
   if(sideCount[k][side]<16)return 1.0;
   bool weak=sideSum[k][side]<0,edge=sideDelta[k][side]<0;
   if(weak&&edge)return .25;
   if(weak||edge)return .5;
   return 1.0;
}
void WritePair(int i,bool censored)
{
   int k=pairTrials[i].k;
   bool valid=!censored&&pairTrials[i].doneA&&pairTrials[i].doneB&&pairTrials[i].a!=EMPTY_VALUE&&pairTrials[i].b!=EMPTY_VALUE&&MathIsValidNumber(pairTrials[i].a)&&MathIsValidNumber(pairTrials[i].b);
   bool night=valid&&(SnowDay(pairTrials[i].opened)!=SnowDay(pairTrials[i].exitA)||SnowDay(pairTrials[i].opened)!=SnowDay(pairTrials[i].exitB));
   if(valid&&!night&&AdaptiveEntryEvidence)RecordEntryEvidence(k,pairTrials[i].a,pairTrials[i].b);
   if(valid&&!night&&(ResearchSideEvidence||ResearchRank||ResearchReverse))RecordSide(k,pairTrials[i].d,pairTrials[i].a,pairTrials[i].b);
   if(valid)pairsFinished[k]++;else pairsCensored[k]++;
   FileWrite(pairFile,(long)pairTrials[i].signal,k,pairTrials[i].d,(long)pairTrials[i].opened,(long)pairTrials[i].exitA,(long)pairTrials[i].exitB,
             pairTrials[i].distance,pairTrials[i].rr,valid?DoubleToString(pairTrials[i].a,9):"",valid?DoubleToString(pairTrials[i].b,9):"",
             pairTrials[i].whyA,pairTrials[i].whyB,night?1:0,valid?"complete":"censored");
   pairTrials[i].active=false;activePairs--;
}
void StepPairs()
{
   if(!CompareCoinFlip||!auditReady||activePairs==0)return;
   const string symbol=TestModule==12?NasdaqSymbol:GoldSymbol;
   MqlTick q;if(!SymbolInfoTick(symbol,q)||q.bid<=0||q.ask<q.bid)return;
   for(int i=0;i<ArraySize(pairTrials);i++)
   {
      if(!pairTrials[i].active)continue;
      int d=pairTrials[i].d;
      StepOne(symbol,d,pairTrials[i].epA,pairTrials[i].riskA,pairTrials[i].distance,pairTrials[i].rr,pairTrials[i].opened,pairTrials[i].hold,q,
              pairTrials[i].doneA,pairTrials[i].a,pairTrials[i].exitA,pairTrials[i].whyA);
      StepOne(symbol,-d,pairTrials[i].epB,pairTrials[i].riskB,pairTrials[i].distance,pairTrials[i].rr,pairTrials[i].opened,pairTrials[i].hold,q,
              pairTrials[i].doneB,pairTrials[i].b,pairTrials[i].exitB,pairTrials[i].whyB);
      if(pairTrials[i].doneA&&pairTrials[i].doneB)WritePair(i,false);
   }
}
void AuditDeals(ulong base)
{
   if(dealFile==INVALID_HANDLE||!HistorySelect(0,TimeCurrent()))return;
   int n=HistoryDealsTotal();
   for(int i=0;i<n;i++)
   {
      ulong tk=HistoryDealGetTicket(i);if(tk==0)continue;
      long magic=HistoryDealGetInteger(tk,DEAL_MAGIC);
      int k=magic>=(long)base&&magic<=(long)base+12?(int)(magic-(long)base):-1;
      FileWrite(dealFile,HistoryDealGetInteger(tk,DEAL_TIME),(string)tk,(string)HistoryDealGetInteger(tk,DEAL_POSITION_ID),k,
        HistoryDealGetString(tk,DEAL_SYMBOL),HistoryDealGetInteger(tk,DEAL_TYPE),HistoryDealGetInteger(tk,DEAL_ENTRY),HistoryDealGetInteger(tk,DEAL_REASON),
        HistoryDealGetDouble(tk,DEAL_PRICE),HistoryDealGetDouble(tk,DEAL_VOLUME),HistoryDealGetDouble(tk,DEAL_PROFIT),HistoryDealGetDouble(tk,DEAL_COMMISSION),
        HistoryDealGetDouble(tk,DEAL_SWAP),HistoryDealGetDouble(tk,DEAL_FEE),CsvSafe(HistoryDealGetString(tk,DEAL_COMMENT)));
   }
}
void AuditClose()
{
   if(eventFile!=INVALID_HANDLE)FileClose(eventFile);
   if(pairFile!=INVALID_HANDLE)FileClose(pairFile);
   if(summaryFile!=INVALID_HANDLE)FileClose(summaryFile);
   if(dealFile!=INVALID_HANDLE)FileClose(dealFile);
   eventFile=pairFile=summaryFile=dealFile=INVALID_HANDLE;auditReady=false;
}
#endif
