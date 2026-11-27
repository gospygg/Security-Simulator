@echo off
rem Records every program that starts or stops for 3 minutes, to find what opens the command-prompt windows. Only reads the process list.
cd /d "%~dp0.."
where py >nul 2>nul && (py -3 tools\watch_processes.py 60) || (python tools\watch_processes.py 60)
pause
