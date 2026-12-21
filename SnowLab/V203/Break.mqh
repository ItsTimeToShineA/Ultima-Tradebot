            // Supplemental K2 signal, preserving all other portfolio gates.
            if(g15.End(0)==t && g15.atr[1]>0 && g15.Continuous(0,2))
            {
               for(int side=1;side>=-1;side-=2)
               {
                  double level=g15.Hi(side,1,20);
                  if(g15.H(side)<=level)continue;
                  double size=g15.H(side)-g15.L(side);
                  bool closed=g15.C(side)>level;
                  bool surge=size>=1.5*g15.atr[1];
                  bool strong=g15.C(side)>g15.O(side) && g15.H(side)-g15.C(side)<=0.25*size;
                  bool trend=g60.Trend(side);
                  bool confirmed=closed && surge && strong && trend;
                  string note="level="+DoubleToString(side*level,5)+" close="+IntegerToString((int)closed)
                     +" surge="+IntegerToString((int)surge)+" strong="+IntegerToString((int)strong)
                     +" trend="+IntegerToString((int)trend)+" atr="+DoubleToString(g15.atr[1],6);
                  AuditEvent(t,2,side,confirmed?"BREAK_OK":"BREAK_REJECT",note,g15.C(1));
                  if(!confirmed||sig[2].d!=0||!Cool(2,side,t,480))continue;
                  MakeSignal(sig[2],2,side,0,2*g15.atr[1],3,480,t);
                  AuditEvent(t,2,side,"BREAK_NEW",note,g15.C(1));
               }
            }
