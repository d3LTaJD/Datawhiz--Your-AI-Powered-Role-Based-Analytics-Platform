const { app, BrowserWindow, Menu, dialog, ipcMain } = require('electron');
const path = require('path');
const { spawn } = require('child_process');
const fs = require('fs');
const { checkPythonDependencies, installPythonDependencies } = require('./check-dependencies');

let mainWindow;
let splashWindow;
let splashStartTime = null;
let backendProcess = null;
let appIsQuiting = false;

// Development/Debug mode detection
const isDevelopment = process.argv.includes('--dev') || !app.isPackaged;

// Log mode on startup
if (isDevelopment) {
  console.log('='.repeat(50));
  console.log('DataWhiz - DEVELOPMENT MODE');
  console.log('='.repeat(50));
  console.log('Debug logging: ENABLED');
  console.log('DevTools: Will open with --dev flag');
  console.log('='.repeat(50));
}

function createMenu() {
  const template = [
    {
      label: 'File',
      submenu: [
        {
          label: 'New',
          accelerator: 'CmdOrCtrl+N',
          click: () => {
            // Handle new file
          }
        },
        {
          label: 'Open',
          accelerator: 'CmdOrCtrl+O',
          click: () => {
            // Handle open file
          }
        },
        { type: 'separator' },
        {
          label: 'Exit',
          accelerator: process.platform === 'darwin' ? 'Cmd+Q' : 'Ctrl+Q',
          click: () => {
            app.quit();
          }
        }
      ]
    },
    {
      label: 'Edit',
      submenu: [
        { role: 'undo', label: 'Undo' },
        { role: 'redo', label: 'Redo' },
        { type: 'separator' },
        { role: 'cut', label: 'Cut' },
        { role: 'copy', label: 'Copy' },
        { role: 'paste', label: 'Paste' },
        { role: 'selectAll', label: 'Select All' }
      ]
    },
    {
      label: 'View',
      submenu: [
        { role: 'reload', label: 'Reload' },
        { role: 'forceReload', label: 'Force Reload' },
        { type: 'separator' },
        { role: 'resetZoom', label: 'Actual Size' },
        { role: 'zoomIn', label: 'Zoom In' },
        { role: 'zoomOut', label: 'Zoom Out' },
        { type: 'separator' },
        { role: 'togglefullscreen', label: 'Toggle Full Screen' }
      ]
    },
    {
      label: 'Window',
      submenu: [
        { role: 'minimize', label: 'Minimize' },
        { role: 'close', label: 'Close' }
      ]
    },
    {
      label: 'Help',
      submenu: [
        {
          label: 'About DataWhiz',
          click: () => {
            dialog.showMessageBox(mainWindow, {
              type: 'info',
              title: 'About DataWhiz',
              message: 'DataWhiz - Professional Data Analytics Platform',
              detail: 'A modern desktop application for data science and analytics.\n\n' +
                      'Version: 1.0.0\n' +
                      'Build Date: 2025\n\n' +
                      'Technology Stack:\n' +
                      '• Frontend: Electron + HTML/CSS/JavaScript\n' +
                      '• Backend: Python Flask API\n' +
                      '• Data Processing: Pandas, NumPy\n' +
                      '• Visualization: Plotly\n' +
                      '• Machine Learning: Scikit-learn\n\n' +
                      'License: MIT License\n' +
                      'Built for professional data analytics.',
              buttons: ['OK']
            });
          }
        }
      ]
    }
  ];

  const menu = Menu.buildFromTemplate(template);
  Menu.setApplicationMenu(menu);
}

function createSplashWindow() {
  // Create splash screen window
  const iconPath = path.join(__dirname, 'mind-map.png');
  splashWindow = new BrowserWindow({
    width: 450,
    height: 580,
    frame: false,
    transparent: false,
    alwaysOnTop: true,
    webPreferences: {
      nodeIntegration: false,
      contextIsolation: true,
      preload: path.join(__dirname, 'preload.js')
    },
    resizable: false,
    show: false,
    title: 'DataWhiz - Loading',
    backgroundColor: '#0d1117',
    icon: iconPath,
    skipTaskbar: true
  });
  
  // Ensure splash window icon is set
  splashWindow.setIcon(iconPath);

  // Load splash screen
  splashWindow.loadFile('splash.html');

  // Show splash screen when ready
  splashWindow.once('ready-to-show', () => {
    splashWindow.show();
    splashStartTime = Date.now(); // Track when splash screen is shown
  });
}

function createWindow() {
  // Create the browser window
  const iconPath = path.join(__dirname, 'mind-map.png');
  mainWindow = new BrowserWindow({
    width: 1200,
    height: 800,
    webPreferences: {
      nodeIntegration: false,
      contextIsolation: true,
      preload: path.join(__dirname, 'preload.js'),
      spellcheck: false
    },
    icon: iconPath,
    show: false,
    title: 'DataWhiz - Professional Analytics',
    autoHideMenuBar: false
  });
  
  // Ensure icon is set properly on all platforms
  mainWindow.setIcon(iconPath);
  
  // Show Electron menu on all platforms
  mainWindow.setMenuBarVisibility(true);

  // Load the app
  mainWindow.loadFile('index.html');

  // Show window when ready and close splash screen
  mainWindow.once('ready-to-show', () => {
    // Minimum display time for splash screen (8 seconds)
    const minDisplayTime = 8000;
    
    const checkAndClose = () => {
      if (splashStartTime) {
        const elapsed = Date.now() - splashStartTime;
        const remainingTime = Math.max(0, minDisplayTime - elapsed);
        
        setTimeout(() => {
          if (splashWindow) {
            // Trigger fade-out animation in splash screen
            splashWindow.webContents.executeJavaScript(`
              document.getElementById('splashBox').classList.add('fade-out');
            `);
            
            // Close splash after fade animation completes
            setTimeout(() => {
              if (splashWindow) {
                splashWindow.close();
                splashWindow = null;
              }
              // Fade-in main window
              mainWindow.setOpacity(0);
              mainWindow.show();
              mainWindow.focus();
              
              // Fade in effect
              let opacity = 0;
              const fadeInterval = setInterval(() => {
                opacity += 0.1;
                if (opacity >= 1) {
                  mainWindow.setOpacity(1);
                  clearInterval(fadeInterval);
                } else {
                  mainWindow.setOpacity(opacity);
                }
              }, 30);
            }, 500); // Wait for fade-out animation (0.5s)
          } else {
            mainWindow.show();
            mainWindow.focus();
          }
        }, remainingTime);
      } else {
        // If splash hasn't shown yet, wait a bit and check again
        setTimeout(checkAndClose, 100);
      }
    };
    
    checkAndClose();
  });

  // Open DevTools in development
  if (process.argv.includes('--dev')) {
    mainWindow.webContents.openDevTools();
  }
}

// Function to detect available Python command by testing them
async function detectPythonCommand() {
  const pythonCommands = process.platform === 'win32'
    ? ['py', 'python', 'python3', 'Python', 'python.exe', 'Python.exe', 'python3.exe']
    : ['python3', 'python', 'python3.11', 'python3.12', 'python3.10'];
  
  for (const cmd of pythonCommands) {
    try {
      // Test if command exists and works
      const testProcess = spawn(cmd, ['--version'], {
        stdio: 'pipe',
        shell: false
      });
      
      await new Promise((resolve, reject) => {
        testProcess.on('close', (code) => {
          if (code === 0) {
            resolve();
          } else {
            reject(new Error(`Command failed with code ${code}`));
          }
        });
        testProcess.on('error', reject);
        // Timeout after 2 seconds
        setTimeout(() => {
          testProcess.kill();
          reject(new Error('Timeout'));
        }, 2000);
      });
      
      // If we get here, the command works
      if (isDevelopment) {
        console.log(`Found working Python command: ${cmd}`);
      }
      return cmd;
    } catch (error) {
      // Try next command
      continue;
    }
  }
  
  // If no command worked, return the first one as fallback
  return pythonCommands[0];
}

// Function to start the Python backend
async function startBackend() {
  // Get the app path - works for both development, packaged, and installed apps
  let appPath;
  let backendPath;
  let pythonExe;
  
  if (app.isPackaged) {
    // For packaged/installed app: use embedded Python from resourcesPath
    const resourcesPython = path.join(process.resourcesPath, 'python', 'python.exe');
    const resourcesBackend = path.join(process.resourcesPath, 'backend');
    
    // Check if embedded Python exists
    if (fs.existsSync(resourcesPython)) {
      pythonExe = resourcesPython;
      backendPath = resourcesBackend;
      appPath = process.resourcesPath;
      
      if (isDevelopment) {
        console.log('Using embedded Python from resources:', pythonExe);
        console.log('Using backend from resources:', backendPath);
      }
    } else {
      // Fallback: try unpacked location
      const unpackedBackend = path.join(process.resourcesPath, 'app.asar.unpacked', 'backend');
      if (fs.existsSync(unpackedBackend)) {
        backendPath = unpackedBackend;
        appPath = path.dirname(backendPath);
      } else {
        backendPath = resourcesBackend;
        appPath = process.resourcesPath;
      }
      
      // Fallback to system Python if embedded not found
      pythonExe = null;
    }
  } else {
    // For development: use system Python
    backendPath = path.join(__dirname, 'backend');
    appPath = __dirname;
    pythonExe = null; // Will use system Python
  }
  
  // Verify backend exists
  if (!fs.existsSync(backendPath)) {
    console.error('Backend not found at:', backendPath);
    dialog.showErrorBox(
      'Backend Error',
      `Python backend folder not found.\n\n` +
      `Expected location: ${backendPath}\n\n` +
      `Please ensure the backend folder is properly installed.`
    );
    return;
  }
  
  if (isDevelopment) {
    console.log('Found backend at:', backendPath);
  }
  
  const runScript = path.join(backendPath, 'run.py');
  const appScript = path.join(backendPath, 'app.py');
  
  // Check which script exists
  let scriptToRun = fs.existsSync(runScript) ? runScript : appScript;
  
  if (!fs.existsSync(scriptToRun)) {
    console.error('Backend script not found:', scriptToRun);
    dialog.showErrorBox(
      'Backend Error',
      `Python backend script not found at:\n${scriptToRun}\n\nPlease ensure the backend folder is properly installed.`
    );
    return;
  }

  // Determine Python command
  let pythonCmd;
  if (pythonExe && fs.existsSync(pythonExe)) {
    // Use embedded Python
    pythonCmd = pythonExe;
    if (isDevelopment) {
      console.log('Using embedded Python:', pythonCmd);
    }
  } else {
    // Detect available system Python command
    pythonCmd = await detectPythonCommand();
    
    if (app.isPackaged) {
      // In packaged app, embedded Python should exist - show warning
      console.warn('Embedded Python not found, falling back to system Python');
      dialog.showMessageBox(mainWindow || BrowserWindow.getFocusedWindow() || null, {
        type: 'warning',
        title: 'Python Not Found',
        message: 'Embedded Python not found. Using system Python.',
        detail: `The app will try to use system Python (${pythonCmd}).\n\n` +
                `If this fails, please ensure Python 3.11+ is installed.`
      });
    }
  }

  // Check if Python dependencies are installed (only for system Python, not embedded)
  // If using embedded Python, dependencies are already installed in site-packages
  if (app.isPackaged && !isDevelopment && (!pythonExe || !fs.existsSync(pythonExe))) {
    // Only check dependencies if using system Python (embedded Python has packages pre-installed)
    try {
      const depsCheck = await checkPythonDependencies(backendPath, pythonCmd);
      if (!depsCheck.installed) {
        console.log('Python dependencies not installed. Attempting to install...');
        const installResult = await dialog.showMessageBox(mainWindow || BrowserWindow.getFocusedWindow() || null, {
          type: 'question',
          title: 'Python Dependencies Required',
          message: 'Python dependencies are not installed.',
          detail: 'DataWhiz needs to install Python packages (Flask, pandas, etc.) to run.\n\n' +
                  'This will run: py -m pip install -r requirements.txt\n\n' +
                  'Click "Yes" to install now, or "No" to install manually later.',
          buttons: ['Yes, Install Now', 'No, I\'ll Install Later'],
          defaultId: 0,
          cancelId: 1
        });

        if (installResult.response === 0) {
          try {
            await installPythonDependencies(backendPath, pythonCmd);
            console.log('Python dependencies installed successfully');
            dialog.showMessageBox(mainWindow || BrowserWindow.getFocusedWindow() || null, {
              type: 'info',
              title: 'Installation Complete',
              message: 'Python dependencies installed successfully!',
              detail: 'The application will now start the backend.'
            });
          } catch (installError) {
            console.error('Failed to install dependencies:', installError);
            dialog.showErrorBox(
              'Installation Failed',
              `Failed to install Python dependencies:\n\n${installError.message}\n\n` +
              `Please install manually:\n` +
              `1. Open Command Prompt as Administrator\n` +
              `2. Navigate to: ${appPath}\n` +
              `3. Run: py -m pip install -r requirements.txt\n\n` +
              `Or run: powershell -ExecutionPolicy Bypass -File post-install.ps1`
            );
            return;
          }
        } else {
          dialog.showMessageBox(mainWindow || BrowserWindow.getFocusedWindow() || null, {
            type: 'warning',
            title: 'Dependencies Not Installed',
            message: 'Python dependencies are required.',
            detail: `Please install Python dependencies manually:\n\n` +
                    `1. Open Command Prompt\n` +
                    `2. Navigate to: ${appPath}\n` +
                    `3. Run: py -m pip install -r requirements.txt\n\n` +
                    `Or run: powershell -ExecutionPolicy Bypass -File post-install.ps1\n\n` +
                    `The application will attempt to start, but may not work correctly.`
          });
        }
      }
    } catch (checkError) {
      console.error('Error checking dependencies:', checkError);
      // Continue anyway - might work if dependencies are installed
    }
  } else if (pythonExe && fs.existsSync(pythonExe)) {
    // Using embedded Python - dependencies are already installed, skip check
    if (isDevelopment) {
      console.log('Using embedded Python - dependencies already installed, skipping check');
    }
  }
  
  // Try to find Python in common locations or PATH
  const requirementsPath = path.join(appPath, 'requirements.txt');
  if (fs.existsSync(requirementsPath)) {
    if (isDevelopment) {
      console.log('Found requirements.txt, backend should work');
    }
  }
  
  if (isDevelopment) {
    console.log('Starting Python backend:', scriptToRun);
    console.log('Backend path:', backendPath);
    console.log('Python command:', pythonCmd);
    if (pythonExe && fs.existsSync(pythonExe)) {
      console.log('Using embedded Python from resources');
    } else {
      const fallbackCommands = process.platform === 'win32' 
        ? ['py', 'python', 'python3', 'Python', 'python.exe', 'Python.exe', 'python3.exe']
        : ['python3', 'python', 'python3.11', 'python3.12', 'python3.10'];
      console.log('Using system Python, fallback commands:', fallbackCommands.join(', '));
    }
  }
  
  // Start the backend process
  const spawnOptions = {
    cwd: backendPath,
    stdio: ['ignore', 'pipe', 'pipe'],
    shell: false, // Use shell: false for better control with embedded Python
    env: {
      ...process.env,
      PYTHONUNBUFFERED: '1',
      FLASK_DEBUG: isDevelopment ? 'true' : 'false',  // Enable Flask debug mode in development
      // Set PYTHONPATH to include site-packages if using embedded Python
      ...(pythonExe && fs.existsSync(pythonExe) ? {
        PYTHONPATH: path.join(process.resourcesPath, 'python', 'site-packages')
      } : {})
    }
  };
  
  // Use script path directly (no quoting needed with shell: false)
  const scriptPath = scriptToRun;
  
  if (isDevelopment) {
    console.log('Starting backend with:', pythonCmd, scriptPath);
    console.log('Working directory:', backendPath);
  }
  
  // Start the backend process
  backendProcess = spawn(pythonCmd, [scriptPath], spawnOptions);

  // Track backend process state
  let backendStarted = false;
  let backendReady = false;
  let lastOutputTime = Date.now();

  // Monitor process health - always log health status
  const healthCheckInterval = setInterval(() => {
    if (backendProcess && !backendProcess.killed) {
      const timeSinceLastOutput = Date.now() - lastOutputTime;
      if (timeSinceLastOutput > 30000) {
        // Log if no output for 30 seconds (but process still alive)
        console.log(`[Backend Health] Process alive, last output ${Math.floor(timeSinceLastOutput / 1000)}s ago`);
      }
    } else {
      clearInterval(healthCheckInterval);
    }
  }, 10000); // Check every 10 seconds

  // Log ALL backend output - show everything for debugging
  backendProcess.stdout.on('data', (data) => {
    const output = data.toString();
    lastOutputTime = Date.now();
    
    // ALWAYS log all backend output - no filtering
    console.log(`Backend: ${output}`);
    
    // Check if backend started successfully
    if ((output.includes('Running on') || output.includes('Starting DataWhiz Backend') || output.includes('localhost:5000')) && !backendStarted) {
      backendStarted = true;
      console.log('✓ Backend process started successfully');
    }
    
    // Check if backend is ready (Flask debugger active or server running)
    if ((output.includes('Debugger is active') || output.includes('Running on http://')) && !backendReady) {
      backendReady = true;
      console.log('✓ Backend is ready and responding');
    }
  });

  backendProcess.stderr.on('data', (data) => {
    const error = data.toString();
    lastOutputTime = Date.now();
    
    // ALWAYS log all backend errors and warnings - show everything
    console.error(`Backend Error: ${error}`);
    
    // Don't show dialog for warnings or info messages (but still log them)
    if (error.includes('WARNING') || error.includes('INFO') || error.includes('[INFO]') || error.includes('[WARNING]')) {
      return;
    }
  });

  backendProcess.on('error', async (error) => {
    console.error('Failed to start backend with command:', pythonCmd);
    console.error('Error:', error.message);
    
    // If using embedded Python and it fails, fall back to system Python
    if (pythonExe && fs.existsSync(pythonExe) && error.code === 'ENOENT') {
      console.warn('Embedded Python failed, falling back to system Python');
      // Try system Python commands - detect working one
      const nextCmd = await detectPythonCommand();
      if (isDevelopment) {
        console.log(`Trying system Python command: ${nextCmd}`);
      }
      
      // Retry with system Python
      try {
        // Clear previous health check if exists
        if (healthCheckInterval) {
          clearInterval(healthCheckInterval);
        }
        
        // Update spawn options to remove PYTHONPATH for system Python
        const systemSpawnOptions = {
          ...spawnOptions,
          env: {
            ...spawnOptions.env,
            PYTHONPATH: undefined
          }
        };
        
        backendProcess = spawn(nextCmd, [scriptPath], systemSpawnOptions);
        
        // Reset state for retry
        backendStarted = false;
        backendReady = false;
        lastOutputTime = Date.now();
        
        // Re-attach improved handlers with same logging
        const retryHealthCheck = setInterval(() => {
          if (backendProcess && !backendProcess.killed) {
            const timeSinceLastOutput = Date.now() - lastOutputTime;
            if (timeSinceLastOutput > 30000) {
              console.log(`[Backend Health] Process alive, last output ${Math.floor(timeSinceLastOutput / 1000)}s ago`);
            }
          } else {
            clearInterval(retryHealthCheck);
          }
        }, 10000);
        
        backendProcess.stdout.on('data', (data) => {
          const output = data.toString();
          lastOutputTime = Date.now();
          
          // ALWAYS log all backend output
          console.log(`Backend: ${output}`);
          
          if ((output.includes('Running on') || output.includes('Starting DataWhiz Backend') || output.includes('localhost:5000')) && !backendStarted) {
            backendStarted = true;
            console.log('✓ Backend process started successfully');
          }
          
          if ((output.includes('Debugger is active') || output.includes('Running on http://')) && !backendReady) {
            backendReady = true;
            console.log('✓ Backend is ready and responding');
          }
        });
        
        backendProcess.stderr.on('data', (data) => {
          const error = data.toString();
          lastOutputTime = Date.now();
          
          // ALWAYS log all backend errors
          console.error(`Backend Error: ${error}`);
          
          if (error.includes('WARNING') || error.includes('INFO')) {
            return;
          }
        });
        
        backendProcess.on('spawn', () => {
          console.log(`[Backend] Retry: Process spawned with PID: ${backendProcess.pid}`);
          console.log(`[Backend] Retry: Command: ${nextCmd} ${scriptPath}`);
        });
        
        backendProcess.on('error', (retryError) => {
          clearInterval(retryHealthCheck);
          console.error('[Backend] All Python commands failed');
          showPythonError(retryError, nextCmd);
        });
        
        backendProcess.on('exit', (code, signal) => {
          clearInterval(retryHealthCheck);
          console.log(`[Backend] Process exited with code: ${code}, signal: ${signal}`);
          if (code !== null && code !== 0 && code !== 143 && code !== 1) {
            console.error(`[Backend] Process exited unexpectedly with code ${code}`);
            if (!appIsQuiting) {
              dialog.showErrorBox(
                'Backend Stopped',
                `The Python backend stopped unexpectedly (exit code: ${code}).\n\nThe application may not function correctly.`
              );
            }
          }
          backendProcess = null;
          backendStarted = false;
          backendReady = false;
        });
        
        return; // Don't show error dialog, retrying
      } catch (retryErr) {
        showPythonError(error, pythonCmd);
      }
    } else {
      showPythonError(error, pythonCmd);
    }
  });
  
  function showPythonError(error, cmd) {
    dialog.showErrorBox(
      'Backend Error',
      `Failed to start Python backend with command: ${cmd}\n\n` +
      `Error: ${error.message}\n\n` +
      `Please ensure:\n` +
      `1. Python 3.11+ is installed\n` +
      `2. Python is added to your PATH\n` +
      `3. Try running: py --version or python --version in Command Prompt\n` +
      `4. Required packages are installed: pip install -r requirements.txt`
    );
  }

  backendProcess.on('exit', (code, signal) => {
    clearInterval(healthCheckInterval);
    
    // Always log exit details
    console.log(`[Backend] Process exited with code: ${code}, signal: ${signal}`);
    
    if (code !== null && code !== 0 && code !== 143 && code !== 1) {
      console.error(`[Backend] Process exited unexpectedly with code ${code}`);
      // Only show error if it wasn't a clean shutdown
      if (!appIsQuiting) {
        dialog.showErrorBox(
          'Backend Stopped',
          `The Python backend stopped unexpectedly (exit code: ${code}).\n\nThe application may not function correctly.`
        );
      }
    } else if (code === 0 || code === 143) {
      console.log('[Backend] Process stopped cleanly');
    }
    backendProcess = null;
    backendStarted = false;
    backendReady = false;
  });
  
  // Monitor process spawn - always log process details
  backendProcess.on('spawn', () => {
    console.log(`[Backend] Process spawned with PID: ${backendProcess.pid}`);
    console.log(`[Backend] Command: ${pythonCmd} ${scriptPath}`);
    console.log(`[Backend] Working directory: ${backendPath}`);
    console.log(`[Backend] Process environment: FLASK_DEBUG=${spawnOptions.env.FLASK_DEBUG}`);
  });
}

// This method will be called when Electron has finished initialization
app.whenReady().then(() => {
  // Set app icon and remove Electron branding
  const iconPath = path.join(__dirname, 'mind-map.png');
  
  // Set the app user model ID for Windows (removes default Electron icon)
  if (process.platform === 'win32') {
    app.setAppUserModelId('com.datawhiz.app');
  }
  
  // Set the dock icon for macOS
  if (process.platform === 'darwin') {
    app.dock.setIcon(iconPath);
  }
  
  // Start the Python backend first
  startBackend();
  
  // Wait a moment for backend to start
  setTimeout(() => {
    // Create custom menu without Developer Tools
    createMenu();
    
    // Handle save dialog requests
    ipcMain.handle('show-save-dialog', async (event, options) => {
      const result = await dialog.showSaveDialog(mainWindow, options);
      return result;
    });
    
    // Show splash screen first
    createSplashWindow();
    
    // Then create main window (will load in background)
    createWindow();
  }, 2000); // Wait 2 seconds for backend to initialize

  app.on('activate', () => {
    if (BrowserWindow.getAllWindows().length === 0) {
      splashStartTime = null; // Reset for new splash window
      createSplashWindow();
      createWindow();
    }
  });
});

// Quit when all windows are closed
app.on('window-all-closed', () => {
  if (process.platform !== 'darwin') {
    app.quit();
  }
});

// Cleanup: Kill backend process when app quits
app.on('before-quit', () => {
  appIsQuiting = true;
  if (backendProcess) {
    console.log('Stopping Python backend...');
    if (process.platform === 'win32') {
      // On Windows, kill the entire process tree
      try {
        spawn('taskkill', ['/F', '/T', '/PID', backendProcess.pid.toString()], {
          stdio: 'ignore',
          shell: true
        });
      } catch (error) {
        console.error('Error killing backend process:', error);
      }
    } else {
      // On Unix-like systems, use kill
      try {
        backendProcess.kill('SIGTERM');
        // If SIGTERM doesn't work, wait a bit then force kill
        setTimeout(() => {
          if (backendProcess) {
            backendProcess.kill('SIGKILL');
          }
        }, 2000);
      } catch (error) {
        console.error('Error killing backend process:', error);
      }
    }
    backendProcess = null;
  }
});