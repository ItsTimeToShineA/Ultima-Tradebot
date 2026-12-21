// V205 tester-only learner. Inserted ahead of WritePair in a temporary copy.
// The original signal and its mirror are shadow paths, including rejected fills.
// Completed outcomes are published only after the observation second has passed.
const int V205_MIN_HISTORY=30;
long v205N[12][2],v205PendingN[12][2];
double v205A[12][2],v205B[12][2],v205PendingA[12][2],v205PendingB[12][2];
datetime v205PendingTime=0;
long v205Learned=0,v205Committed=0,v205Original=0,v205Pause=0,v205Flip=0,v205Retry=0,v205Errors=0;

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
      }
   v205PendingTime=0;
}
void V205Stage(datetime signal,int k,int d,double a,double b)
{
   datetime now=TimeCurrent();
   if(k<0||k>=12||(d!=1&&d!=-1)||now<v205PendingTime)
   {v205Errors++;return;}
   V205Flush(now);
   int j=DirIdx(d);
   v205PendingTime=now;
   v205PendingN[k][j]++;
   v205PendingA[k][j]+=a;
   v205PendingB[k][j]+=b;
   v205Learned++;
   AuditEvent(signal,k,d,"V205_LEARN","a="+DoubleToString(a,16)+" b="+DoubleToString(b,16));
}
int V205Choice(long n,double a,double b)
{
   // 0 original, 1 opposite, 2 pause. Stable ties: original then opposite.
   if(n<V205_MIN_HISTORY)return 0;
   if(a>=b&&a>=0)return 0;
   if(b>=0)return 1;
   return 2;
}
int V205Route(datetime t,int k,int d,bool retry)
{
   V205Flush(TimeCurrent());
   int j=DirIdx(d);
   int suggestion=V205Choice(v205N[k][j],v205A[k][j],v205B[k][j]);
   int action=suggestion;
   if(V205_MODE==1 || retry)action=0; // original only on observation and bounded second entry
   else if(V205_MODE==2 && action==1)action=2; // isolate suppression from reversal
   if(retry)v205Retry++;
   if(action==0)v205Original++;
   else if(action==1)v205Flip++;
   else v205Pause++;
   string note="n="+IntegerToString(v205N[k][j])+" a="+DoubleToString(v205A[k][j],16)
                +" b="+DoubleToString(v205B[k][j],16)+" suggest="+IntegerToString(suggestion)
                +" action="+IntegerToString(action)+" retry="+IntegerToString((int)retry);
   AuditEvent(t,k,d,"V205_DECISION",note);
   return action;
}
