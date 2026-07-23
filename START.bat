@echo off
chcp 437 > nul
title Meeting Interpreter

cd /d "%~dp0"

python --version > nul 2>&1
if %errorlevel% neq 0 (
    echo Python not found. Install from https://www.python.org
    pause
    exit /b
)

for /f "tokens=2 delims=:" %%a in ('ipconfig ^| findstr "IPv4"') do (
    set MYIP=%%a
    goto :show
)
:show
set MYIP=%MYIP: =%

echo.
echo  =====================================================
echo   Real-time Meeting Interpreter
echo  =====================================================
echo   PC:    https://localhost:8765/interpreter.html
echo   Phone: https://%MYIP%:8765/interpreter.html
echo  =====================================================
echo.

start "" powershell -NoProfile -WindowStyle Hidden -Command "Start-Sleep 2; Start-Process 'chrome.exe' '--allow-insecure-localhost https://localhost:8765/interpreter.html'"

python server.py
pause
