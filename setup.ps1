# DataWhiz Setup Script
# This script sets up DataWhiz for installation and running anywhere
# Run with: powershell -ExecutionPolicy Bypass -File setup.ps1

param(
    [switch]$SkipPythonCheck,
    [switch]$SkipNodeCheck,
    [switch]$BuildInstaller,
    [switch]$Help
)

$ErrorActionPreference = "Stop"

function Write-Header {
    param([string]$Message)
    Write-Host ""
    Write-Host "========================================" -ForegroundColor Cyan
    Write-Host "  $Message" -ForegroundColor Cyan
    Write-Host "========================================" -ForegroundColor Cyan
    Write-Host ""
}

function Write-Step {
    param([string]$Message, [int]$Step, [int]$Total)
    Write-Host "[$Step/$Total] $Message" -ForegroundColor Yellow
}

function Write-Success {
    param([string]$Message)
    Write-Host "[OK] $Message" -ForegroundColor Green
}

function Write-Error {
    param([string]$Message)
    Write-Host "[ERROR] $Message" -ForegroundColor Red
}

function Write-Info {
    param([string]$Message)
    Write-Host "[INFO] $Message" -ForegroundColor Blue
}

function Test-Command {
    param([string]$Command)
    try {
        $null = Get-Command $Command -ErrorAction Stop
        return $true
    } catch {
        return $false
    }
}

function Get-PythonVersion {
    # Try all possible Python command variations
    $pythonCommands = @('py', 'python', 'python3', 'Python', 'python.exe', 'Python.exe', 'python3.exe', 'python3.11', 'python3.12', 'python3.10')
    foreach ($cmd in $pythonCommands) {
        try {
            $version = & $cmd --version 2>&1
            if ($LASTEXITCODE -eq 0 -or $version -match "Python") {
                return @{ Command = $cmd; Version = $version }
            }
        } catch {
            continue
        }
    }
    return $null
}

function Get-NodeVersion {
    try {
        $version = node --version
        return $version
    } catch {
        return $null
    }
}

function Install-PythonDependencies {
    param([string]$PythonCmd)
    Write-Info "Installing Python dependencies from requirements.txt..."
    
    $requirementsPath = Join-Path $PSScriptRoot "requirements.txt"
    if (-not (Test-Path $requirementsPath)) {
        Write-Error "requirements.txt not found at $requirementsPath"
        return $false
    }
    
    try {
        # Upgrade pip first
        Write-Info "Upgrading pip..."
        & $PythonCmd -m pip install --upgrade pip --quiet
        
        # Install requirements
        Write-Info "Installing packages from requirements.txt..."
        & $PythonCmd -m pip install -r $requirementsPath
        
        if ($LASTEXITCODE -eq 0) {
            Write-Success "Python dependencies installed successfully"
            return $true
        } else {
            Write-Error "Failed to install Python dependencies"
            return $false
        }
    } catch {
        Write-Error "Error installing Python dependencies: $_"
        return $false
    }
}

function Install-NodeDependencies {
    Write-Info "Installing Node.js dependencies..."
    
    try {
        npm install
        if ($LASTEXITCODE -eq 0) {
            Write-Success "Node.js dependencies installed successfully"
            return $true
        } else {
            Write-Error "Failed to install Node.js dependencies"
            return $false
        }
    } catch {
        Write-Error "Error installing Node.js dependencies: $_"
        return $false
    }
}

function New-Installer {
    Write-Header "Building DataWhiz Installer"
    
    if (-not (Test-Command "npm")) {
        Write-Error "npm is required to build the installer"
        return $false
    }
    
    Write-Info "Building Windows installer with electron-builder..."
    Write-Info "This may take several minutes..."
    
    try {
        npm run build
        if ($LASTEXITCODE -eq 0) {
            Write-Success "Installer built successfully!"
            $distPath = Join-Path $PSScriptRoot "dist"
            if (Test-Path $distPath) {
                Write-Info "Installer location: $distPath"
                Get-ChildItem $distPath -Filter "*.exe" | ForEach-Object {
                    Write-Host "  → $($_.FullName)" -ForegroundColor Green
                }
            }
            return $true
        } else {
            Write-Error "Failed to build installer"
            return $false
        }
    } catch {
        Write-Error "Error building installer: $_"
        return $false
    }
}

# Main execution
if ($Help) {
    Write-Header "DataWhiz Setup Script"
    Write-Host "Usage: powershell -ExecutionPolicy Bypass -File setup.ps1 [options]"
    Write-Host ""
    Write-Host "Options:"
    Write-Host "  -SkipPythonCheck    Skip Python installation check"
    Write-Host "  -SkipNodeCheck      Skip Node.js installation check"
    Write-Host "  -BuildInstaller     Build Windows installer after setup"
    Write-Host "  -Help               Show this help message"
    Write-Host ""
    exit 0
}

Write-Header "DataWhiz Setup and Installation"

$step = 0
$totalSteps = 4

# Step 1: Check Python
if (-not $SkipPythonCheck) {
    $step++
    Write-Step "Checking Python installation" $step $totalSteps
    
    $pythonInfo = Get-PythonVersion
    if ($pythonInfo) {
        Write-Success "Python found: $($pythonInfo.Version)"
        Write-Info "Using Python command: $($pythonInfo.Command)"
        $pythonCmd = $pythonInfo.Command
    } else {
        Write-Error "Python 3.11+ is required but not found"
        Write-Info "Please install Python from https://www.python.org/downloads/"
        Write-Info "Make sure to check 'Add Python to PATH' during installation"
        Write-Info ""
        Write-Info "You can also skip this check with -SkipPythonCheck and install Python manually"
        exit 1
    }
    
    # Check Python version
    try {
        $versionOutput = & $pythonCmd --version 2>&1
        if ($versionOutput -match "Python (\d+)\.(\d+)") {
            $major = [int]$matches[1]
            $minor = [int]$matches[2]
            if ($major -lt 3 -or ($major -eq 3 -and $minor -lt 11)) {
                Write-Error "Python 3.11+ is required. Found: $versionOutput"
                exit 1
            }
        }
    } catch {
        Write-Error "Could not determine Python version"
        exit 1
    }
} else {
    Write-Info "Skipping Python check (using 'py' command)"
    $pythonCmd = "py"
    # Verify py command works
    try {
        $null = & $pythonCmd --version 2>&1
        if ($LASTEXITCODE -ne 0) {
            Write-Error "'py' command not available. Please install Python or run without -SkipPythonCheck"
            exit 1
        }
    } catch {
        Write-Error "'py' command not available. Please install Python or run without -SkipPythonCheck"
        exit 1
    }
}

# Step 2: Check Node.js
if (-not $SkipNodeCheck) {
    $step++
    Write-Step "Checking Node.js installation" $step $totalSteps
    
    $nodeVersion = Get-NodeVersion
    if ($nodeVersion) {
        Write-Success "Node.js found: $nodeVersion"
        
        # Check Node.js version (should be 18+)
        if ($nodeVersion -match "v(\d+)") {
            $majorVersion = [int]$matches[1]
            if ($majorVersion -lt 18) {
                Write-Error "Node.js 18+ is required. Found: $nodeVersion"
                exit 1
            }
        }
    } else {
        Write-Error "Node.js 18+ is required but not found"
        Write-Info "Please install Node.js from https://nodejs.org/"
        Write-Info ""
        Write-Info "You can also skip this check with -SkipNodeCheck and install Node.js manually"
        exit 1
    }
} else {
    Write-Info "Skipping Node.js check"
}

# Step 3: Install Python dependencies
$step++
Write-Step "Installing Python dependencies" $step $totalSteps
if (-not (Install-PythonDependencies -PythonCmd $pythonCmd)) {
    Write-Error "Failed to install Python dependencies"
    Write-Info "You can try installing manually: $pythonCmd -m pip install -r requirements.txt"
    exit 1
}

# Step 4: Install Node.js dependencies
$step++
Write-Step "Installing Node.js dependencies" $step $totalSteps
if (-not (Install-NodeDependencies)) {
    Write-Error "Failed to install Node.js dependencies"
    Write-Info "You can try installing manually: npm install"
    exit 1
}

# Build installer if requested
if ($BuildInstaller) {
    Write-Header "Building Installer"
    if (-not (New-Installer)) {
        Write-Error "Failed to build installer"
        exit 1
    }
}

# Final summary
Write-Header "Setup Complete!"
Write-Success "DataWhiz is now ready to use"
Write-Host ""
Write-Info "To run DataWhiz:"
Write-Host "  - Use start.bat or start.ps1" -ForegroundColor Yellow
Write-Host "  - Or run: npm start" -ForegroundColor Yellow
Write-Host ""
Write-Info "To build an installer for distribution:"
Write-Host "  - Run: npm run build" -ForegroundColor Yellow
Write-Host "  - Or: powershell -ExecutionPolicy Bypass -File setup.ps1 -BuildInstaller" -ForegroundColor Yellow
Write-Host ""

