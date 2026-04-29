@echo off
REM DataWhiz Setup Script (Windows Batch)
REM This script sets up DataWhiz for installation and running anywhere

echo ========================================
echo   DataWhiz Setup and Installation
echo ========================================
echo.

REM Check if PowerShell is available
where powershell >nul 2>&1
if %ERRORLEVEL% NEQ 0 (
    echo ERROR: PowerShell is required but not found
    echo Please install PowerShell or run setup.ps1 directly
    pause
    exit /b 1
)

REM Run the PowerShell setup script
echo Running setup script...
echo.
powershell -ExecutionPolicy Bypass -File "%~dp0setup.ps1" %*

if %ERRORLEVEL% NEQ 0 (
    echo.
    echo Setup failed. Please check the error messages above.
    pause
    exit /b 1
)

echo.
echo Setup completed successfully!
pause


