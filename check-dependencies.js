// Check if Python dependencies are installed
const { spawn } = require('child_process');
const path = require('path');
const fs = require('fs');

// Function to detect available Python command by testing them
function detectPythonCommand() {
  return new Promise((resolve) => {
    const pythonCommands = process.platform === 'win32'
      ? ['py', 'python', 'python3', 'Python', 'python.exe', 'Python.exe', 'python3.exe']
      : ['python3', 'python', 'python3.11', 'python3.12', 'python3.10'];
    
    let currentIndex = 0;
    
    function tryNext() {
      if (currentIndex >= pythonCommands.length) {
        // If no command worked, return the first one as fallback
        resolve(pythonCommands[0]);
        return;
      }
      
      const cmd = pythonCommands[currentIndex];
      const testProcess = spawn(cmd, ['--version'], {
        stdio: 'pipe',
        shell: false
      });
      
      testProcess.on('close', (code) => {
        if (code === 0) {
          resolve(cmd);
        } else {
          currentIndex++;
          tryNext();
        }
      });
      
      testProcess.on('error', () => {
        currentIndex++;
        tryNext();
      });
      
      // Timeout after 2 seconds
      setTimeout(() => {
        testProcess.kill();
        currentIndex++;
        tryNext();
      }, 2000);
    }
    
    tryNext();
  });
}

async function checkPythonDependencies(backendPath, pythonCmd = null) {
  // If no command provided, detect it
  if (!pythonCmd) {
    pythonCmd = await detectPythonCommand();
  }
  return new Promise((resolve, reject) => {
    // Try multiple possible locations for requirements.txt
    const possiblePaths = [
      path.join(path.dirname(backendPath), 'requirements.txt'),  // Next to backend folder
      path.join(backendPath, 'requirements.txt'),                // Inside backend folder
      path.join(process.resourcesPath || path.dirname(backendPath), 'requirements.txt')  // In resources
    ];
    
    const requirementsPath = possiblePaths.find(p => fs.existsSync(p));
    
    if (!requirementsPath) {
      resolve({ installed: false, error: 'requirements.txt not found' });
      return;
    }

    // Try to import a key package to check if dependencies are installed
    const testScript = `
import sys
try:
    import flask
    import pandas
    import numpy
    import sklearn
    import plotly
    sys.exit(0)
except ImportError as e:
    print(f"MISSING: {e}")
    sys.exit(1)
`;

    const testFile = path.join(backendPath, '.check_deps.py');
    fs.writeFileSync(testFile, testScript);

    const checkProcess = spawn(pythonCmd, [testFile], {
      cwd: backendPath,
      stdio: ['ignore', 'pipe', 'pipe'],
      shell: true
    });

    let output = '';
    let errorOutput = '';

    checkProcess.stdout.on('data', (data) => {
      output += data.toString();
    });

    checkProcess.stderr.on('data', (data) => {
      errorOutput += data.toString();
    });

    checkProcess.on('close', (code) => {
      // Clean up test file
      try {
        if (fs.existsSync(testFile)) {
          fs.unlinkSync(testFile);
        }
      } catch (e) {
        // Ignore cleanup errors
      }

      if (code === 0) {
        resolve({ installed: true });
      } else {
        resolve({ 
          installed: false, 
          error: errorOutput || output || 'Dependencies check failed',
          requirementsPath: requirementsPath
        });
      }
    });

    checkProcess.on('error', (error) => {
      try {
        if (fs.existsSync(testFile)) {
          fs.unlinkSync(testFile);
        }
      } catch (e) {
        // Ignore cleanup errors
      }
      reject(error);
    });
  });
}

async function installPythonDependencies(backendPath, pythonCmd = null) {
  // If no command provided, detect it
  if (!pythonCmd) {
    pythonCmd = await detectPythonCommand();
  }
  return new Promise((resolve, reject) => {
    // Try multiple possible locations for requirements.txt
    const possiblePaths = [
      path.join(path.dirname(backendPath), 'requirements.txt'),  // Next to backend folder
      path.join(backendPath, 'requirements.txt'),                // Inside backend folder
      path.join(process.resourcesPath || path.dirname(backendPath), 'requirements.txt')  // In resources
    ];
    
    const requirementsPath = possiblePaths.find(p => fs.existsSync(p));
    
    if (!requirementsPath) {
      reject(new Error('requirements.txt not found'));
      return;
    }

    console.log('Installing Python dependencies...');
    const installProcess = spawn(pythonCmd, ['-m', 'pip', 'install', '-r', requirementsPath], {
      cwd: backendPath,
      stdio: ['ignore', 'pipe', 'pipe'],
      shell: true
    });

    let output = '';
    let errorOutput = '';

    installProcess.stdout.on('data', (data) => {
      output += data.toString();
      console.log(`pip: ${data.toString()}`);
    });

    installProcess.stderr.on('data', (data) => {
      errorOutput += data.toString();
      console.error(`pip error: ${data.toString()}`);
    });

    installProcess.on('close', (code) => {
      if (code === 0) {
        resolve({ success: true, output });
      } else {
        reject(new Error(`pip install failed with code ${code}: ${errorOutput || output}`));
      }
    });

    installProcess.on('error', (error) => {
      reject(error);
    });
  });
}

module.exports = {
  checkPythonDependencies,
  installPythonDependencies
};


