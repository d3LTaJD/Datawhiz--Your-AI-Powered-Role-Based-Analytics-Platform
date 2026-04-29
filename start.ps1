Write-Host "========================================" -ForegroundColor Cyan
Write-Host "   DataWhiz - Professional Analytics" -ForegroundColor Cyan
Write-Host "========================================" -ForegroundColor Cyan
Write-Host ""

Write-Host "Starting DataWhiz..." -ForegroundColor Green
Write-Host ""

Write-Host "[1/2] Starting Python backend..." -ForegroundColor Yellow

# Try multiple Python commands
$pythonCommands = @('py', 'python', 'python3', 'Python', 'python.exe', 'Python.exe', 'python3.exe')
$pythonCmd = $null

foreach ($cmd in $pythonCommands) {
    try {
        $null = & $cmd --version 2>&1
        if ($LASTEXITCODE -eq 0) {
            $pythonCmd = $cmd
            Write-Host "Using Python command: $pythonCmd" -ForegroundColor Green
            break
        }
    } catch {
        continue
    }
}

if (-not $pythonCmd) {
    Write-Host "ERROR: Python not found! Please install Python 3.11+" -ForegroundColor Red
    Write-Host "Tried: $($pythonCommands -join ', ')" -ForegroundColor Yellow
    Read-Host "Press Enter to continue"
    exit 1
}

Start-Process -FilePath $pythonCmd -ArgumentList "backend/run.py" -WindowStyle Normal

Write-Host "[2/2] Starting Electron frontend..." -ForegroundColor Yellow
Write-Host "Please wait for the backend to start..." -ForegroundColor Yellow
Start-Sleep -Seconds 3

Write-Host "Starting Electron application..." -ForegroundColor Green
npx electron .

Write-Host ""
Write-Host "DataWhiz is now running!" -ForegroundColor Green
Write-Host ""
Read-Host "Press Enter to continue"
