      // Chandelier variant: completed M15 bars, simple 22-bar true range.
      bool trailApplied=false;
      if((k==0||k==1||k==2||k==8)&&g15.Fresh(t)&&lastExit>0&&closeR>=1)
      {
         double trSum=0;
         for(int j=0;j<22;j++)
         {
            double priorClose=g15.C(1,j+1);
            trSum+=MathMax(g15.H(1,j),priorClose)-MathMin(g15.L(1,j),priorClose);
         }
         double proposed=RoundPrice(sym,d*(g15.Hi(d,0,22)-3.0*trSum/22.0),-d);
         if(trSum>0&&d*(proposed-fillPrice)>0&&d*(proposed-desired)>0&&StopValid(sym,d,proposed,nextTP,q,true))
         {desired=proposed;trailApplied=true;}
      }
