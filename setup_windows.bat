@echo off
REM Smart Traffic Light CPS - Windows one-click setup
REM Double-click this file. It checks Python, creates a venv,
REM installs requirements and runs the offline demo.
title Smart Traffic Light CPS - Windows Setup
cd /d "%~dp0"

where python >nul 2>&1
if %errorlevel% neq 0 (
    echo.
    echo [ERROR] Python nahi mila. Pehle Python install karo:
    echo   1. https://www.python.org/downloads/ kholo
    echo   2. "Download Python" se installer chalao
    echo   3. Pehle page par neeche wala "Add python.exe to PATH"
    echo      tick karna MAT bhoolna, phir Install Now dabao
    echo   4. PowerShell band karke dobara kholo, phir ye file
    echo      dobara double-click karo
    echo.
    pause
    exit /b 1
)

python --version
echo [1/3] Virtual environment bana raha hoon...
if not exist venv (
    python -m venv venv
)
call venv\Scripts\activate.bat

echo [2/3] Requirements install kar raha hoon (thoda time lagega)...
python -m pip install --upgrade pip
pip install -r requirements.txt
if %errorlevel% neq 0 (
    echo [ERROR] pip install fail hua. Internet check karke dobara chalao.
    pause
    exit /b 1
)

echo [3/3] Demo chala raha hoon...
python main.py --source synthetic --cycles 4 --fast --no-gui
echo.
echo Ho gaya. Dashboard ke liye: python dashboard.py
echo phir browser me http://127.0.0.1:5000 kholo.
pause
