const { contextBridge, ipcRenderer, webUtils } = require('electron')

// 只暴露明确的桌面操作。渲染进程无法传入命令、任意 IPC 频道或 shell 参数。
const invoke = name => (...values) => ipcRenderer.invoke('keilforge:' + name, ...values)
contextBridge.exposeInMainWorld('desktop', {
  host: process.platform === 'darwin' ? 'macos' : process.platform === 'win32' ? 'windows' : 'linux',
  version: invoke('version'),
  checkUpdates: invoke('checkUpdates'),
  openRelease: invoke('openRelease'),
  chooseProject: invoke('chooseProject'),
  chooseFolder: invoke('chooseFolder'),
  sample: invoke('sample'),
  drop: file => webUtils.getPathForFile(file),
  inspect: invoke('inspect'),
  doctor: invoke('doctor'),
  devices: invoke('devices'),
  convert: invoke('convert'),
  cancel: invoke('cancel'),
  preview: invoke('preview'),
  openOutput: invoke('openOutput'),
  agents: invoke('agents'),
  prompt: invoke('prompt'),
  assist: invoke('assist'),
  savePrompt: invoke('savePrompt'),
  copy: invoke('copy'),
  repository: invoke('repository'),
  listen(callback) {
    const handler = (_event, data) => callback(data)
    ipcRenderer.on('keilforge:event', handler)
    return () => ipcRenderer.off('keilforge:event', handler)
  },
})
