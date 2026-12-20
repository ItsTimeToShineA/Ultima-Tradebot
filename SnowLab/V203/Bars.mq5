#property strict
input string AuditTag="";
int OnInit(){
   if(!MQLInfoInteger(MQL_TESTER) || StringFind(AuditTag,"Mod")!=0)return INIT_FAILED;
   SymbolSelect("US100.pro",true);
   return INIT_SUCCEEDED;
}
void OnTick(){}
double OnTester(){
   string names[2]={"GOLD.pro","US100.pro"};
   for(int i=0;i<2;i++){
      int f=FileOpen("SNOW5_R1_"+AuditTag+"_"+names[i]+".csv", FILE_WRITE|FILE_CSV|FILE_COMMON|FILE_ANSI,',');
      if(f==INVALID_HANDLE)return -1;
      MqlRates rates[];
      for(datetime from=(i==0?D'2023.01.01':D'2025.01.01');from<TimeCurrent();from+=604800){
         datetime until=from+604799;
         if(until>TimeCurrent())until=TimeCurrent();
         int n=CopyRates(names[i],PERIOD_M5,from,until,rates);
         for(int j=0;j<n;j++)
            FileWrite(f,(long)rates[j].time,rates[j].open,rates[j].high,rates[j].low,rates[j].close);
      }
      FileClose(f);
   }
   return 1;
}
