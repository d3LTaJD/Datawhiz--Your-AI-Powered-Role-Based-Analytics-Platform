@echo off
setlocal enabledelayedexpansion
echo ========================================
echo    DataWhiz - Professional Analytics
echo ========================================
echo.

echo Starting DataWhiz...
echo.

echo [1/2] Starting Python backend...
REM Try multiple Python commands
set PYTHON_CMD=
for %%p in (py python python3 Python python.exe Python.exe python3.exe) do (
    %%p --version >nul 2>&1
    if !ERRORLEVEL! EQU 0 (
        set PYTHON_CMD=%%p
        goto :found_python
    )
)
:found_python
if "%PYTHON_CMD%"=="" (
    echo ERROR: Python not found! Please install Python 3.11+
    echo Tried: py, python, python3, Python, python.exe, Python.exe, python3.exe
    pause
    exit /b 1
)
echo Using Python command: %PYTHON_CMD%
start "DataWhiz Backend" %PYTHON_CMD% backend/run.py

echo [2/2] Starting Electron frontend...
echo Please wait for the backend to start...
timeout /t 3 /nobreak >nul

npx electron .

echo.
echo DataWhiz is now running!
echo.
pause