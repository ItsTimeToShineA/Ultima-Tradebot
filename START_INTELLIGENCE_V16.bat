@echo off
cd /d "%~dp0"
py -3.13 V16_Intelligence.py --data . --out Intelligence_Lokal
if errorlevel 1 echo FEHLER - Bitte Fehlermeldung im Fenster kontrollieren.
pause
