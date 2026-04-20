const { app, BrowserWindow, ipcMain, shell, Notification } = require('electron')
const path = require('path')
const { spawn } = require('child_process')
const Store = require('electron-store')

const store = new Store()
const isDev = process.env.NODE_ENV === 'development' || !app.isPackaged

let mainWindow = null
let backendProcess = null

function startBackend() {
  const backendDir = isDev
    ? path.join(__dirname, '..', 'backend')
    : path.join(process.resourcesPath, 'backend')

  const pythonCmd = process.platform === 'win32' ? 'python' : 'python3'

  backendProcess = spawn(pythonCmd, [
    '-m', 'uvicorn', 'main:app',
    '--host', '127.0.0.1',
    '--port', '8000',
    '--log-level', 'warning'
  ], {
    cwd: backendDir,
    env: { ...process.env, PYTHONPATH: backendDir }
  })

  backendProcess.stdout.on('data', d => console.log('[backend]', d.toString().trim()))
  backendProcess.stderr.on('data', d => console.error('[backend]', d.toString().trim()))
  backendProcess.on('close', code => console.log('[backend] 退出 code=' + code))
}

function createWindow() {
  mainWindow = new BrowserWindow({
    width: 1400,
    height: 900,
    minWidth: 1100,
    minHeight: 700,
    titleBarStyle: process.platform === 'darwin' ? 'hiddenInset' : 'default',
    backgroundColor: '#F8F7F4',
    webPreferences: {
      preload: path.join(__dirname, 'preload.js'),
      contextIsolation: true,
      nodeIntegration: false,
    }
  })

  setTimeout(() => {
    if (isDev) {
      mainWindow.loadURL('http://localhost:5173')
    } else {
      mainWindow.loadFile(
        path.join(__dirname, '..', 'frontend', 'dist', 'index.html')
      )
    }
  }, isDev ? 3000 : 2000)

  mainWindow.on('closed', () => { mainWindow = null })
}

ipcMain.on('show-notification', (_, { title, body }) => {
  if (Notification.isSupported()) {
    new Notification({ title, body, urgency: 'critical' }).show()
  }
})

ipcMain.on('open-screenshots', () => {
  const dir = store.get(
    'screenshotDir',
    path.join(app.getPath('pictures'), '投流助手截图')
  )
  shell.openPath(dir)
})

ipcMain.handle('store-get', (_, key) => store.get(key))
ipcMain.handle('store-set', (_, key, value) => { store.set(key, value); return true })

app.whenReady().then(() => {
  startBackend()
  createWindow()
  app.on('activate', () => {
    if (BrowserWindow.getAllWindows().length === 0) createWindow()
  })
})

app.on('window-all-closed', () => {
  if (backendProcess) backendProcess.kill()
  if (process.platform !== 'darwin') app.quit()
})

app.on('before-quit', () => {
  if (backendProcess) backendProcess.kill()
})
