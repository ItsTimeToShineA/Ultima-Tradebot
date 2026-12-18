@echo off
cd /d "%~dp0"
py -3.13 Monster_V16.py --data . --out Research_Lokal
if errorlevel 1 echo FEHLER - Bitte Fehlermeldung im Fenster kontrollieren.
pause
