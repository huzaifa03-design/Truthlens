const { app, BrowserWindow, session, shell } = require('electron');
const { spawn } = require('child_process');
const http = require('http');
const path = require('path');

const APP_URL = 'http://127.0.0.1:8000';
const BACKEND_DIR = path.resolve(__dirname, '..', 'backend');
const PYTHON_EXE = path.join(BACKEND_DIR, '.venv', 'Scripts', 'python.exe');

let mainWindow = null;
let backendProcess = null;
let spawnedBackend = false;

function checkHealth() {
  return new Promise((resolve) => {
    const req = http.get(`${APP_URL}/health`, (res) => {
      resolve(res.statusCode === 200);
    });
    req.on('error', () => resolve(false));
    req.setTimeout(1200, () => {
      req.destroy();
      resolve(false);
    });
  });
}

async function ensureBackendRunning() {
  if (await checkHealth()) {
    return true;
  }
  spawnedBackend = true;
  backendProcess = spawn(
    PYTHON_EXE,
    ['-m', 'uvicorn', 'app.main:app', '--host', '127.0.0.1', '--port', '8000'],
    {
      cwd: BACKEND_DIR,
      windowsHide: true,
      stdio: 'ignore',
    }
  );

  for (let i = 0; i < 45; i++) {
    if (await checkHealth()) return true;
    await new Promise((r) => setTimeout(r, 800));
  }
  return false;
}

function createWindow() {
  mainWindow = new BrowserWindow({
    width: 1280,
    height: 820,
    minWidth: 390,
    minHeight: 640,
    title: 'SafeNet – Cyber Safety App',
    icon: path.join(__dirname, 'icon.ico'),
    autoHideMenuBar: true,
    backgroundColor: '#F8F7FF',
    webPreferences: {
      contextIsolation: true,
      nodeIntegration: false,
    },
  });

  mainWindow.loadFile(path.join(__dirname, 'loading.html'));

  // Open external links (cybercrime.gov.in, RBI, India Code, etc.) in default browser
  mainWindow.webContents.setWindowOpenHandler(({ url }) => {
    if (!url.startsWith(APP_URL)) {
      shell.openExternal(url);
      return { action: 'deny' };
    }
    return { action: 'allow' };
  });

  mainWindow.webContents.on('will-navigate', (event, url) => {
    if (!url.startsWith(APP_URL) && !url.startsWith('file://')) {
      event.preventDefault();
      shell.openExternal(url);
    }
  });

  mainWindow.on('closed', () => {
    mainWindow = null;
  });

  ensureBackendRunning().then((ok) => {
    if (mainWindow) {
      if (ok) {
        mainWindow.loadURL(APP_URL);
      } else {
        mainWindow.loadURL(
          'data:text/html,<h2>SafeNet backend failed to start. Check backend/.venv setup.</h2>'
        );
      }
    }
  });
}

const gotLock = app.requestSingleInstanceLock();
if (!gotLock) {
  app.quit();
} else {
  app.on('second-instance', () => {
    if (mainWindow) {
      if (mainWindow.isMinimized()) mainWindow.restore();
      mainWindow.focus();
    }
  });

  app.whenReady().then(() => {
    // Allow camera & microphone permissions for QR scanning & voice input inside SafeNet app
    session.defaultSession.setPermissionRequestHandler((webContents, permission, callback) => {
      if (['media', 'notifications'].includes(permission) && webContents.getURL().startsWith(APP_URL)) {
        callback(true);
      } else {
        callback(false);
      }
    });
    createWindow();
  });
}

function stopSpawnedBackend() {
  if (spawnedBackend && backendProcess && !backendProcess.killed) {
    try {
      backendProcess.kill();
    } catch {}
  }
}

app.on('before-quit', stopSpawnedBackend);
app.on('window-all-closed', () => {
  stopSpawnedBackend();
  if (process.platform !== 'darwin') {
    app.quit();
  }
});
