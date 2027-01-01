void WaitingRetest(SnowSignal &sig[],datetime t)
{
   static datetime armed[2],last=0;
   static double level[2];
   static bool swept[2];
   if(t==last)return;
   bool gap=(t-last!=60);
   last=t;
   if(gap||!g1.Fresh(t)||g1.End(0)!=t||!g1.Continuous(0,10))
   {ArrayInitialize(armed,0);return;}
   if(!ModuleOn(10)||SnowHour(t)<1||SnowHour(t)>=21){ArrayInitialize(armed,0);return;}
   for(int j=0;j<2;j++)
   {
      int d=(j==0?1:-1);
      if(armed[j]>0)
      {
         int age=(int)((t-armed[j])/60);
         if(age>WAIT_BARS||g1.C(d)<level[j])armed[j]=0;
         else if(g1.L(d)<=level[j]&&g1.C(d)>level[j]&&g1.C(d)>g1.O(d))
         {
            double atr=g15.atr[1],sl=g5.Lo(d,0,5)-.15*atr,dist=g5.C(d)-sl;
            if(sig[10].d==0&&Cool(10,d,t,90)&&g15.Trend(d)&&g5.Continuous(0,5)&&atr>0&&dist>=.6*atr&&dist<=3*atr)
            {
               MakeSignal(sig[10],10,d,d*sl,0,2,180,t);
               AuditEvent(t,10,d,"PE_NEW",(swept[j]?"sweep ":"break ")+IntegerToString(age));
            }
            armed[j]=0;continue;
         }
      }
      if(armed[j]==0)
      {
         bool sw=g1.Sweep(d,0,8,.30,.50);
         double hi=g1.Hi(d,1,8);
         if(sw||(g1.C(d)>hi&&g1.C(d)-g1.O(d)>=.35*g1.atr[1]))
         {armed[j]=t;swept[j]=sw;level[j]=sw?g1.Lo(d,1,8):hi;}
      }
   }
}
