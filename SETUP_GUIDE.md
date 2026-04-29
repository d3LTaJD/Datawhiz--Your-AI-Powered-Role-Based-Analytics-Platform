# DataWhiz Setup System - Complete Guide

This document explains the complete setup system created for DataWhiz, allowing it to be installed and run anywhere.

## 📦 What Was Created

### Setup Scripts

1. **`setup.ps1`** - Main PowerShell setup script
   - Checks for Python 3.11+ and Node.js 18+
   - Installs Python dependencies from `requirements.txt`
   - Installs Node.js dependencies via `npm install`
   - Optional: Builds installer after setup
   - Usage: `powershell -ExecutionPolicy Bypass -File setup.ps1`

2. **`setup.bat`** - Windows batch wrapper
   - Simple double-click setup
   - Calls `setup.ps1` with proper execution policy
   - Usage: Double-click or run from command line

3. **`build-installer.ps1`** - Installer builder script
   - Creates distributable Windows installer
   - Uses electron-builder to package the app
   - Creates NSIS installer in `dist/` folder
   - Usage: `powershell -ExecutionPolicy Bypass -File build-installer.ps1`

4. **`post-install.ps1`** - Post-installation setup
   - Runs after installer completes
   - Sets up Python environment
   - Installs Python dependencies
   - Usage: Run manually after installation

### Documentation

1. **`INSTALLATION.md`** - Comprehensive installation guide
   - Prerequisites
   - Quick setup instructions
   - Manual setup steps
   - Building installer
   - Installing from installer
   - Troubleshooting guide

2. **`QUICK_START.md`** - Quick reference guide
   - Fastest way to get started
   - Prerequisites check
   - Building installer
   - Links to detailed docs

3. **`SETUP_README.txt`** - Plain text quick reference
   - Simple instructions
   - No formatting required
   - Easy to read in any text editor

### Updated Files

1. **`package.json`** - Added new scripts:
   - `npm run setup` - Run setup script
   - `npm run setup:installer` - Setup + build installer
   - `npm run build:installer` - Build installer only
   - Enhanced NSIS configuration

2. **`README.md`** - Updated with:
   - Quick installation section
   - Building installer instructions
   - Links to detailed documentation

## 🚀 How to Use

### For Developers (Setting Up Locally)

1. **Quick Setup:**
   ```bash
   setup.bat
   ```
   Or:
   ```bash
   npm run setup
   ```

2. **Run the app:**
   ```bash
   start.bat
   ```
   Or:
   ```bash
   npm start
   ```

### For Creating Distributable Installer

1. **Build installer:**
   ```bash
   npm run build:installer
   ```
   Or:
   ```powershell
   powershell -ExecutionPolicy Bypass -File build-installer.ps1
   ```

2. **Find installer:**
   - Location: `dist/DataWhiz-1.0.0-Setup.exe`
   - This can be distributed to end users

### For End Users (Installing from Installer)

1. **Run installer:**
   - Double-click `DataWhiz-X.X.X-Setup.exe`
   - Follow installation wizard
   - Choose installation location

2. **Post-installation:**
   - Navigate to installation folder
   - Run: `powershell -ExecutionPolicy Bypass -File post-install.ps1`
   - This installs Python dependencies

3. **Launch:**
   - Use Start Menu shortcut
   - Or desktop icon
   - Or run `DataWhiz.exe` directly

## 📋 Setup Script Features

### `setup.ps1` Options

- `-SkipPythonCheck` - Skip Python installation check
- `-SkipNodeCheck` - Skip Node.js installation check
- `-BuildInstaller` - Build installer after setup
- `-Help` - Show help message

### Example Usage

```powershell
# Basic setup
powershell -ExecutionPolicy Bypass -File setup.ps1

# Setup and build installer
powershell -ExecutionPolicy Bypass -File setup.ps1 -BuildInstaller

# Skip checks (if you know prerequisites are installed)
powershell -ExecutionPolicy Bypass -File setup.ps1 -SkipPythonCheck -SkipNodeCheck
```

## 🔧 Installer Configuration

The installer is configured in `package.json` under the `build.nsis` section:

- **Type**: NSIS (Nullsoft Scriptable Install System)
- **Features**:
  - Custom installation directory
  - Desktop shortcut
  - Start Menu shortcut
  - Uninstaller included
  - Custom icon support

### Installer Output

- **Location**: `dist/` folder
- **Name**: `DataWhiz-{version}-Setup.exe`
- **Size**: ~100-200 MB (includes Electron runtime)

## 🎯 Workflow Summary

### Development Workflow

```
1. Clone repository
2. Run setup.bat (or npm run setup)
3. Run start.bat (or npm start)
4. Develop and test
```

### Distribution Workflow

```
1. Ensure code is ready
2. Run npm run build:installer
3. Test installer on clean system
4. Distribute DataWhiz-X.X.X-Setup.exe
5. Users install and run post-install.ps1
```

## ⚠️ Important Notes

1. **Python Dependencies**: The installer doesn't bundle Python. Users must have Python 3.11+ installed and run `post-install.ps1` after installation.

2. **Node.js Dependencies**: The installer includes all Node.js dependencies, so users don't need Node.js installed.

3. **Backend Location**: The backend is unpacked from ASAR during installation, so Python can access it.

4. **Port 5000**: Ensure port 5000 is available, or modify the backend port in `backend/run.py`.

## 🐛 Troubleshooting

### Setup Script Issues

- **PowerShell Execution Policy**: Use `-ExecutionPolicy Bypass` flag
- **Python Not Found**: Install Python and add to PATH
- **Node.js Not Found**: Install Node.js from nodejs.org
- **Dependencies Fail**: Check internet connection and try again

### Installer Issues

- **Build Fails**: Ensure all dependencies are installed (`npm install`)
- **Missing Files**: Check that `assets/icon.ico` exists
- **Size Too Large**: Normal for Electron apps (includes Chromium)

### Runtime Issues

- **Backend Won't Start**: Check Python installation and dependencies
- **Port Already in Use**: Change port in `backend/run.py`
- **Missing Dependencies**: Run `post-install.ps1` again

## 📚 Additional Resources

- **Detailed Installation**: See `INSTALLATION.md`
- **Quick Start**: See `QUICK_START.md`
- **Project Overview**: See `README.md`

## ✅ Checklist for Distribution

Before distributing the installer:

- [ ] Test installer on clean Windows system
- [ ] Verify Python dependencies install correctly
- [ ] Test application launch and functionality
- [ ] Verify shortcuts are created
- [ ] Test uninstallation
- [ ] Update version number in `package.json`
- [ ] Create release notes
- [ ] Test on Windows 10 and Windows 11

## 🎉 Success!

You now have a complete setup system that allows DataWhiz to be:
- ✅ Installed on any Windows system
- ✅ Distributed as a single installer file
- ✅ Set up automatically with one command
- ✅ Run without manual configuration

The setup system handles all the complexity, making it easy for both developers and end users to get DataWhiz running!


