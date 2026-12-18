@echo off
cd /d "%~dp0"
set "DATA=%~dp0.."
if exist "%~dp0Snowball_Broker_Specs.csv" set "DATA=%~dp0."
py -3.13 V20_Turbo_Test.py --data "%DATA%" --out Results
if errorlevel 1 echo FEHLER - Bitte Terminalausgabe kontrollieren.
pause

