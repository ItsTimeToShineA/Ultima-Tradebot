// Ultima V205: tester-only, filled-trade online learner. No orders in this header.
// Trend 0 unknown, 1 aligned, 2 counter, 3 mixed. Candle 0 unknown,
// 1 reclaimed extreme, 2 supporting wick, 3 opposing wick, 4 momentum, 5 other.
struct TWContext { int symbol,k,d,trend,shape; };
struct TWPending { TWContext ctx; ulong ticket,id; double risk; };
struct TWMean { int n; double sum; };
TWPending twOpen[];
TWMean twBase[13][2],twTrend[2][4],twShape[2][6],twJoint[2][4][6];
int twStreak[13][2];
int twLearned=0,twPaused=0,twErrors=0;

bool TWImpulse(SnowFrame &f,datetime t,int width,double &value)
{
   int count=0,i=f.At(t);
   if(i<0)return false;
   double close[5];
   datetime latest=0,earliest=0;
   while(i<f.n && count<5)
   {
      datetime start=f.r[i].time-(f.r[i].time%width);
      int j=0;
      bool complete=(start+width<=t);
      double price=f.r[i].close;
      while(i<f.n && f.r[i].time>=start)
      {
         if(f.r[i].time!=start+width-300-j*300)complete=false;
         i++;j++;
      }
      if(!complete||j!=width/300)continue;
      if(count==0)latest=start+width;
      earliest=start+width;
      close[count++]=price;
   }
   if(count<5||t-latest>=width||latest-earliest>(width==3600?6:4)*width)return false;
   double path=0;
   for(int a=0;a<4;a++)path+=MathAbs(close[a]-close[a+1]);
   value=(path>0?(close[0]-close[4])/path:0);
   return true;
}

void TWRead(SnowFrame &f,datetime t,TWContext &x)
{
   int d=x.d;
   double m=0,hour=0;
   x.trend=0;x.shape=0;
   if(TWImpulse(f,t,900,m)&&TWImpulse(f,t,3600,hour))
      x.trend=(d*m>=.35&&d*hour>=.35?1:(d*m<=-.35&&d*hour<=-.35?2:3));
   int i=f.At(t);
   if(i<0||!f.Continuous(i,7)||t-f.End(i)>=300)return;
   double h=f.H(d,i),l=f.L(d,i),o=f.O(d,i),c=f.C(d,i),w=h-l;
   if(w<=0||MathMin(o,c)<l||MathMax(o,c)>h)return;
   double support=(MathMin(o,c)-l)/w,oppose=(h-MathMax(o,c))/w;
   double level=f.Lo(d,i+1,6),loc=(c-l)/w;
   if(l<level&&level<c&&support>=.35)x.shape=1;
   else if(support>=.4&&loc>=.6)x.shape=2;
   else if(oppose>=.4&&loc<=.4)x.shape=3;
   else if((c-o)/w>=.6)x.shape=4;
   else x.shape=5;
}
void TWAdd(TWMean &a,double r){a.n++;a.sum+=r;}
void TWLearn(TWContext &x,double r)
{
   int s=x.symbol,j=DirIdx(x.d);
   TWAdd(twBase[x.k][j],r);
   if(x.trend)TWAdd(twTrend[s][x.trend],r);
   if(x.shape)TWAdd(twShape[s][x.shape],r);
   if(x.trend&&x.shape)TWAdd(twJoint[s][x.trend][x.shape],r);
   twLearned++;
}
void TWRemember(TWContext &x,ulong ticket,ulong id,double risk)
{
   int i=ArraySize(twOpen);
   if(!ticket||!id||risk<=0||ArrayResize(twOpen,i+1)!=i+1){twErrors++;return;}
   twOpen[i].ctx=x;twOpen[i].ticket=ticket;twOpen[i].id=id;twOpen[i].risk=risk;
}
void TWCollect(bool finalPass)
{
   datetime now=TimeCurrent();
   for(int i=ArraySize(twOpen)-1;i>=0;i--)
   {
      if(PositionSelectByTicket(twOpen[i].ticket))continue;
      if(!HistorySelectByPosition(twOpen[i].id)||HistoryDealsTotal()!=2)continue;
      ulong a=HistoryDealGetTicket(0),b=HistoryDealGetTicket(1);
      if(!a||!b||HistoryDealGetInteger(a,DEAL_ENTRY)!=DEAL_ENTRY_IN||
         HistoryDealGetInteger(b,DEAL_ENTRY)!=DEAL_ENTRY_OUT)continue;
      datetime end=(datetime)HistoryDealGetInteger(b,DEAL_TIME);
      if(end>now||(!finalPass&&end==now))continue;
      double net=0;
      for(int j=0;j<2;j++)
      {
         ulong deal=(j==0?a:b);
         net+=HistoryDealGetDouble(deal,DEAL_PROFIT)+HistoryDealGetDouble(deal,DEAL_SWAP)
              +HistoryDealGetDouble(deal,DEAL_COMMISSION)+HistoryDealGetDouble(deal,DEAL_FEE);
      }
      double r=net/twOpen[i].risk;
      TWLearn(twOpen[i].ctx,r);
      AuditEvent(end,twOpen[i].ctx.k,twOpen[i].ctx.d,"TW_LEARN",
                 (string)twOpen[i].id+" "+DoubleToString(r,14));
      int last=ArraySize(twOpen)-1;
      if(i!=last)twOpen[i]=twOpen[last];
      ArrayResize(twOpen,last);
   }
}
bool TWAllow(int k,int d,bool retry,TWContext &x)
{
   TWCollect(false);
   datetime now=TimeCurrent();
   int s=(k==12?1:0),j=DirIdx(d);
   x.k=k;x.d=d;x.symbol=s;
   if(s==1)TWRead(na5,now,x);
   else TWRead(g5,now,x);
   TWMean a=twBase[k][j],b=twTrend[s][x.trend],c=twShape[s][x.shape],z=twJoint[s][x.trend][x.shape];
   double base=a.sum/(a.n+30);
   double trend=(b.sum+30*base)/(b.n+30),shape=(c.sum+30*base)/(c.n+30);
   double estimate=(z.sum+15*(trend+shape))/(z.n+30);
   // Limit consecutive pauses to avoid permanently starving this branch of new outcomes.
   bool weak=(a.n>=30&&z.n>=30&&estimate<=0&&base<=0);
   bool pause=weak&&!retry&&twStreak[k][j]<4;
   twStreak[k][j]=pause?twStreak[k][j]+1:0;
   if(pause)twPaused++;
   AuditEvent(now,k,d,"TW_DECISION",IntegerToString(x.trend)+" "+IntegerToString(x.shape)
      +" "+IntegerToString(a.n)+" "+IntegerToString(z.n)+" "+DoubleToString(base,14)
      +" "+DoubleToString(estimate,14)+" "+IntegerToString((int)retry)+" "+IntegerToString((int)pause));
   return !pause&&twErrors==0;
}
