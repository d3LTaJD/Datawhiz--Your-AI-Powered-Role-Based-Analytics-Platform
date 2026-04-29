================================================================================
                    DataWhiz Setup and Installation
================================================================================

This package includes everything you need to install and run DataWhiz.

QUICK START:
------------

1. Run setup.bat (double-click it)
   OR
   Run: npm run setup

2. After setup completes, run: start.bat
   OR
   Run: npm start

That's it! DataWhiz should now be running.

BUILDING AN INSTALLER:
----------------------

To create a Windows installer that can be distributed:

1. Run: npm run build:installer
   OR
   Run: powershell -ExecutionPolicy Bypass -File build-installer.ps1

2. The installer will be in the dist/ folder

REQUIREMENTS:
-------------

- Python 3.11 or higher
- Node.js 18 or higher

If you don't have these, the setup script will tell you where to get them.

FOR MORE INFORMATION:
---------------------

- See INSTALLATION.md for detailed instructions
- See QUICK_START.md for a quick reference
- See README.md for general project information

TROUBLESHOOTING:
----------------

If setup fails:
1. Make sure Python and Node.js are installed
2. Check that they're in your PATH
3. Try running setup.ps1 directly with PowerShell
4. See INSTALLATION.md for detailed troubleshooting

================================================================================


