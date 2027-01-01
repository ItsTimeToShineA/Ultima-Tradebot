   if(k==10)
   {
      const int rule=V3_INDEX;
      if(!g60.Fresh(t)||!g15.Fresh(t)||!g5.Fresh(t)||g15.atr[0]<=0)
      {
         AuditEvent(t,k,d,"V3_MISSING");
         if(rule!=0)return;
      }
      else
      {
         int align=(g60.Trend(d)?1:0)+(g15.Trend(d)?1:0);
         double travel=0,baseVol=0;
         for(int j=1;j<=16;j++)
         {
            travel+=MathAbs(g15.C(d,j-1)-g15.C(d,j));
            baseVol+=g15.atr[j]/16.0;
         }
         double efficiency=travel>0?MathAbs(g15.C(d)-g15.C(d,16))/travel:0;
         int phase=efficiency>=.4?2:(efficiency<=.2?0:1);
         double lo=g15.Lo(d,0,16),hi=g15.Hi(d,0,16);
         double loc=hi>lo?(g5.C(d)-lo)/(hi-lo):.5;
         double vol=baseVol>0?g15.atr[0]/baseVol:0;
         int hour=SnowHour(t),ny=NewYorkHour(t);
         int region=hour>=ny && hour<ny+6?2:(hour>=ny-6 && hour<ny?1:0);
         bool normal=vol>=.8 && vol<=1.3;
         bool adaptive=normal && ((phase==2 && align==2 && loc<=.8) ||
                                  (phase==0 && loc<=.35));
         bool pass=rule==0 || (rule==1 && align==2) || (rule==2 && align==0) ||
                   (rule==3 && phase!=1) || (rule==4 && loc<=.5) ||
                   (rule==5 && normal) || (rule==6 && region==1) ||
                   (rule==7 && region==2) || (rule==8 && adaptive);
         string info=StringFormat("%d %d %d %d %d %d %d",align,phase,region,
                    (int)normal,(int)(loc<=.5),(int)adaptive,(int)g60.Trend(d));
         AuditEvent(t,k,d,"V3_CONTEXT",info,efficiency,loc,vol);
         if(!pass){Skip(t,k,d,"V3_PHASE");return;}
      }
   }
