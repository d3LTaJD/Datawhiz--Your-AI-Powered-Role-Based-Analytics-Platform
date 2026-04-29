# DataWhiz Quick Start Guide

Get DataWhiz up and running in minutes!

## 🚀 Fastest Way to Get Started

### For Developers

1. **Run the setup script:**
   ```bash
   setup.bat
   ```
   Or:
   ```bash
   npm run setup
   ```

2. **Start the application:**
   ```bash
   start.bat
   ```
   Or:
   ```bash
   npm start
   ```

That's it! DataWhiz should now be running.

### For End Users (Installer)

1. **Get the installer:**
   - Download `DataWhiz-X.X.X-Setup.exe` from the releases

2. **Run the installer:**
   - Double-click the installer
   - Follow the installation wizard
   - Choose installation location

3. **Post-installation:**
   - Navigate to installation folder
   - Run: `powershell -ExecutionPolicy Bypass -File post-install.ps1`
   - This installs Python dependencies

4. **Launch:**
   - Use Start Menu shortcut or desktop icon
   - Or run `DataWhiz.exe` from installation folder

## 📋 Prerequisites Check

Before running setup, ensure you have:

- ✅ **Python 3.11+** - Check with: `py --version`
- ✅ **Node.js 18+** - Check with: `node --version`

If missing, install from:
- Python: https://www.python.org/downloads/
- Node.js: https://nodejs.org/

## 🔧 Building an Installer

To create a distributable installer:

```bash
npm run build:installer
```

Or:

```powershell
powershell -ExecutionPolicy Bypass -File build-installer.ps1
```

The installer will be in the `dist/` folder.

## ❓ Need Help?

See [INSTALLATION.md](INSTALLATION.md) for detailed instructions and troubleshooting.


