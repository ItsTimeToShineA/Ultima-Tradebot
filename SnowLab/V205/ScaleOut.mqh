// MT5 hedging tester only. No broker requests outside the original tester guard.
struct MoveSample { ulong id; int k,d,bucket; datetime start; double ep,width; };
MoveSample observations[];
ulong sampled[];
int moveN[4],moveWin[4],movePartial=0,moveError=0;

void TrackMoves()
{
   if(ArraySize(observations)==0)return;
   MqlTick tick;
   if(!GetQuote(GoldSymbol,tick))return;
   for(int i=ArraySize(observations)-1;i>=0;i--)
   {
      MoveSample x=observations[i];
      if(tick.time<=x.start)continue;
      double px=x.d>0?tick.bid:tick.ask;
      double progress=x.d*(px-x.ep)/x.width;
      bool win=(progress>=1.35 && tick.time-x.start<=3600);
      if(!win&&progress>.70&&tick.time-x.start<3600)continue;
      moveN[x.bucket]++;
      if(win)moveWin[x.bucket]++;
      AuditEvent(tick.time,x.k,x.d,"MOVE_RESULT",(string)x.id+" "+(string)(int)win,px);
      int last=ArraySize(observations)-1;
      if(last!=i)observations[i]=observations[last];
      ArrayResize(observations,last);
   }
}

bool ScaleOut(datetime t,ulong ticket,int k,int d,double price,double sl,double tp,double lastExit,MqlTick &q)
{
   double span=d*(tp-price),px=d>0?q.bid:q.ask;
   if(span<=0||d*(lastExit-price)<.90*span||d*(px-price)<.90*span||!CanAct())return false;
   ulong uid=(ulong)PositionGetInteger(POSITION_IDENTIFIER);
   int n=ArraySize(sampled);
   for(int i=0;i<n;i++)if(sampled[i]==uid)return false;
   if(!uid||ArrayResize(sampled,n+1)!=n+1){moveError++;return false;}
   sampled[n]=uid;
   int bucket=(d>0?0:2)+(g15.C(d,0)>g15.O(d,0)?1:0);
   int m=ArraySize(observations);
   if(ArrayResize(observations,m+1)!=m+1){moveError++;return false;}
   observations[m].id=uid;observations[m].k=k;observations[m].d=d;
   observations[m].bucket=bucket;observations[m].ep=price;observations[m].width=span;
   observations[m].start=TimeCurrent();
   int prior=moveN[bucket],wins=moveWin[bucket];
   bool allow=(MOVE_MODE!=3 || (prior>=8 && 5*(wins+1)>=3*(prior+2)));
   AuditEvent(t,k,d,"MOVE_SIGNAL",(string)uid+" "+(string)bucket+" "+(string)prior+" "+(string)wins+" "+(string)(int)allow,price,sl,tp);
   if(!allow)return false;
   double v=PositionGetDouble(POSITION_VOLUME);
   double step=SymbolInfoDouble(GoldSymbol,SYMBOL_VOLUME_STEP),minimum=SymbolInfoDouble(GoldSymbol,SYMBOL_VOLUME_MIN);
   if(step<=0||minimum<=0)return false;
   double cut=NormalizeDouble(MathFloor(v/(2*step)+1e-8)*step,8);
   if(cut<minimum||v-cut<minimum-1e-9)return false;
   double stop=RoundPrice(GoldSymbol,price+d*.70*span,-d);
   if(d*(stop-sl)<0)stop=sl;
   double goal=MOVE_MODE==1?tp:RoundPrice(GoldSymbol,price+d*1.35*span,d);
   if(!StopValid(GoldSymbol,d,stop,goal,q,true))return false;
   if(!trade.PositionClosePartial(ticket,cut,(ulong)SlippagePoints)||trade.ResultRetcode()!=TRADE_RETCODE_DONE||
      !PositionSelectByTicket(ticket)||MathAbs(PositionGetDouble(POSITION_VOLUME)-(v-cut))>1e-8)
   {moveError++;Latch("Partial exit mismatch");return true;}
   if(!trade.PositionModify(ticket,stop,goal)||trade.ResultRetcode()!=TRADE_RETCODE_DONE||
      !PositionSelectByTicket(ticket)||MathAbs(PositionGetDouble(POSITION_SL)-stop)>1e-7||
      MathAbs(PositionGetDouble(POSITION_TP)-goal)>1e-7)
   {moveError++;Latch("Runner protection mismatch");return true;}
   movePartial++;
   AuditEvent(t,k,d,"MOVE_CUT",(string)uid,px,stop,goal,cut);
   return true;
}
