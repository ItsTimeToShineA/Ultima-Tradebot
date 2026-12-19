// Chart-only candidate. No tester deposits, no remote activation and no account selection.
enum UltimaMode { Off=0, DemoAccount=1, RealAccount=2 };
input UltimaMode Mode=Off;
input long ExpectedLogin=0;
input string ExpectedServer="";
input bool ConfirmRealMoney=false;
input bool ManageOnly=true;
long boundLogin=0;
string boundServer="";
bool AccountMatches()
{
   if(MQLInfoInteger(MQL_TESTER)||MQLInfoInteger(MQL_OPTIMIZATION)||ExpectedLogin<=0||
      StringLen(ExpectedServer)==0||ExpectedLogin!=AccountInfoInteger(ACCOUNT_LOGIN)||
      ExpectedServer!=AccountInfoString(ACCOUNT_SERVER)||AccountInfoString(ACCOUNT_CURRENCY)!="EUR"||
      AccountInfoInteger(ACCOUNT_MARGIN_MODE)!=ACCOUNT_MARGIN_MODE_RETAIL_HEDGING)return false;
   long mode=AccountInfoInteger(ACCOUNT_TRADE_MODE);
   return (Mode==DemoAccount&&mode==ACCOUNT_TRADE_MODE_DEMO&&!ConfirmRealMoney)||
          (Mode==RealAccount&&mode==ACCOUNT_TRADE_MODE_REAL&&ConfirmRealMoney);
}
bool Permissions()
{
   return TerminalInfoInteger(TERMINAL_CONNECTED)&&TerminalInfoInteger(TERMINAL_TRADE_ALLOWED)&&
          MQLInfoInteger(MQL_TRADE_ALLOWED)&&AccountInfoInteger(ACCOUNT_TRADE_ALLOWED)&&
          AccountInfoInteger(ACCOUNT_TRADE_EXPERT);
}
bool BoundAccount()
{
   return boundLogin==ExpectedLogin&&boundServer==ExpectedServer&&AccountMatches();
}
bool CanAct()
{
   return allowed&&owned&&BoundAccount()&&Permissions()&&GlobalVariableCheck(lease)&&GlobalVariableGet(lease)==1;
}
bool CanEnter()
{
   if(ManageOnly||halted||!CanAct()||OrdersTotal()!=0||!EntryMarginOK())return false;
   for(int i=PositionsTotal()-1;i>=0;i--)
   {
      ulong tk=PositionGetTicket(i);
      if(!tk||!IsOurs()||PositionGetDouble(POSITION_SL)<=0||PositionGetDouble(POSITION_TP)<=0)return false;
   }
   return true;
}
bool BindAccount()
{
   if(!AccountMatches()||!Permissions()||_Period!=PERIOD_M1||_Symbol!="GOLD.pro")
   {Print("Ultima disabled: check account, mode, permissions and GOLD.pro M1.");return false;}
   if(StringFind(AccountInfoString(ACCOUNT_COMPANY),"OANDA")<0)
   {Print("Ultima disabled: requires OANDA contract specifications.");return false;}
   boundLogin=ExpectedLogin;
   boundServer=ExpectedServer;
   if(OrdersTotal()!=0||(!ManageOnly&&PositionsTotal()!=0))
   {Print("Open orders or positions. Reconcile before starting. Use ManageOnly for existing Ultima positions.");return false;}
   for(int i=PositionsTotal()-1;i>=0;i--)
      if(!PositionGetTicket(i)||!IsOurs())return false;
   if(AccountInfoDouble(ACCOUNT_EQUITY)<=0)return false;
   AuditTag="Chart_"+IntegerToString((long)TimeLocal())+"_"+IntegerToString((long)GetTickCount());
   return true;
}
bool CheckSpecs()
{
   if(!SymbolIsSynchronized(GoldSymbol)||!SymbolIsSynchronized(NasdaqSymbol)||!SymbolIsSynchronized(EurUsdSymbol))
      return false;
   if(SymbolInfoDouble(GoldSymbol,SYMBOL_TRADE_CONTRACT_SIZE)!=100||
      SymbolInfoDouble(GoldSymbol,SYMBOL_POINT)!=.01||
      SymbolInfoDouble(GoldSymbol,SYMBOL_VOLUME_MIN)!=.001||
      SymbolInfoDouble(GoldSymbol,SYMBOL_VOLUME_STEP)!=.001)return false;
   for(int i=0;i<2;i++)
   {
      string s=i==0?GoldSymbol:NasdaqSymbol;
      long orders=SymbolInfoInteger(s,SYMBOL_ORDER_MODE);
      if(SymbolInfoInteger(s,SYMBOL_TRADE_MODE)!=SYMBOL_TRADE_MODE_FULL||
         (orders&SYMBOL_ORDER_SL)==0||(orders&SYMBOL_ORDER_TP)==0||(orders&SYMBOL_ORDER_MARKET)==0)return false;
   }
   return true;
}

// Check the effective symbol margin at each prospective new entry.
// Keep stop/close management independent of this entry-only restriction.
bool EntryMarginOK()
{
   MqlTick gold,fx;
   if(!GetQuote(GoldSymbol,gold)||!SymbolInfoTick(EurUsdSymbol,fx)||fx.bid<=0||
      fx.time>TimeCurrent()||TimeCurrent()-fx.time>FxMaxAgeSeconds)return false;
   double unit=SymbolInfoDouble(GoldSymbol,SYMBOL_VOLUME_MIN),margin=0;
   if(unit<=0||!OrderCalcMargin(ORDER_TYPE_BUY,GoldSymbol,unit,gold.ask,margin))return false;
   double nominal=gold.ask*100*unit/fx.bid;
   if(nominal<=0||margin<=0)return false;
   double fraction=margin/nominal;
   return fraction>=.045&&fraction<=.055;
}
