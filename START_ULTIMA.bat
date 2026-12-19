@echo off
cd /d "%~dp0"
py -3.13 ultima_gui.pyw %1
if errorlevel 1 pause
