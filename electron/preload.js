const { contextBridge, ipcRenderer } = require('electron')

// 安全地暴露给前端的 API
contextBridge.exposeInMainWorld('electron', {
  // 系统通知（余额告警用）
  showNotification: (title, body) =>
    ipcRenderer.send('show-notification', { title, body }),

  // 打开截图文件夹
  openScreenshots: () => ipcRenderer.send('open-screenshots'),

  // 本地持久化设置（界面偏好）
  storeGet: key => ipcRenderer.invoke('store-get', key),
  storeSet: (key, value) => ipcRenderer.invoke('store-set', key, value),

  // 判断是否在 Electron 环境
  isElectron: true,
})
