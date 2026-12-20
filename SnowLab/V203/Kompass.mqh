// Tester only. All directional prices use d=+1 for long, -1 for short.
   if(k!=12)
   {
      if(!g15.Fresh(t)||!g60.Fresh(t)||!g5.Fresh(t)||g15.atr[0]<=0)
      {Skip(t,k,d,"COMPASS_DATA");return;}
      int grade=ContextGrade(d);
      bool trend=(k==0||k==1||k==2||k==8);
      bool turn=g5.C(d)>g5.O(d) && g5.C(d)>g5.C(d,1) && g5.Continuous(0,2);
      double stretch=(g5.C(d)-d*g15.e20[0])/g15.atr[0];
      string why="PASS";
      if(trend && grade<0)why="TREND";
      else if(!trend && grade<0 && !turn)why="TURN";
      else if(grade>0 && stretch>1.5)why="LATE";
      if(ImpulseOnly)why=(why=="LATE" ? "PASS" : "QUIET");
      string info="grade="+IntegerToString(grade)+" turn="+IntegerToString((int)turn)+" stretch="+DoubleToString(stretch,5);
      AuditEvent(t,k,d,"COMPASS_"+why,info,entry,sl,tp,0,friction,0);
      if(why!="PASS")return;
   }
