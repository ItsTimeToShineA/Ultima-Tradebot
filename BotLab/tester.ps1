param(
    [ValidateSet(31,8191)][int]$Mask=31,
    [ValidateRange(1,10000000)][int]$Capital=100,
    [string]$TerminalDir="$env:ProgramFiles\OANDA TMS MT5 Terminal"
)
# Starts a single local Strategy Tester pass. Never attaches the EA to a chart.
$ErrorActionPreference='Stop'
if(Get-Process terminal64 -ErrorAction SilentlyContinue){throw 'MT5 is already open. Close it before starting a tester pass.'}
$tag='Lab'+(Get-Date -Format 'yyyyMMddHHmmss')+'M'+$Mask
$terminal=Get-Item -LiteralPath (Join-Path $TerminalDir 'terminal64.exe')
$origin=@(Get-ChildItem "$env:APPDATA\MetaQuotes\Terminal\*\origin.txt" | Where-Object { (Get-Content $_.FullName -Raw -Encoding Unicode).Trim([char]0).Trim() -eq $terminal.DirectoryName })
if($origin.Count -ne 1){throw 'No unique MT5 data directory for this installation.'}
$ea=Join-Path $origin[0].DirectoryName "MQL5\Experts\UltimaLab\$tag"
New-Item -ItemType Directory $ea | Out-Null
Copy-Item "$PSScriptRoot\..\SNOW5_R2\*.mq*" $ea
Start-Process "$TerminalDir\metaeditor64.exe" -ArgumentList "/compile:`"$ea\SNOW5_R2.mq5`" /log:`"$ea\compile.log`"" -WindowStyle Hidden -Wait
if(!(Test-Path "$ea\SNOW5_R2.ex5")){throw "Compilation failed. See $ea\compile.log"}
$ini="$ea\tester.ini"
@"
[Experts]
Enabled=0
[Tester]
Expert=UltimaLab\$tag\SNOW5_R2
Symbol=GOLD.pro
Period=M1
Model=4
ExecutionMode=0
Optimization=0
FromDate=2025.12.01
ToDate=2026.11.01
ForwardMode=0
Deposit=$Capital
Currency=EUR
Leverage=1:20
UseLocal=1
UseRemote=0
UseCloud=0
Visual=0
ShutdownTerminal=1
[TesterInputs]
GoldSymbol=GOLD.pro
NasdaqSymbol=US100.pro
EurUsdSymbol=EURUSD
EnableTesterOrders=true
EnableNasdaq=true
MaxTradeRisk=0.0025
MaxOpenRisk=0.005
DailyLossLimit=0.01
RiskScale=1.0
GoldRoundTripEURPerLot=8.0
NasdaqRoundTripEURPerLot=2.0
SlippagePoints=10
MaxGoldSpread=2.0
MaxNasdaqSpread=5.0
BrokerUTCOffset=2
VWAPResetBrokerHour=0
NY08BrokerHour=15
MagicBase=20377000
EnabledModuleMask=$Mask
LogSignals=false
TestModule=-1
CompareCoinFlip=false
ExitPolicy=0
AdaptiveRisk=false
AdaptiveRegimeFilter=false
ResearchCostGate=true
FxMaxAgeSeconds=120
AuditTag=$tag
"@ | Set-Content $ini -Encoding Unicode
Start-Process $terminal.FullName -ArgumentList "/config:`"$ini`"" -WindowStyle Hidden -Wait
$summary="$env:APPDATA\MetaQuotes\Terminal\Common\Files\SNOW5_R1_${tag}_summary.csv"
if(!(Test-Path $summary)){throw 'No report. Check the MT5 tester journal.'}
Write-Output $summary
Import-Csv $summary | Where-Object metric -in 'total_trades','profit','initial_deposit','equity_dd_pct','module_mask'
