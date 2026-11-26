@echo off
title Security Simulator - push to GitHub
cd /d "%~dp0"
where git >nul 2>nul
if not %errorlevel%==0 (
    echo Git is not installed. Get it from https://git-scm.com/download/win then run this again.
    pause
    exit /b 1
)
if not exist ".git" (
    git init -b main
    git remote add origin https://github.com/gospygg/Security-Simulator.git
)
for /f "delims=" %%n in ('git config user.name') do set GN=%%n
if "%GN%"=="" (
    set /p GN=Your name for commits: 
    set /p GE=Your GitHub email: 
)
if defined GE (
    git config --global user.name "%GN%"
    git config --global user.email "%GE%"
)
git add -A
git commit -m "Update Security Simulator"
git pull origin main --allow-unrelated-histories --no-edit >nul 2>nul
git push -u origin main
pause
