@echo off
rem Double-click to start the study (sets up on first run).
powershell -NoProfile -ExecutionPolicy Bypass -File "%~dp0run.ps1" %*
pause
