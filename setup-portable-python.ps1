# DataWhiz Portable Python Setup Script
# Downloads and configures embedded Python 3.11 with all dependencies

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

Write-Header "DataWhiz Portable Python Setup"

# Configuration
$PythonVersion = "3.11.9"
$PythonUrl = "https://www.python.org/ftp/python/$PythonVersion/python-$PythonVersion-embed-amd64.zip"
$PythonDir = Join-Path $PSScriptRoot "python"
$PythonZip = Join-Path $PSScriptRoot "python-embed.zip"
$RequirementsFile = Join-Path $PSScriptRoot "requirements.txt"

# Step 1: Check if Python directory already exists
Write-Step "Checking for existing Python installation" 1 5

if (Test-Path $PythonDir) {
    $response = Read-Host "Python directory already exists. Remove and reinstall? (y/N)"
    if ($response -eq 'y' -or $response -eq 'Y') {
        Write-Info "Removing existing Python directory..."
        Remove-Item -Path $PythonDir -Recurse -Force
        Write-Success "Removed existing Python directory"
    } else {
        Write-Info "Using existing Python installation"
        $skipDownload = $true
    }
} else {
    $skipDownload = $false
}

# Step 2: Download Python embeddable package
if (-not $skipDownload) {
    Write-Step "Downloading Python $PythonVersion embeddable package" 2 5
    Write-Info "This may take a few minutes..."
    
    try {
        $ProgressPreference = 'SilentlyContinue'
        Invoke-WebRequest -Uri $PythonUrl -OutFile $PythonZip -UseBasicParsing
        Write-Success "Downloaded Python embeddable package"
    } catch {
        Write-Error "Failed to download Python: $_"
        Write-Info "Please download manually from: $PythonUrl"
        Write-Info "Extract to: $PythonDir"
        exit 1
    }
    
    # Step 3: Extract Python
    Write-Step "Extracting Python" 3 5
    try {
        Expand-Archive -Path $PythonZip -DestinationPath $PythonDir -Force
        Write-Success "Extracted Python to $PythonDir"
        
        # Clean up zip file
        Remove-Item -Path $PythonZip -Force
        Write-Info "Cleaned up download file"
    } catch {
        Write-Error "Failed to extract Python: $_"
        exit 1
    }
} else {
    Write-Step "Skipping download (using existing installation)" 2 5
    Write-Step "Skipping extraction (using existing installation)" 3 5
}

# Step 4: Setup pip
Write-Step "Setting up pip" 4 5

$PythonExe = Join-Path $PythonDir "python.exe"
if (-not (Test-Path $PythonExe)) {
    Write-Error "Python executable not found at: $PythonExe"
    exit 1
}

try {
    # Enable pip by uncommenting import in python311._pth
    $PthFile = Join-Path $PythonDir "python311._pth"
    if (Test-Path $PthFile) {
        $content = Get-Content $PthFile -Raw
        # Uncomment import site if commented
        $content = $content -replace '#import site', 'import site'
        Set-Content -Path $PthFile -Value $content -NoNewline
        Write-Success "Enabled site-packages in python311._pth"
    }
    
    # Download get-pip.py
    $GetPipUrl = "https://bootstrap.pypa.io/get-pip.py"
    $GetPipFile = Join-Path $PythonDir "get-pip.py"
    
    Write-Info "Downloading get-pip.py..."
    Invoke-WebRequest -Uri $GetPipUrl -OutFile $GetPipFile -UseBasicParsing
    
    # Install pip
    Write-Info "Installing pip..."
    & $PythonExe $GetPipFile --no-warn-script-location
    if ($LASTEXITCODE -ne 0) {
        throw "pip installation failed"
    }
    
    # Clean up get-pip.py
    Remove-Item -Path $GetPipFile -Force
    
    Write-Success "pip installed successfully"
} catch {
    Write-Error "Failed to setup pip: $_"
    Write-Info "You may need to install pip manually"
    exit 1
}

# Step 5: Install Python dependencies
Write-Step "Installing Python dependencies" 5 5

if (-not (Test-Path $RequirementsFile)) {
    Write-Error "requirements.txt not found at: $RequirementsFile"
    exit 1
}

try {
    Write-Info "Installing packages from requirements.txt..."
    Write-Info "This may take several minutes..."
    
    $SitePackages = Join-Path $PythonDir "site-packages"
    if (-not (Test-Path $SitePackages)) {
        New-Item -ItemType Directory -Path $SitePackages -Force | Out-Null
    }
    
    # Install dependencies to site-packages directory
    & $PythonExe -m pip install -r $RequirementsFile --target $SitePackages --no-warn-script-location --quiet
    
    if ($LASTEXITCODE -ne 0) {
        throw "Dependency installation failed"
    }
    
    Write-Success "All Python dependencies installed successfully"
    
    # Show installed packages
    Write-Info "Installed packages:"
    & $PythonExe -m pip list --path $SitePackages | ForEach-Object {
        Write-Host "  $_" -ForegroundColor Gray
    }
} catch {
    Write-Error "Failed to install dependencies: $_"
    Write-Info "You may need to install dependencies manually:"
    Write-Info "  cd $PythonDir"
    Write-Info "  .\python.exe -m pip install -r ..\requirements.txt --target .\site-packages"
    exit 1
}

Write-Host ""
Write-Success "Portable Python setup completed successfully!"
Write-Host ""
Write-Info "Python location: $PythonDir"
Write-Info "Python executable: $PythonExe"
Write-Info "Site-packages: $SitePackages"
Write-Host ""
Write-Info "You can now build the installer with: npm run build:installer"
Write-Host ""


