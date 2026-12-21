// Gold routing at decision time. g15, g60 and g5 contain closed bars only.
   if(k!=12)
   {
      if(!g15.Fresh(t)||!g60.Fresh(t)||!g5.Fresh(t)||g15.atr[0]<=0)
      {Skip(t,k,d,"PHASE_DATA");return;}
      double travel=0;
      for(int j=0;j<16;j++)travel+=MathAbs(g15.C(1,j)-g15.C(1,j+1));
      double move=g15.C(d)-g15.C(d,16);
      double er=(travel>0 ? MathAbs(move)/travel : 0);
      double lo=g15.Lo(d,0,16),hi=g15.Hi(d,0,16);
      double location=hi>lo ? (g5.C(d)-lo)/(hi-lo) : 0.5;
      int grade=ContextGrade(d);
      bool turn=g5.Continuous(0,2)&&g5.C(d)>g5.O(d)&&g5.C(d)>g5.C(d,1);
      double distanceATR=(g5.C(d)-d*g15.e20[0])/g15.atr[0];
      bool reversal=(k==3||k==4||k==5||k==6||k==7||k==10||k==11);
      string phase="MIXED",route="DYNAMIC";
      bool allow=true;
      if(er<=0.20)
      {
         phase="RANGE";route="EDGE";
         allow=reversal && location<=0.33 && turn;
      }
      else if(er>=0.35)
      {
         phase="TREND";route="IMPULSE";
         allow=move>0 && grade>0 && distanceATR>1.5;
      }
      string note=phase+" "+route+" er="+DoubleToString(er,9)+" loc="+DoubleToString(location,9)
                  +" move="+DoubleToString(move,8)+" grade="+IntegerToString(grade)
                  +" turn="+IntegerToString((int)turn)+" atr="+DoubleToString(distanceATR,9);
      AuditEvent(t,k,d,allow?"PHASE_PASS":"PHASE_BLOCK",note,entry,sl,tp,0,friction,0);
      if(!allow)return;
   }
