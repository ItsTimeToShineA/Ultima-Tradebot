// V205 tester-only learner. All observations are from completed shadow paths.
const int V205_MIN_HISTORY=30;
const int V205_CONTEXT_MIN=15;
const double V205_PRIOR=30.0;
const int V205_RECENT=(V205_MODE==8||V205_MODE==9?120:60);
int v205RN[12][2],v205RPos[12][2],v205PRN[12][2],v205PRPos[12][2];
double v205RA[12][2][120],v205RB[12][2][120],v205PRA[12][2][120],v205PRB[12][2][120];
long v205RecentUsed=0;
long v205N[12][2],v205PendingN[12][2];
double v205A[12][2],v205B[12][2],v205PendingA[12][2],v205PendingB[12][2];
long v205CN[12][2][8],v205PCN[12][2][8];
double v205CA[12][2][8],v205CB[12][2][8],v205PCA[12][2][8],v205PCB[12][2][8];
datetime v205PendingTime=0;
long v205Learned=0,v205Committed=0,v205Original=0,v205Pause=0,v205Flip=0,v205Retry=0,v205Errors=0;
long v205ContextKnown=0,v205ContextUsed=0;

// Reconstruct twenty complete BID intervals from completed M5 bars, matching
// the offline aggregation. Reject partial groups and stale windows.
bool V205Bars(int width,datetime t,double &pos,double &eff)
{
   double closes[20],hi=-DBL_MAX,lo=DBL_MAX;
   datetime newest=0,oldest=0;
   int n=0,i=0;
   while(i<g5.n && n<20)
   {
      datetime start=g5.r[i].time-(g5.r[i].time%width);
      int count=0;
      bool complete=(start+width<=t);
      double h=-DBL_MAX,l=DBL_MAX,c=g5.r[i].close;
      while(i<g5.n && g5.r[i].time>=start && g5.r[i].time<start+width)
      {
         if(g5.r[i].time!=start+width-300-count*300)complete=false;
         h=MathMax(h,g5.r[i].high);l=MathMin(l,g5.r[i].low);
         count++;i++;
      }
      if(!complete||count!=width/300)continue;
      if(n==0)newest=start+width;
      oldest=start+width;
      closes[n++]=c;
      hi=MathMax(hi,h);lo=MathMin(lo,l);
   }
   if(n<20)return false;
   int maxAge=(width==900?900:10800);
   int maxSpan=(width==900?19*900:72*3600);
   if(t-newest>=maxAge||newest-oldest>maxSpan)return false;
   pos=(hi>lo?(closes[0]-lo)/(hi-lo):.5);
   double movement=0;
   for(int j=0;j<16;j++)movement+=MathAbs(closes[j]-closes[j+1]);
   eff=(movement>0?MathAbs(closes[0]-closes[16])/movement:0);
   return true;
}
int V205Market(datetime t,double &m15,double &h1,double &eff)
{
   m15=-1;h1=-1;eff=-1;
   if(V205_MODE<4||V205_MODE>5)return -1;
   double ignored=0;
   if(!V205Bars(900,t,m15,eff)||!V205Bars(3600,t,h1,ignored))
   {m15=-1;h1=-1;eff=-1;return -1;}
   return 4*(h1>=.5?1:0)+2*(m15>=.5?1:0)+(eff>=.35?1:0);
}

void V205Flush(datetime now)
{
   if(v205PendingTime==0 || now<=v205PendingTime)return;
   for(int k=0;k<12;k++)
      for(int j=0;j<2;j++)
      {
         v205N[k][j]+=v205PendingN[k][j];
         v205A[k][j]+=v205PendingA[k][j];
         v205B[k][j]+=v205PendingB[k][j];
         v205Committed+=v205PendingN[k][j];
         v205PendingN[k][j]=0;
         v205PendingA[k][j]=0;
         v205PendingB[k][j]=0;
         if(V205_MODE>=4)
            for(int c=0;c<8;c++)
            {
               v205CN[k][j][c]+=v205PCN[k][j][c];
               v205CA[k][j][c]+=v205PCA[k][j][c];
               v205CB[k][j][c]+=v205PCB[k][j][c];
               v205PCN[k][j][c]=0;
               v205PCA[k][j][c]=0;
               v205PCB[k][j][c]=0;
            }
         if((V205_MODE>=6&&V205_MODE<=9)||V205_MODE==15)
         {
            // Publish at most one memory window of observations staged in this second,
            // in their original completion order.
            int first=(v205PRPos[k][j]-v205PRN[k][j]+V205_RECENT)%V205_RECENT;
            for(int z=0;z<v205PRN[k][j];z++)
            {
               int from=(first+z)%V205_RECENT,to=v205RPos[k][j];
               v205RA[k][j][to]=v205PRA[k][j][from];
               v205RB[k][j][to]=v205PRB[k][j][from];
               v205RPos[k][j]=(to+1)%V205_RECENT;
               if(v205RN[k][j]<V205_RECENT)v205RN[k][j]++;
            }
            v205PRN[k][j]=0;v205PRPos[k][j]=0;
         }
      }
   v205PendingTime=0;
}
void V205Stage(datetime signal,int k,int d,double a,double b,int ctx)
{
   datetime now=TimeCurrent();
   if(k<0||k>=12||(d!=1&&d!=-1)||now<v205PendingTime||ctx< -1||ctx>=8)
   {v205Errors++;return;}
   V205Flush(now);
   int j=DirIdx(d);
   v205PendingTime=now;
   v205PendingN[k][j]++;
   v205PendingA[k][j]+=a;
   v205PendingB[k][j]+=b;
   if(ctx>=0)
   {
      v205PCN[k][j][ctx]++;
      v205PCA[k][j][ctx]+=a;
      v205PCB[k][j][ctx]+=b;
   }
   if((V205_MODE>=6&&V205_MODE<=9)||V205_MODE==15)
   {
      int p=v205PRPos[k][j];
      v205PRA[k][j][p]=a;v205PRB[k][j][p]=b;
      v205PRPos[k][j]=(p+1)%V205_RECENT;
      if(v205PRN[k][j]<V205_RECENT)v205PRN[k][j]++;
   }
   v205Learned++;
   AuditEvent(signal,k,d,"V205_LEARN","a="+DoubleToString(a,16)+" b="+DoubleToString(b,16)+" ctx="+IntegerToString(ctx));
}
int V205Choice(long n,double a,double b)
{
   if(n<V205_MIN_HISTORY)return 0;
   if(a>=b&&a>=0)return 0;
   if(b>=0)return 1;
   return 2;
}
int V205Route(datetime t,int k,int d,bool retry,int ctx,double m15,double h1,double eff,int gold=0)
{
   V205Flush(TimeCurrent());
   int j=DirIdx(d);
   long n=v205N[k][j],cn=0;
   double a=v205A[k][j],b=v205B[k][j],ca=0,cb=0;
   int suggestion=V205Choice(n,a,b);
   bool used=false;
   if(ctx>=0)
   {
      v205ContextKnown++;
      cn=v205CN[k][j][ctx];ca=v205CA[k][j][ctx];cb=v205CB[k][j][ctx];
      if(n>=V205_MIN_HISTORY&&cn>=V205_CONTEXT_MIN)
      {
         used=true;v205ContextUsed++;
         suggestion=V205Choice(n,ca+V205_PRIOR*a/n,cb+V205_PRIOR*b/n);
      }
   }
   int rn=0;
   double ra=0,rb=0;
   if((V205_MODE>=6&&V205_MODE<=9)||V205_MODE==15)
   {
      rn=v205RN[k][j];
      for(int z=0;z<rn;z++){ra+=v205RA[k][j][z];rb+=v205RB[k][j][z];}
      if(rn>=V205_MIN_HISTORY)v205RecentUsed++;
      if(V205_MODE!=15)suggestion=V205Choice(rn,ra,rb);
   }
   // NetPause: gross original-path mean must cover 0.05 R additional cost.
   if(V205_MODE==10||V205_MODE==12)suggestion=(n<V205_MIN_HISTORY||a>=0.05*n?0:2);
   // Hierarchy: use both sides of the same module until this side has 30 observations.
   long mn=0;
   double ma=0;
   bool pooled=false;
   if(V205_MODE==13||V205_MODE==14||V205_MODE==15||V205_MODE==16)
   {
      mn=v205N[k][0]+v205N[k][1];ma=v205A[k][0]+v205A[k][1];
      pooled=(n<V205_MIN_HISTORY);
      long hn=(pooled?mn:n);
      double ha=(pooled?ma:a);
      suggestion=(hn<V205_MIN_HISTORY||ha>=0.05*hn?0:2);
   }
   int action=suggestion;
   if(V205_MODE==1 || V205_MODE==11 || retry)action=0;
   else if((V205_MODE==2||V205_MODE==4||V205_MODE==6||V205_MODE==8)&&action==1)action=2;
   // Slot admission uses only previously committed direction-specific memories.
   bool slotOK=true;
   if(V205_MODE==15)
   {
      double threshold=(gold==1?0.15:0.25);
      slotOK=(gold==0||(gold>=1&&gold<=2&&n>=V205_MIN_HISTORY&&rn>=V205_MIN_HISTORY
                        &&a>=threshold*n&&ra>=threshold*rn));
      if(!slotOK)action=2; // The extra-position gate also applies to protected reentries.
   }
   if(retry)v205Retry++;
   if(action==0)v205Original++;
   else if(action==1)v205Flip++;
   else v205Pause++;
   string note="n="+IntegerToString(n)+" a="+DoubleToString(a,16)
                +" b="+DoubleToString(b,16)+" suggest="+IntegerToString(suggestion)
                +" action="+IntegerToString(action)+" retry="+IntegerToString((int)retry)
                +" ctx="+IntegerToString(ctx)+" cn="+IntegerToString(cn)
                +" ca="+DoubleToString(ca,16)+" cb="+DoubleToString(cb,16)
                +" used="+IntegerToString((int)used)+" m15="+DoubleToString(m15,16)
                +" h1="+DoubleToString(h1,16)+" eff="+DoubleToString(eff,16)
                +" rn="+IntegerToString(rn)+" ra="+DoubleToString(ra,16)+" rb="+DoubleToString(rb,16)
                +" mn="+IntegerToString(mn)+" ma="+DoubleToString(ma,16)+" pooled="+IntegerToString((int)pooled)
                +" gold="+IntegerToString(gold)+" slot_ok="+IntegerToString((int)slotOK);
   AuditEvent(t,k,d,"V205_DECISION",note);
   return action;
}
