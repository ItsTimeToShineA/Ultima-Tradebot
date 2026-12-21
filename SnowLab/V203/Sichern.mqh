      // Earlier profit protection for reversal modules only, after a completed minute.
      bool trailApplied=false;
      if((k==7||k==10||k==11)&&lastExit>0&&closeR>=0.5)
      {
         double oneR=0;
         if(OrderCalcProfit(d>0?ORDER_TYPE_BUY:ORDER_TYPE_SELL,sym,1,fillPrice,fillPrice+d*r,oneR)&&oneR>0)
         {
            double buffer=Fee(sym)*r/oneR+SlippagePoints*SymbolInfoDouble(sym,SYMBOL_POINT);
            double proposed=RoundPrice(sym,fillPrice+d*(0.1*r+buffer),-d);
            if(d*(proposed-desired)>0&&StopValid(sym,d,proposed,nextTP,q,true))
            {desired=proposed;trailApplied=true;}
         }
      }
