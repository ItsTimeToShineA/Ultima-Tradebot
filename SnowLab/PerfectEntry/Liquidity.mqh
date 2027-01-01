// Direction-normalized M1 state. Store each level at discovery, never revise it.
void LiquidityEntry(SnowSignal &sig[],datetime t)
{
   static datetime previous=0,sweep[2],broken[2];
   static double floorPrice[2],pivot[2];
   static int sideTrend[2];
   if(t==previous)return;
   bool reset=t-previous!=60 || !g1.Fresh(t) || !g1.Continuous(0,22) ||
              SnowHour(t)<1 || SnowHour(t)>=21 || !ModuleOn(10);
   previous=t;
   if(reset){ArrayInitialize(sweep,0);ArrayInitialize(broken,0);return;}
   for(int j=0;j<2;j++)
   {
      int d=(j==0?1:-1);
      double close=g1.C(d),low=g1.L(d),atr=g1.atr[1];
      if(atr<=0)continue;
      if(sweep[j]>0)
      {
         if(close<floorPrice[j] || (broken[j]==0 && t-sweep[j]>360) ||
            (broken[j]>0 && (t-broken[j]>360 || close<pivot[j])))
         {sweep[j]=0;broken[j]=0;continue;}
         if(broken[j]==0)
         {
            if(close>pivot[j] && close-g1.O(d)>=0.35*atr)
            {broken[j]=t;AuditEvent(t,10,d,"PE_BREAK",IntegerToString((t-sweep[j])/60));}
            continue;
         }
         if(low<=pivot[j] && close>pivot[j] && close>g1.O(d))
         {
            AuditEvent(t,10,d,"PE_TOUCH",IntegerToString((t-broken[j])/60));
            double am=g15.atr[1],sl=g5.Lo(d,0,5)-.15*am,dist=g5.C(d)-sl;
            if(sig[10].d==0 && Cool(10,d,t,90) && g5.Continuous(0,5) &&
               am>0 && dist>=.6*am && dist<=3*am)
            {
               MakeSignal(sig[10],10,d,d*sl,0,2,180,t);
               string mode=sideTrend[j]==1?"trend":"counter";
               AuditEvent(t,10,d,"PE_NEW",mode+" "+IntegerToString((t-broken[j])/60));
            }
            sweep[j]=0;broken[j]=0;
         }
         continue;
      }
      double level=g1.Lo(d,1,20);
      if(low>=level || close<=level)continue;
      int first=-1;
      for(int i=1;i<=20;i++)
      {
         if(g1.L(d,i)>level+.2*atr)continue;
         if(first<0){first=i;continue;}
         if(i-first<3)continue;
         double structure=g1.Hi(d,1,4);
         if(close>=structure)break;
         floorPrice[j]=level;pivot[j]=structure;sweep[j]=t;
         sideTrend[j]=g15.Trend(d)?1:0;
         AuditEvent(t,10,d,"PE_SWEEP",IntegerToString(i-first));
         break;
      }
   }
}
