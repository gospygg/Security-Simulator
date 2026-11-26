@echo off
title Security Simulator - self test
cd /d "%~dp0"
where py >nul 2>nul
if %errorlevel%==0 (
    py -3 app.py --selftest
) else (
    python app.py --selftest
)
pause
