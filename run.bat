@echo off
cd /d "%~dp0"
title CareerLens AI
where py >nul 2>&1
if %errorlevel% equ 0 (
    py -3 server.py
) else (
    where python >nul 2>&1
    if errorlevel 1 (
        echo Python 3.10 or newer is required. Install Python from python.org and enable Add Python to PATH.
    ) else (
        python server.py
    )
)
echo.
pause
