@echo off
setlocal enabledelayedexpansion
echo Testing DataWhiz Backend Startup...
echo.

echo [1] Checking Python...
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
echo Found Python: %PYTHON_CMD%
%PYTHON_CMD% --version

echo.
echo [2] Checking backend folder...
if not exist "backend\run.py" (
    echo ERROR: Backend folder not found!
    echo Current directory: %CD%
    pause
    exit /b 1
)

echo.
echo [3] Starting backend...
echo Backend should start on http://localhost:5000
echo Press Ctrl+C to stop it
echo.
cd backend
%PYTHON_CMD% run.py

