#property strict
#property description "Lokale Momentaufnahme ohne Orders. Keine Handelsfreigabe."
void OnStart()
{
   string file="Ultima_Kontocheck.csv";
   int f=FileOpen(file,FILE_WRITE|FILE_CSV|FILE_COMMON|FILE_ANSI,';',CP_UTF8);
   if(f==INVALID_HANDLE){Print("Kontocheck: Datei nicht verfügbar");return;}
   FileWrite(f,"Prüfung","Wert");
   FileWrite(f,"Stand lokal",TimeToString(TimeLocal(),TIME_DATE|TIME_SECONDS));
   FileWrite(f,"Verbindung",TerminalInfoInteger(TERMINAL_CONNECTED)?"Ja":"Nein");
   FileWrite(f,"Modus",EnumToString((ENUM_ACCOUNT_TRADE_MODE)AccountInfoInteger(ACCOUNT_TRADE_MODE)));
   FileWrite(f,"Währung",AccountInfoString(ACCOUNT_CURRENCY));
   FileWrite(f,"Marginmodus",EnumToString((ENUM_ACCOUNT_MARGIN_MODE)AccountInfoInteger(ACCOUNT_MARGIN_MODE)));
   FileWrite(f,"Kontohebel","1:"+IntegerToString(AccountInfoInteger(ACCOUNT_LEVERAGE)));
   FileWrite(f,"Offene Positionen",PositionsTotal());
   FileWrite(f,"Offene Orders",OrdersTotal());
   string symbols[]={"GOLD.pro","US100.pro","EURUSD"};
   for(int i=0;i<3;i++)
   {
      string s=symbols[i];
      MqlTick q;
      if(!SymbolInfoTick(s,q)||q.time<=0||q.bid<=0||q.ask<q.bid)
      {FileWrite(f,s,"Kein Kurs. In Marktübersicht einblenden und erneut prüfen.");continue;}
      FileWrite(f,s+" Kurszeit (Server)",TimeToString(q.time,TIME_DATE|TIME_SECONDS));
      FileWrite(f,s+" Handelsmodus",EnumToString((ENUM_SYMBOL_TRADE_MODE)SymbolInfoInteger(s,SYMBOL_TRADE_MODE)));
      FileWrite(f,s+" Spread",DoubleToString(q.ask-q.bid,(int)SymbolInfoInteger(s,SYMBOL_DIGITS)));
      if(i==2)continue;
      double lot=SymbolInfoDouble(s,SYMBOL_VOLUME_MIN),buy=0,sell=0;
      FileWrite(f,s+" Mindestlot",lot);
      FileWrite(f,s+" Lotschritt",SymbolInfoDouble(s,SYMBOL_VOLUME_STEP));
      FileWrite(f,s+" Kontraktgröße",SymbolInfoDouble(s,SYMBOL_TRADE_CONTRACT_SIZE));
      FileWrite(f,s+" Stoppabstand in Punkten",SymbolInfoInteger(s,SYMBOL_TRADE_STOPS_LEVEL));
      if(lot<=0||!OrderCalcMargin(ORDER_TYPE_BUY,s,lot,q.ask,buy)||!OrderCalcMargin(ORDER_TYPE_SELL,s,lot,q.bid,sell)||buy<=0||sell<=0)
      {FileWrite(f,s+" Margin","Unbekannt");continue;}
      MqlTick fx;
      double contract=SymbolInfoDouble(s,SYMBOL_TRADE_CONTRACT_SIZE);
      if(AccountInfoString(ACCOUNT_CURRENCY)=="EUR"&&SymbolInfoString(s,SYMBOL_CURRENCY_PROFIT)=="USD"&&
         contract>0&&SymbolInfoTick("EURUSD",fx)&&fx.bid>0)
         FileWrite(f,s+" Margin / Nominalwert Kauf",DoubleToString(100*buy*fx.bid/(lot*contract*q.ask),3)+" %");
      FileWrite(f,s+" Margin Mindestlot Kauf / Verkauf",DoubleToString(buy,2)+" / "+DoubleToString(sell,2)+" "+AccountInfoString(ACCOUNT_CURRENCY));
   }
   FileClose(f);
   Print("Ultima: Momentaufnahme in Common/Files/Ultima_Kontocheck.csv. Keine Orders.");
}
