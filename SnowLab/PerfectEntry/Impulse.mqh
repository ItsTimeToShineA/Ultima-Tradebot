if(touch[j]>0)
      {
         int age=(int)((t-touch[j])/60);
         if(age>3 || close<pivot[j] || close<floorPrice[j])
         {touch[j]=0;continue;}
         double am=g15.atr[1],sl=g5.Lo(d,0,5)-.15*am,dist=g5.C(d)-sl;
         double step=close-g1.C(d,1);
         int bits=0;
         if(close-g1.O(d)>=.35*atr)bits|=1;
         if(step>0 && step>g1.C(d,1)-g1.C(d,2))bits|=2;
         if(wick[j])bits|=4;
         if(close>ceiling[j])bits|=8;
         double price=d*SymbolInfoDouble("GOLD.pro",d==1?SYMBOL_ASK:SYMBOL_BID);
         bool room=g1.Continuous(0,22) && price>sl && price*d>0;
         for(int i=1;i<=20 && room;i++)
         {
            double h=g1.H(d,i);
            if(h>=g1.H(d,i-1) && h>g1.H(d,i+1) && h>price && h<price+3*(price-sl))room=false;
         }
         if(room)bits|=16;
         const int mask=MASK_VALUE;
         AuditEvent(t,10,d,"V2_BITS",IntegerToString(bits));
         if((bits & mask)!=mask)continue;
         touch[j]=0;
         if(sig[10].d==0 && Cool(10,d,t,90) && g5.Continuous(0,5) &&
            am>0 && dist>=.6*am && dist<=3*am)
         {
            MakeSignal(sig[10],10,d,d*sl,0,2,180,t);
            AuditEvent(t,10,d,"PE_NEW",IntegerToString(bits)+" "+IntegerToString(age));
         }
         continue;
      }
