# DataWhiz Installer Build Script
# Creates a distributable Windows installer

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

Write-Header "DataWhiz Installer Builder"

# Check prerequisites
Write-Step "Checking prerequisites" 1 5

# Check Node.js
try {
    $nodeVersion = node --version
    Write-Success "Node.js found: $nodeVersion"
} catch {
    Write-Error "Node.js is required but not found"
    Write-Info "Please install Node.js from https://nodejs.org/"
    exit 1
}

# Check npm
try {
    $npmVersion = npm --version
    Write-Success "npm found: v$npmVersion"
} catch {
    Write-Error "npm is required but not found"
    exit 1
}

# Check electron-builder
Write-Step "Checking electron-builder" 2 5
try {
    $null = npx electron-builder --version 2>&1
    if ($LASTEXITCODE -eq 0) {
        Write-Success "electron-builder is available"
    } else {
        Write-Info "Installing electron-builder..."
        npm install --save-dev electron-builder
    }
} catch {
    Write-Info "Installing electron-builder..."
    npm install --save-dev electron-builder
}

# Check for portable Python
Write-Step "Checking for portable Python" 3 5
$PythonDir = Join-Path $PSScriptRoot "python"
$PythonExe = Join-Path $PythonDir "python.exe"

if (-not (Test-Path $PythonExe)) {
    Write-Info "Portable Python not found. Setting up..."
    Write-Info "Running setup-portable-python.ps1..."
    
    $SetupScript = Join-Path $PSScriptRoot "setup-portable-python.ps1"
    if (Test-Path $SetupScript) {
        & powershell -ExecutionPolicy Bypass -File $SetupScript
        if ($LASTEXITCODE -ne 0) {
            Write-Error "Failed to setup portable Python"
            Write-Info "Please run setup-portable-python.ps1 manually"
            exit 1
        }
    } else {
        Write-Error "setup-portable-python.ps1 not found"
        Write-Info "Please run setup-portable-python.ps1 first to setup portable Python"
        exit 1
    }
} else {
    Write-Success "Portable Python found at: $PythonDir"
}

# Ensure dependencies are installed
Write-Step "Ensuring dependencies are installed" 4 5
if (-not (Test-Path "node_modules")) {
    Write-Info "Installing Node.js dependencies..."
    npm install
    if ($LASTEXITCODE -ne 0) {
        Write-Error "Failed to install dependencies"
        exit 1
    }
} else {
    Write-Success "Node.js dependencies already installed"
}

# Build the installer
Write-Step "Building Windows installer" 5 5
Write-Info "This may take several minutes..."
Write-Info "Building with electron-builder..."

npm run build

if ($LASTEXITCODE -eq 0) {
    Write-Success "Installer built successfully!"
    Write-Host ""
    
    $distPath = Join-Path $PSScriptRoot "dist"
    if (Test-Path $distPath) {
        Write-Info "Installer files:"
        Get-ChildItem $distPath -Filter "*.exe" | ForEach-Object {
            $sizeMB = [math]::Round($_.Length / 1MB, 2)
            Write-Host "  → $($_.Name) ($sizeMB MB)" -ForegroundColor Green
            Write-Host "    Location: $($_.FullName)" -ForegroundColor Gray
        }
        
        Write-Host ""
        Write-Info "The installer can now be distributed to users"
        Write-Info "Users can run the installer to install DataWhiz on their system"
    }
} else {
    Write-Error "Failed to build installer"
    Write-Info "Check the error messages above for details"
    exit 1
}

Write-Host ""
Write-Success "Build process completed!"

