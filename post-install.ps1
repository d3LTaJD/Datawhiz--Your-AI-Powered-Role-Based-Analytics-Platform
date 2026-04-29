# DataWhiz Post-Installation Script
# This script runs after the installer completes to set up Python environment

$ErrorActionPreference = "Continue"

function Write-Info {
    param([string]$Message)
    Write-Host "[INFO] $Message" -ForegroundColor Blue
}

function Write-Success {
    param([string]$Message)
    Write-Host "[OK] $Message" -ForegroundColor Green
}

function Write-Error {
    param([string]$Message)
    Write-Host "[ERROR] $Message" -ForegroundColor Red
}

function Get-PythonCommand {
    # Try all possible Python command variations
    $pythonCommands = @('py', 'python', 'python3', 'Python', 'python.exe', 'Python.exe', 'python3.exe', 'python3.11', 'python3.12', 'python3.10')
    foreach ($cmd in $pythonCommands) {
        try {
            $null = & $cmd --version 2>&1
            if ($LASTEXITCODE -eq 0) {
                return $cmd
            }
        } catch {
            continue
        }
    }
    return $null
}

Write-Host ""
Write-Host "DataWhiz Post-Installation Setup" -ForegroundColor Cyan
Write-Host ""

# Get installation directory
$installDir = $PSScriptRoot
$requirementsPath = Join-Path $installDir "requirements.txt"

Write-Info "Installation directory: $installDir"

# Check if Python is available
$pythonCmd = Get-PythonCommand
if (-not $pythonCmd) {
    Write-Error "Python not found. Please install Python 3.11+ and run this script again."
    Write-Info "You can download Python from: https://www.python.org/downloads/"
    Write-Info ""
    Write-Info "After installing Python, run this script again:"
    Write-Host "  powershell -ExecutionPolicy Bypass -File post-install.ps1" -ForegroundColor Yellow
    Read-Host "Press Enter to continue"
    exit 1
}

Write-Success "Python found: $pythonCmd"

# Install Python dependencies
if (Test-Path $requirementsPath) {
    Write-Info "Installing Python dependencies..."
    try {
        & $pythonCmd -m pip install --upgrade pip --quiet
        & $pythonCmd -m pip install -r $requirementsPath
        
        if ($LASTEXITCODE -eq 0) {
            Write-Success "Python dependencies installed successfully"
        } else {
            Write-Error "Failed to install some Python dependencies"
            Write-Info "You can try installing manually: $pythonCmd -m pip install -r requirements.txt"
        }
    } catch {
        Write-Error "Error installing Python dependencies: $_"
    }
} else {
    Write-Error "requirements.txt not found at $requirementsPath"
}

Write-Host ""
Write-Success "Post-installation setup completed!"
Write-Info "You can now run DataWhiz from the Start Menu or desktop shortcut"
Write-Host ""

