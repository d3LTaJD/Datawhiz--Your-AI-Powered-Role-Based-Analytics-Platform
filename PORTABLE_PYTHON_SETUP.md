# Portable Python Setup Guide

This guide explains how to set up DataWhiz with embedded Python for a fully offline, standalone installer.

## Overview

DataWhiz now supports **embedded Python** that gets bundled with the installer. This means:
- ✅ No Python installation required for end users
- ✅ No pip installation required
- ✅ Fully offline, standalone application
- ✅ Works like professional software (Power BI, Tableau, etc.)

## Quick Start

### Option 1: Automatic Setup (Recommended)

Simply run the build script - it will automatically set up Python if needed:

```powershell
npm run build:installer
```

The build script will:
1. Check if portable Python exists
2. If not, automatically download and configure it
3. Install all Python dependencies
4. Build the installer with everything bundled

### Option 2: Manual Setup

If you prefer to set up Python manually first:

```powershell
# Step 1: Setup portable Python
powershell -ExecutionPolicy Bypass -File setup-portable-python.ps1

# Step 2: Build installer
npm run build:installer
```

## What Gets Installed

The `setup-portable-python.ps1` script will:

1. **Download Python 3.11.9 embeddable package** (~25MB)
   - Official Python from python.org
   - Windows 64-bit embeddable version

2. **Extract to `/python` folder**
   - Creates `python/python.exe`
   - All Python runtime files

3. **Install pip**
   - Downloads and installs pip
   - Enables site-packages support

4. **Install all dependencies from `requirements.txt`**
   - Flask, pandas, numpy, scikit-learn, plotly, etc.
   - Installed to `python/site-packages/`

## Project Structure After Setup

```
datawhiz_project/
├── python/                    # ← Portable Python (created by setup)
│   ├── python.exe
│   ├── python311.dll
│   ├── site-packages/         # ← All Python packages
│   │   ├── flask/
│   │   ├── pandas/
│   │   ├── numpy/
│   │   └── ...
│   └── ...
├── backend/                    # ← Python backend code
│   ├── app/
│   ├── run.py
│   └── ...
├── main.js                    # ← Electron main process
├── package.json               # ← Build configuration
└── ...
```

## How It Works

### Development Mode

When running in development (`npm start`):
- Uses system Python (from PATH)
- Backend runs from `backend/` folder
- Works exactly as before

### Production Mode (Installer)

When packaged and installed:
- Uses embedded Python from `resources/python/python.exe`
- Backend runs from `resources/backend/`
- Everything is self-contained

### Electron Integration

The `main.js` file automatically:
1. Detects if app is packaged
2. Uses embedded Python if available
3. Falls back to system Python if embedded not found
4. Sets correct paths for backend and uploads

## Building the Installer

### Prerequisites

- Node.js and npm installed
- Internet connection (for first-time Python download)
- PowerShell execution policy allows scripts

### Build Steps

```powershell
# 1. Install Node.js dependencies (if not done)
npm install

# 2. Setup portable Python (automatic or manual)
# Automatic: Just run build
npm run build:installer

# OR Manual:
powershell -ExecutionPolicy Bypass -File setup-portable-python.ps1
npm run build:installer
```

### Build Output

After building, you'll get:
- `dist/DataWhiz-1.0.0-Setup.exe` - Full installer (~150-200MB)
  - Includes Electron frontend
  - Includes embedded Python
  - Includes all Python packages
  - Includes backend code

## Installation Size

- **Python runtime**: ~25MB
- **Python packages**: ~100-150MB
- **Electron**: ~100MB
- **Total installer**: ~200-300MB

This is normal for a fully self-contained application.

## Troubleshooting

### Python Setup Fails

**Issue**: `setup-portable-python.ps1` fails to download Python

**Solution**:
1. Check internet connection
2. Download manually from: https://www.python.org/downloads/windows/
3. Choose "Windows embeddable package (64-bit)"
4. Extract to `python/` folder
5. Run setup script again (it will skip download)

### Dependencies Installation Fails

**Issue**: pip install fails

**Solution**:
```powershell
cd python
.\python.exe -m pip install -r ..\requirements.txt --target .\site-packages
```

### Backend Not Starting in Installed App

**Issue**: App shows "Backend not connected"

**Check**:
1. Open DevTools (if available) or check logs
2. Verify Python exists at: `resources/python/python.exe`
3. Verify backend exists at: `resources/backend/run.py`

**Solution**:
- Rebuild installer ensuring Python is included
- Check `package.json` has `extraResources` configured

### Uploads Folder Not Working

**Issue**: File uploads fail

**Solution**: Already fixed! The backend now uses absolute paths:
- Uploads go to: `backend/uploads/` (relative to backend folder)
- Works in both dev and production

## Advanced Configuration

### Using Different Python Version

Edit `setup-portable-python.ps1`:
```powershell
$PythonVersion = "3.12.0"  # Change version
$PythonUrl = "https://www.python.org/ftp/python/$PythonVersion/python-$PythonVersion-embed-amd64.zip"
```

### Excluding Python from Build (Use System Python)

If you want to use system Python instead:

1. Remove `extraResources` from `package.json`
2. Remove Python check from `build-installer.ps1`
3. Users must install Python 3.11+ manually

**Note**: This is NOT recommended for production distribution.

## Testing the Installer

1. **Build the installer**:
   ```powershell
   npm run build:installer
   ```

2. **Install on a clean machine** (or VM):
   - No Python installation required
   - Just run the Setup.exe

3. **Test the app**:
   - Launch DataWhiz
   - Upload a dataset
   - Verify backend responds

4. **Check backend is running**:
   - Open Task Manager
   - Look for `python.exe` process
   - Should be running on port 5000

## File Changes Summary

### Modified Files

1. **`main.js`**
   - Added embedded Python detection
   - Updated backend path resolution
   - Improved error handling

2. **`package.json`**
   - Added `extraResources` for Python and backend
   - Ensures Python is bundled in installer

3. **`backend/app/__init__.py`**
   - Fixed upload folder path to be absolute
   - Works in both dev and production

4. **`build-installer.ps1`**
   - Added Python setup check
   - Automatically runs setup if needed

### New Files

1. **`setup-portable-python.ps1`**
   - Downloads and configures portable Python
   - Installs all dependencies

2. **`PORTABLE_PYTHON_SETUP.md`** (this file)
   - Complete setup guide

## Next Steps

1. ✅ Run `npm run build:installer`
2. ✅ Test the installer on a clean machine
3. ✅ Distribute `DataWhiz-1.0.0-Setup.exe` to users
4. ✅ Users install and run - no Python needed!

## Support

If you encounter issues:
1. Check this guide
2. Review error messages in console/logs
3. Verify Python setup completed successfully
4. Ensure all files are in correct locations

---

**Congratulations!** Your DataWhiz app is now a fully standalone, professional-grade application! 🎉


