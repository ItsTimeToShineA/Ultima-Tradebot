@echo off
cd /d "%~dp0"
py -3.13 V16_DemoReplay.py --data . --out Demo_Lokal_New
if errorlevel 1 echo FEHLER - Bitte Fehlermeldung im Fenster kontrollieren.
pause
