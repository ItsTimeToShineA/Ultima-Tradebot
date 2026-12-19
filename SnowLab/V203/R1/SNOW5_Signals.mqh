// SNOW5 V203 research-inspired native MT5 port R1 (tester only). Closed bars only.
#ifndef SNOW5_SIGNALS_MQH
#define SNOW5_SIGNALS_MQH
#include "SNOW5_Learning.mqh"
class SnowFrame
{
public:
   MqlRates r[];
   double e20[],e50[],e200[],atr[],hist[];
   int n,sec;
   bool Update(string s,ENUM_TIMEFRAMES tf,int minBars=260)
   {
      sec=PeriodSeconds(tf);
      datetime last=iTime(s,tf,1);
      if(last<=0) return false;
      if(n>=minBars && r[0].time==last) return true;
      ArraySetAsSeries(r,true);
      n=CopyRates(s,tf,1,800,r);
      if(n<minBars) return false;
      ArrayResize(e20,n);ArrayResize(e50,n);ArrayResize(e200,n);
      ArrayResize(atr,n);ArrayResize(hist,n);
      int j=n-1;
      double a12=r[j].close,a26=a12,mac=0;
      e20[j]=a12;e50[j]=a12;e200[j]=a12;atr[j]=r[j].high-r[j].low;hist[j]=0;
      for(j=n-2;j>=0;j--)
      {
         double c=r[j].close;
         e20[j]=e20[j+1]+(c-e20[j+1])*2.0/21.0;
         e50[j]=e50[j+1]+(c-e50[j+1])*2.0/51.0;
         e200[j]=e200[j+1]+(c-e200[j+1])*2.0/201.0;
         double tr=MathMax(r[j].high-r[j].low,MathMax(MathAbs(r[j].high-r[j+1].close),MathAbs(r[j].low-r[j+1].close)));
         atr[j]=atr[j+1]+(tr-atr[j+1])/14.0;
         a12+=(c-a12)*2.0/13.0;a26+=(c-a26)*2.0/27.0;
         double md=a12-a26;mac+=(md-mac)*.2;hist[j]=md-mac;
      }
      return r[0].time==last;
   }
   datetime End(int i){return r[i].time+sec;}
   int At(datetime t){for(int i=0;i<n;i++)if(End(i)<=t)return i;return -1;}
   bool Fresh(datetime t){return n>=260 && End(0)<=t && t-End(0)<sec;}
   bool Continuous(int i,int count){return i>=0 && i+count<=n && r[i].time-r[i+count-1].time==(count-1)*sec;}
   double O(int d,int i=0){return d*r[i].open;}
   double C(int d,int i=0){return d*r[i].close;}
   double L(int d,int i=0){return d>0?r[i].low:-r[i].high;}
   double H(int d,int i=0){return d>0?r[i].high:-r[i].low;}
   double Lo(int d,int i,int count){double v=L(d,i);for(int j=i+1;j<i+count;j++)v=MathMin(v,L(d,j));return v;}
   double Hi(int d,int i,int count){double v=H(d,i);for(int j=i+1;j<i+count;j++)v=MathMax(v,H(d,j));return v;}
   bool Trend(int d,int i=0){return d*(e20[i]-e50[i])>0;}
   bool Sweep(int d,int i,int count,double wick,double range){double z=Lo(d,i+1,count),rg=H(d,i)-L(d,i);return L(d,i)<z && C(d,i)>z && MathMin(C(d,i),O(d,i))-L(d,i)>=wick*rg && rg>=range*atr[i+1];}
};
struct SnowSignal {int k,d,hold;double stop,dist,rr;};
SnowFrame g1,g5,g15,g30,g60,g240,gd1,eu5,na1,na5,na60,na240;
datetime lastSig[13][2],lastRule[8][2],orbDay[2],shockUsed[2],predTime=0;
int predSide=0;
double predAtr=0;
int SnowHour(datetime t){MqlDateTime x;TimeToStruct(t,x);return x.hour;}
int SnowMinute(datetime t){MqlDateTime x;TimeToStruct(t,x);return x.hour*60+x.min;}
datetime SnowDay(datetime t){return t-(t%86400);}
int DirIdx(int d){return d>0?0:1;}
bool Cool(int k,int d,datetime t,int mins){return t-lastSig[k][DirIdx(d)]>=mins*60;}
void MakeSignal(SnowSignal &s,int k,int d,double stop,double dist,double rr,int hold,datetime t)
{
   s.k=k;s.d=d;s.stop=stop;s.dist=dist;s.rr=rr;s.hold=hold;
   lastSig[k][DirIdx(d)]=t;
}
bool Aligned(int d){return g15.Trend(d)&&g30.Trend(d)&&g60.Trend(d)&&g240.Trend(d);}
double Z5(int i)
{
   double a=0,b=0;for(int j=i;j<i+20;j++){double c=g5.C(1,j);a+=c;b+=c*c;}
   double sd=MathSqrt(MathMax(0,(b-a*a/20)/19));return sd>0?(g5.C(1,i)-a/20)/sd:0;
}
bool Confirm5(int d,int i,int count,double body)
{
   return g5.C(d,i)>g5.Hi(d,i+1,count) && g5.C(d,i)-g5.O(d,i)>=body*g5.atr[i+1] && g5.C(d,i)>g5.O(d,i);
}
bool WickSignal(int d,int i)
{
   int j=g15.At(g5.End(i));if(j<0||j+8>=g15.n||g5.End(i)-g15.End(j)>=900)return false;
   bool sw=false;for(int k=j;k<j+3;k++)if(g15.Sweep(d,k,4,.5,1.0))sw=true;
   return sw&&Confirm5(d,i,2,.35);
}
bool Impulse49(int d,int i)
{
   return g5.O(d,i+1)-g5.C(d,i+1)>=1.2*g5.atr[i+2] && g5.C(d,i)>=g5.O(d,i+1) && g5.C(d,i)-g5.O(d,i)>=.8*g5.atr[i+1];
}
int Rules49(int d)
{
   double a=g15.atr[1];
   bool tr=g15.Trend(d)&&d*(g15.r[0].close-g15.e20[0])>0;
   bool rec=Confirm5(d,0,2,.45);
   int w=0;bool touch=false,ms=false;
   for(int i=1;i<=5;i++)
   {
      double range=g5.H(d,i)-g5.L(d,i);
      if(MathMin(g5.O(d,i),g5.C(d,i))-g5.L(d,i)>=.45*range && range>=.7*g5.atr[i+1])w++;
   }
   for(int i=1;i<=6;i++)if(g5.L(d,i)<=d*g5.e50[i])touch=true;
   for(int i=0;i<3;i++)if(g15.Sweep(d,i,8,.35,1.0))ms=true;
   bool cl=w>=2&&g5.Lo(d,1,5)<=g5.Lo(d,1,12)+.25*a&&rec;
   bool im=Impulse49(d,0);
   bool pull=touch&&g5.C(d)>d*g5.e50[0]&&rec&&tr&&g5.C(d)-d*g5.e50[0]<1.2*a;
   bool bo=Confirm5(d,0,12,.75)&&tr;
   return (cl?1:0)|(cl&&tr?2:0)|(im?4:0)|(im&&tr?8:0)|(pull?16:0)|(bo?32:0)|(ms&&rec?64:0)|(ms&&rec&&tr?128:0);
}
void MLFeatures(SnowFrame &f,int d,double &x[],int j)
{
   double a=f.atr[1],v[];ArrayResize(v,50);
   for(int i=0;i<50;i++)v[i]=f.atr[i+1];ArraySort(v);
   double med=(v[24]+v[25])/2;
   x[j]=d*(f.e20[0]-f.e50[0])/a;x[j+1]=d*(f.r[0].close-f.e50[0])/a;
   x[j+2]=d*(f.e20[0]-f.e20[4])/a;x[j+3]=med>0?a/med:0;
}
double LearnScore(datetime t,int d,int mask,double dist,double spread,double &lim)
{
   double x[35],a=g15.atr[1],rg=g5.H(d)-g5.L(d);
   if(a<=0||rg<=0||g5.atr[1]<=0||g60.atr[1]<=0){lim=1e9;return -1e9;}
   x[0]=(g5.C(d)-g5.O(d))/a;x[1]=(MathMin(g5.O(d),g5.C(d))-g5.L(d))/rg;
   x[2]=(g5.H(d)-MathMax(g5.O(d),g5.C(d)))/rg;x[3]=rg/a;x[4]=dist/a;x[5]=spread/MathMax(dist,.01);
   int mom[5]={1,3,6,12,24};for(int i=0;i<5;i++)x[6+i]=(g5.C(d)-g5.C(d,mom[i]))/a;
   MLFeatures(g5,d,x,11);MLFeatures(g15,d,x,15);MLFeatures(g60,d,x,19);
   MqlDateTime dt;TimeToStruct(t,dt);x[23]=MathSin(2*M_PI*dt.hour/24);x[24]=MathCos(2*M_PI*dt.hour/24);
   x[25]=(dt.day_of_week+6)%7;x[26]=d;for(int i=0;i<8;i++)x[27+i]=(mask&(1<<i))!=0?1:0;
   for(int i=0;i<35;i++)x[i]=MathMax(-20,MathMin(20,x[i]));
   double score=SnowMLScore(t,x,lim);
#ifdef K9_STUDY
   if(K9Mode!=0 && lim<1e9)
   {
      bool passed=score>=lim;
      if(K9Mode==1||(K9Mode==4&&d>0))lim-=.05;
      else if(K9Mode==2||K9Mode==3)
      {
         // Evaluate the same current features with the previous month's trees.
         dt.day=1;dt.hour=0;dt.min=0;dt.sec=0;
         double priorLimit=0,prior=SnowMLScore(StructToTime(dt)-1,x,priorLimit);
         if(priorLimit<1e9)
         {
            k9Compared++;
            if(K9Mode==2)
            {
               score=.75*score+.25*prior;
               lim=.75*lim+.25*priorLimit;
            }
            if(K9Mode==3&&prior>=priorLimit)lim-=.05;
         }
      }
      if(!passed&&score>=lim)k9Added++;
      if(passed&&score<lim)k9Removed++;
   }
#endif
   return score;
}
int ContextGrade(int d)
{
   int a=0;
   if(g15.Trend(d)&&d*(g15.C(1)-g15.e20[0])>0&&d*(g15.e20[0]-g15.e20[1])>0)a++;
   if(g15.Trend(-d)&&d*(g15.C(1)-g15.e20[0])<0&&d*(g15.e20[0]-g15.e20[1])<0)a--;
   if(g60.Trend(d)&&d*(g60.C(1)-g60.e20[0])>0&&d*(g60.e20[0]-g60.e20[1])>0)a++;
   if(g60.Trend(-d)&&d*(g60.C(1)-g60.e20[0])<0&&d*(g60.e20[0]-g60.e20[1])<0)a--;
   return a;
}
double RunningDayLow(datetime t)
{
   if(gd1.n<2||g15.n<260) return DBL_MAX;
   // D1 current running low from closed M15 bars; no use of forming D1 bar.
   double lo=DBL_MAX;datetime day=SnowDay(t);
   for(int i=0;i<g15.n && g15.r[i].time>=day;i++)lo=MathMin(lo,g15.r[i].low);
   return lo;
}
double SessionVWAP(datetime t,int resetHour)
{
   datetime cut=SnowDay(t)+resetHour*3600;if(t<cut)cut-=86400;
   double v=0,p=0;for(int i=0;i<g15.n&&g15.End(i)>=cut;i++)
   { double n=(double)g15.r[i].tick_volume;v+=n;p+=n*(g15.r[i].high+g15.r[i].low+g15.r[i].close)/3; }
   return v>0?p/v:0;
}
bool Shock(int d,int j)
{
   double a=g15.atr[j+1],range=g15.H(d,j)-g15.L(d,j),prev=0;
   for(int i=j+1;i<=j+3;i++)prev=MathMax(prev,(g15.H(d,i)-g15.L(d,i))/MathMax(g15.atr[i+1],.000001));
   return a>0&&range>=2.5*a&&prev>=3&&g15.Hi(d,j+3,4)-g15.Lo(d,j+1,2)>=1.5*a&&
      g15.C(d,j)-g15.O(d,j)>=.6*a&&g15.C(d,j)-g15.L(d,j)>=.65*range&&
      g15.C(d,j)>(g15.O(d,j+1)+g15.C(d,j+1))/2&&
      (g15.L(d,j)<=g15.L(d,j+1)||g15.C(d,j)>g15.H(d,j+1));
}
int fallbackCount=0,validK9=0,maskK9=0,enabledK9=0;
// These modules require completed M5/M15/H1 data only.
void ShortFrameSignals(datetime t,int d,double am,double spread,SnowSignal &sig[],double &best,bool freshSweep)
{
   int di=DirIdx(d),hour=SnowHour(t);
   for(int j=0;j<7;j++)
   {
      datetime anchor=g15.End(j);int age=(int)(t-anchor)/60;
      if(age<5||age>90||hour>=21||SnowHour(anchor)<1||SnowHour(anchor)>=22||shockUsed[di]==anchor||!Shock(d,j))continue;
      double av=am,floor=g15.Lo(d,j,2)-.15*g15.atr[j+1];
      int n=(int)(t-anchor)/300;
      if(n<1||n>18||!g5.Continuous(0,n+1)||g5.Lo(d,0,n)<=floor)continue;
      double sl=g5.Lo(d,0,6)-.1*av,dist=g5.C(d)-sl;
      if((g5.C(d,1)<g5.C(d,2)||g5.C(d,2)<g5.C(d,3)||g5.C(d,3)<g5.C(d,4))&&g5.Hi(d,1,3)-g5.Lo(d,1,6)>=.5*av&&Confirm5(d,0,1,.4)&&
         sl>floor&&dist>=.4*av&&dist<=3*av&&g5.C(d)>d*g5.e20[0]&&g5.C(d)>g15.C(d,j))
      {shockUsed[di]=anchor;MakeSignal(sig[6],6,d,d*sl,0,3,180,t);break;}
   }
   if(WickSignal(d,0)&&!WickSignal(d,1))MakeSignal(sig[7],7,d,0,2*am,3,360,t);
   double sl=g5.Lo(d,0,4)-.15*am,dist=g5.C(d)-sl;
   bool valid=g5.Continuous(0,7)&&dist>=.6*am&&dist<=3*am;
   if(valid&&hour>=1&&hour<21&&Impulse49(d,0)&&g15.Trend(d)&&d*(g15.C(1)-g15.e20[0])>0&&Cool(8,d,t,60))
      MakeSignal(sig[8],8,d,d*sl,0,2,180,t);
   if(valid&&hour>=1&&hour<21&&spread>0)
   {
      validK9++;
      int mask=Rules49(d),other=Rules49(-d),enabled=0;
      if(mask!=0)maskK9++;
      for(int j=0;j<8;j++)if((mask&(1<<j))!=0&&(other&(1<<j))==0&&t-lastRule[j][di]>=3600)
      {lastRule[j][di]=t;enabled|=1<<j;}
      if(enabled!=0)
      {
         enabledK9++;double lim,score=LearnScore(t,d,enabled,dist,spread,lim);
         AuditEvent(t,9,d,lim>1e50?"ML_NO_MODEL":(lim>=1e9?"ML_DATA":(score>=lim?"ML_PASS":"ML_BELOW")),DoubleToString(score,10)+"|"+DoubleToString(lim,10)+"|"+IntegerToString(enabled),0,0,0,0,0,0);
         if(score>=lim&&score>best){best=score;MakeSignal(sig[9],9,d,d*sl,0,3,120,t);}
      }
   }
   if(hour>=1&&hour<21&&g5.Continuous(0,9)&&Confirm5(d,0,3,.5)&&Cool(10,d,t,90))
   {
      bool swept=false;
      for(int j=1;j<=4;j++)
      {
         int z=g60.At(g5.End(j));if(z<0||z+5>=g60.n)continue;
         if(freshSweep&&g5.End(j)-g60.End(z)>=3600)continue;
         double ref=g60.Lo(d,z+1,4),rg=g5.H(d,j)-g5.L(d,j);
         if(g5.L(d,j)<ref&&g5.C(d,j)>ref&&MathMin(g5.O(d,j),g5.C(d,j))-g5.L(d,j)>=.4*rg)swept=true;
      }
      sl=g5.Lo(d,0,5)-.15*am;dist=g5.C(d)-sl;
      if(swept&&dist>=.6*am&&dist<=3*am)MakeSignal(sig[10],10,d,d*sl,0,2,180,t);
   }
   if(hour>=1&&hour<14&&g5.Continuous(0,13)&&Confirm5(d,0,3,.5)&&Cool(11,d,t,90))
   {
      int f=0;for(int j=1;j<=6;j++)
      {
         double ref=g5.Lo(d,j+2,6),rg=g5.H(d,j)-g5.L(d,j),w=MathMin(g5.C(d,j),g5.O(d,j))-g5.L(d,j);
         if(g5.L(d,j)<ref&&g5.C(d,j)>ref&&w>=.4*rg&&w>=.35*g5.atr[j+1])f++;
      }
      sl=g5.Lo(d,0,9)-.15*am;dist=g5.C(d)-sl;
      if(f>=2&&dist>=.6*am&&dist<=3*am)MakeSignal(sig[11],11,d,d*sl,0,3,180,t);
   }
}
void GoldSignals(datetime t,int utcOffset,int vwapHour,double spread,SnowSignal &sig[],bool freshSweep=false)
{
   for(int k=0;k<12;k++){sig[k].d=0;sig[k].k=k;}
   if(!g1.Fresh(t)||!g5.Fresh(t)||!g15.Fresh(t)||!g30.Fresh(t)||!g60.Fresh(t)||!g240.Fresh(t)||g1.End(0)!=t)return;
   int hour=SnowHour(t),before=SnowHour(t-300);
   bool m5=g5.End(0)==t,m15=g15.End(0)==t,h1=g60.End(0)==t;
   double a=g5.atr[0],am=g15.atr[1];
   if(a<=0||am<=0||g60.atr[0]<=0||g240.atr[0]<=0)return;
   double best=-DBL_MAX;
   for(int d=1;d>=-1;d-=2)
   {
      int di=DirIdx(d);
      bool eur=eu5.Fresh(t)&&d*(eu5.C(1)-eu5.C(1,48))>0;
      if(h1&&hour>=7&&hour<19&&eur&&g60.Trend(d)&&d*(g60.C(1)-g60.e50[0])>0&&
         d*(g240.e50[0]-g240.e200[0])>0&&d*(g240.e50[0]-g240.e50[5])>0&&
         MathAbs(g240.e50[0]-g240.e200[0])>=.5*g240.atr[0]&&d*g60.hist[0]>0&&
         g60.C(d)>g60.Hi(d,1,20)&&g60.C(d)-g60.O(d)>.3*g60.atr[0])
         MakeSignal(sig[0],0,d,d*(g60.L(d)-.15*g60.atr[0]),0,4,7200,t);
      if(m5&&g5.Continuous(0,2))
      {
         bool na=na5.Fresh(t)&&d*(na5.C(1)-na5.C(1,18))<0;
         double range=g5.H(d,1)-g5.L(d,1),opp=g5.O(d,1)-g5.C(d,1);
         if(g5.Continuous(0,3)&&range>0&&opp>=2*g5.atr[2]&&opp>=.7*range&&
            g5.C(d)>g5.C(d,1)+.25*opp&&g5.C(d)>g5.O(d)&&Aligned(d)&&Cool(1,d,t,60))
         {lastSig[1][di]=t;if(na)MakeSignal(sig[1],1,d,0,2*a+.06,4,60,t);}
         if(before>=10&&before<14&&orbDay[di]!=SnowDay(t))
         {
            int count=0;double level=-DBL_MAX;datetime day=SnowDay(t);
            for(int j=1;j<g5.n&&g5.r[j].time>=day;j++)
               if(SnowHour(g5.r[j].time)>=8&&SnowHour(g5.r[j].time)<10){count++;level=MathMax(level,g5.H(d,j));}
            if(count==24&&g5.C(d)>level&&g5.C(d,1)<=level)
            {orbDay[di]=day;if(eur&&Aligned(d)&&Cool(2,d,t,480))MakeSignal(sig[2],2,d,0,6*a,4,480,t);}
         }
         if(hour>=7&&hour<19&&MathAbs(g60.e20[0]-g60.e50[0])<.7*g60.atr[0]&&d*Z5(1)<-2&&d*Z5(0)>=-2&&
            g15.Trend(d)&&g30.Trend(d)&&d*(g60.C(1)-g60.e20[0])>0&&d*(g240.C(1)-g240.e50[0])>0)
         {predSide=d;predTime=t;predAtr=a;}
         if(d>0&&hour>=7&&hour<19&&g60.Trend(-1)&&gd1.n>=2&&RunningDayLow(t)<DBL_MAX&&RunningDayLow(t)>gd1.r[0].low&&g5.Continuous(0,6)&&Cool(5,d,t,60))
         {
            bool failed=false;for(int j=0;j<6;j++)if(g60.L(d,j)<g60.Lo(d,j+1,3)&&g60.C(d,j)>g60.Lo(d,j+1,3))failed=true;
            for(int j=5;j>=0&&failed;j--)
            {
               double low=g5.Lo(d,j+1,6);
               if(g5.L(d,j)<low&&g5.C(d)>low&&g5.C(d)>g5.O(d)&&g5.C(d)>g5.e20[0]&&g5.C(d)>g5.e50[0]&&g5.C(d)>g5.Hi(d,j+1,6))
               {MakeSignal(sig[5],5,d,g5.Lo(d,0,j+1)-.25*a,0,4,1440,t);break;}
               if(g5.L(d,j)<low)break;
            }
         }
         ShortFrameSignals(t,d,am,spread,sig,best,freshSweep);
      }
   }
   if(predSide!=0)
   {
      int d=predSide;
      if(t-predTime>=300||!g1.Continuous(0,4))predSide=0;
      else if(g1.C(d)>g1.Hi(d,1,3)){MakeSignal(sig[3],3,d,0,2*predAtr,2.25,180,t);predSide=0;}
   }
   if(m15)
   {
      int m=SnowMinute(t-utcOffset*3600);double vw=SessionVWAP(t,vwapHour),hi=g15.Hi(1,1,2);
      if(((m>=420&&m<630)||(m>=750&&m<930))&&vw>0&&g15.C(1)<vw&&g15.C(1)<g15.e20[0]&&
         gd1.n>=2&&g15.Trend(-1)&&g60.Trend(-1)&&g15.H(1)>hi&&g15.C(1)<hi&&g15.C(1)<g15.O(1)&&
         hi-g15.C(1)>.05*g15.atr[0]&&RunningDayLow(t)<=gd1.r[0].low)
         MakeSignal(sig[4],4,-1,g15.H(1)+.25*g15.atr[0],0,4.8,720,t);
   }
}
void NasdaqSignal(datetime t,int sessionHour,SnowSignal &s)
{
   s.k=12;s.d=0;
   if(!na1.Fresh(t)||!na5.Fresh(t)||!na60.Fresh(t)||!na240.Fresh(t)||na5.End(0)!=t||
      SnowMinute(t)!=sessionHour*60+15||!na5.Continuous(0,15)||na60.atr[0]<=0)return;
   int d=na5.C(1,3)>na5.O(1,14)?1:-1;
   if(d*(na5.C(1,3)-na5.O(1,14))>0&&d*(na5.C(1)-na5.O(1,2))>=.25*na60.atr[0]&&
      na240.Trend(d)&&MathAbs(na60.C(1)-na60.e50[0])<=1.5*na60.atr[0])
      MakeSignal(s,12,d,0,2.5*na60.atr[0],2,180,t);
}
#endif
