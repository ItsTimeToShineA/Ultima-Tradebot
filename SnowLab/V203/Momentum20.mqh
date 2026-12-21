   // Only reduce exposure. Closed daily bars, no current-day prices.
   if(k==7)
   {
      if(gd1.n<21 || gd1.End(0)>t || gd1.C(1,20)<=0){Skip(t,k,d,"MOM_DATA");return;}
      double change20=gd1.C(1)/gd1.C(1,20)-1;
      bool against=d*change20<0;
      if(against)frac*=0.5;
      AuditEvent(t,k,d,against?"MOM_HALF":"MOM_NORMAL",DoubleToString(change20,9),entry,sl,tp,0,friction,0);
   }
