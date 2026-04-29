# DataWhiz Installation Guide

This guide explains how to install and set up DataWhiz on your system, whether you're a developer or an end user.

## Table of Contents

1. [Prerequisites](#prerequisites)
2. [Quick Setup (Recommended)](#quick-setup-recommended)
3. [Manual Setup](#manual-setup)
4. [Building an Installer](#building-an-installer)
5. [Installing from a Built Installer](#installing-from-a-built-installer)
6. [Troubleshooting](#troubleshooting)

## Prerequisites

Before installing DataWhiz, ensure you have:

- **Python 3.11 or higher** - [Download Python](https://www.python.org/downloads/)
  - During installation, check "Add Python to PATH"
  - Verify installation: `py --version` (preferred on Windows) or `python --version`

- **Node.js 18 or higher** - [Download Node.js](https://nodejs.org/)
  - This includes npm (Node Package Manager)
  - Verify installation: `node --version` and `npm --version`

- **Windows 10/11** (for Windows installer)
  - PowerShell 5.1 or higher (usually pre-installed)

## Quick Setup (Recommended)

The easiest way to set up DataWhiz is using the automated setup script:

### Option 1: Using Batch File (Windows)

1. Double-click `setup.bat`
2. Follow the on-screen instructions
3. The script will:
   - Check for Python and Node.js
   - Install Python dependencies
   - Install Node.js dependencies
   - Verify everything is ready

### Option 2: Using PowerShell

```powershell
powershell -ExecutionPolicy Bypass -File setup.ps1
```

### Option 3: Using npm

```bash
npm run setup
```

## Manual Setup

If you prefer to set up manually or the automated script doesn't work:

### Step 1: Install Python Dependencies

```bash
# Using Python Launcher 'py' (recommended on Windows)
py -m pip install --upgrade pip
py -m pip install -r requirements.txt

# Alternative: using python command (if py is not available)
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
```

### Step 2: Install Node.js Dependencies

```bash
npm install
```

### Step 3: Verify Installation

```bash
# Test Python backend
py backend/run.py

# In another terminal, test Electron frontend
npm start
```

## Building an Installer

To create a distributable Windows installer that can be installed on any system:

### Option 1: Using Build Script

```powershell
powershell -ExecutionPolicy Bypass -File build-installer.ps1
```

### Option 2: Using npm

```bash
npm run build:installer
```

### Option 3: Using Setup Script with Build

```powershell
powershell -ExecutionPolicy Bypass -File setup.ps1 -BuildInstaller
```

The installer will be created in the `dist/` folder with a name like:
- `DataWhiz-1.0.0-Setup.exe`

## Installing from a Built Installer

If you have received a DataWhiz installer file (`.exe`):

### Step 1: Run the Installer

1. Double-click `DataWhiz-X.X.X-Setup.exe`
2. Follow the installation wizard
3. Choose installation directory (default: `C:\Program Files\DataWhiz`)
4. Select whether to create desktop and Start Menu shortcuts

### Step 2: Post-Installation Setup

After installation, you need to set up Python dependencies:

1. Navigate to the installation directory
2. Run the post-install script:
   ```powershell
   powershell -ExecutionPolicy Bypass -File post-install.ps1
   ```

Or manually install Python dependencies:
```bash
cd "C:\Program Files\DataWhiz"
py -m pip install -r requirements.txt
```

### Step 3: Run DataWhiz

- **From Start Menu**: Search for "DataWhiz" and click the shortcut
- **From Desktop**: Double-click the DataWhiz shortcut (if created)
- **From Command Line**: Navigate to installation directory and run `DataWhiz.exe`

## Running DataWhiz

### Development Mode

```bash
# Start backend and frontend together
start.bat

# Or separately:
# Terminal 1: Backend
py backend/run.py

# Terminal 2: Frontend
npm start
```

### Production Mode (After Installation)

Simply launch DataWhiz from the Start Menu or desktop shortcut. The application will automatically:
- Start the Python backend
- Launch the Electron frontend
- Connect them together

## Troubleshooting

### Python Not Found

**Error**: `Python not found` or `py is not recognized`

**Solutions**:
1. Install Python from [python.org](https://www.python.org/downloads/)
2. During installation, check "Add Python to PATH"
3. Restart your terminal/command prompt
4. Verify: `py --version` (this is the preferred command on Windows)

### Node.js Not Found

**Error**: `node is not recognized` or `npm is not recognized`

**Solutions**:
1. Install Node.js from [nodejs.org](https://nodejs.org/)
2. Restart your terminal/command prompt
3. Verify: `node --version` and `npm --version`

### Python Dependencies Installation Fails

**Error**: `pip install` fails or packages not found

**Solutions**:
1. Upgrade pip using 'py': `py -m pip install --upgrade pip`
2. Use specific Python version: `py -3.11 -m pip install -r requirements.txt`
3. Check internet connection
4. Try installing packages individually to identify the problematic package

### Backend Won't Start

**Error**: Backend process exits or connection refused

**Solutions**:
1. Check if port 5000 is available: `netstat -ano | findstr :5000`
2. Verify Python dependencies are installed
3. Check backend logs in the console
4. Try running backend manually: `py backend/run.py`

### Electron App Won't Launch

**Error**: Application crashes or doesn't start

**Solutions**:
1. Verify Node.js dependencies: `npm install`
2. Check for error messages in the console
3. Try running in dev mode: `npm run dev`
4. Clear Electron cache (if needed): Delete `%APPDATA%\DataWhiz`

### Installer Build Fails

**Error**: `electron-builder` fails or missing files

**Solutions**:
1. Ensure all dependencies are installed: `npm install`
2. Check that `assets/icon.ico` exists
3. Verify `package.json` is valid
4. Try cleaning and rebuilding: 
   ```bash
   npm run build:unpacked
   npm run build
   ```

### Permission Errors

**Error**: Access denied or permission errors

**Solutions**:
1. Run PowerShell/Command Prompt as Administrator
2. Check folder permissions
3. For installation, ensure you have admin rights
4. Try installing to a user directory instead of Program Files

## System Requirements

- **OS**: Windows 10/11 (64-bit)
- **RAM**: 4 GB minimum, 8 GB recommended
- **Disk Space**: 500 MB for application + 200 MB for dependencies
- **Python**: 3.11 or higher
- **Node.js**: 18 or higher

## Uninstallation

### From Installed Application

1. Go to Windows Settings → Apps
2. Find "DataWhiz"
3. Click "Uninstall"

### Manual Uninstallation

1. Delete the installation directory (default: `C:\Program Files\DataWhiz`)
2. Delete shortcuts from Desktop and Start Menu
3. (Optional) Delete user data: `%APPDATA%\DataWhiz`

## Getting Help

If you encounter issues not covered here:

1. Check the console output for error messages
2. Review the logs in the application directory
3. Ensure all prerequisites are correctly installed
4. Try running components manually to isolate the issue

## Next Steps

After installation:

1. **Upload Data**: Use the upload feature to import your datasets
2. **Explore Dashboards**: Check out the business, finance, and healthcare analytics
3. **Process Data**: Clean, transform, and analyze your data
4. **Visualize**: Create interactive charts and visualizations

Enjoy using DataWhiz!

