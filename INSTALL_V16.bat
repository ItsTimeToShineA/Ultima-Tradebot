@echo off
cd /d "%~dp0"
py -3.13 -m pip install -r requirements.txt
if errorlevel 1 echo FEHLER - Bitte Fehlermeldung im Fenster kontrollieren.
pause
