const { app, BrowserWindow, ipcMain, dialog, shell, clipboard, session, Menu } = require('electron')
const fs = require('node:fs/promises')
const path = require('node:path')
const { pathToFileURL } = require('node:url')
const { proposedOutput, startCore } = require('./runner.cjs')

const base = path.resolve(__dirname, '..')
const resources = app.isPackaged ? process.resourcesPath : base
const ext = process.platform === 'win32' ? '.exe' : ''
const core = {
  bin: path.join(resources, 'bin', 'keilforge' + ext),
  engine: app.isPackaged ? path.join(resources, 'bin', 'keilforge-engine', 'keilforge-engine' + ext) : undefined,
  cwd: app.isPackaged ? resources : path.dirname(base),
}
const index = path.join(base, 'dist/index.html')
const docs = 'https://github.com/Eitan-Su/keil_translate_cmake'
const sampleDir = app.isPackaged ? path.join(resources, 'sample') : path.resolve(base, '../tests/samples/pulse')
const projects = new Set()
const folders = new Set()
const agents = new Map()
const running = new Set()
let mainWindow
let busy
let failure
let lastResult

// 只有主窗口中的本地页面可以调用桌面接口。
function register(name, fn) {
  ipcMain.handle('keilforge:' + name, async (event, ...args) => {
    if (!mainWindow || event.sender !== mainWindow.webContents ||
        event.senderFrame !== mainWindow.webContents.mainFrame ||
        event.senderFrame.url !== pathToFileURL(index).href) {
      throw Error('无效的窗口来源')
    }
    return fn(...args)
  })
}

async function invoke(action, data = {}, onEvent) {
  const job = startCore(core, action, data, onEvent)
  running.add(job)
  try {
    return await job.done
  } finally {
    running.delete(job)
  }
}

function stream(action, data) {
  if (busy) throw Error('请等待当前任务结束')
  let phase = '读取 Keil 工程'
  let details = ''
  const task = startCore(core, action, data, event => {
    if (event.type === 'progress') phase = event.message
    if (event.type === 'log') details = (details + event.message + '\n').slice(-64000)
    if (mainWindow && !mainWindow.isDestroyed()) mainWindow.webContents.send('keilforge:event', { ...event, action })
  })
  busy = task
  running.add(task)
  return task.done.then(outcome => {
    if (action === 'convert') {
      if (outcome.type === 'error') failure = { ...data, phase, details: outcome.message + '\n' + details }
      if (outcome.type === 'result') lastResult = outcome.data
    }
    return outcome
  }).finally(() => {
    running.delete(task)
    busy = undefined
  })
}

register('version', () => app.getVersion())
register('chooseProject', async () => {
  const response = await dialog.showOpenDialog(mainWindow, {
    title: '选择 Keil 工程', properties: ['openFile'],
    filters: [{ name: 'Keil µVision', extensions: ['uvprojx', 'uvproj'] }],
  })
  return response.filePaths[0]
})
register('chooseFolder', async () => {
  const response = await dialog.showOpenDialog(mainWindow, {
    title: '选择文件夹', properties: ['openDirectory', 'createDirectory'],
  })
  const folder = response.filePaths[0]
  if (folder) folders.add(folder)
  return folder
})
register('sample', async () => {
  const folder = path.join(app.getPath('userData'), 'Examples', 'Pulse')
  await fs.mkdir(folder, { recursive: true })
  for (const file of ['Pulse.uvprojx', 'main.c']) {
    try {
      await fs.copyFile(path.join(sampleDir, file), path.join(folder, file), fs.constants.COPYFILE_EXCL)
    } catch (error) {
      if (error.code !== 'EEXIST') throw error
    }
  }
  return path.join(folder, 'Pulse.uvprojx')
})
register('inspect', async project => {
  if (busy) throw Error('请等待当前任务结束')
  if (!path.isAbsolute(project) || !/\.uvprojx?$/i.test(project)) throw Error('需要 .uvprojx 或 .uvproj 工程')
  failure = undefined
  lastResult = undefined
  const result = await invoke('inspect', { project })
  if (result.type === 'result') {
    projects.add(project)
    result.data.output = proposedOutput(project)
  } else {
    failure = { project, phase: '解析 Keil 工程', details: result.message }
  }
  return result
})
register('doctor', () => invoke('doctor'))
register('devices', () => invoke('devices'))
register('convert', data => {
  if (busy || !projects.has(data.project)) throw Error('请先选择有效的 Keil 工程')
  if (data.output !== proposedOutput(data.project) && !folders.has(data.output)) throw Error('请重新选择输出目录')
  if (data.mdk && !folders.has(data.mdk)) throw Error('请重新选择 MDK 目录')
  failure = undefined
  lastResult = undefined
  return stream('convert', data)
})
register('cancel', () => busy?.cancel())
register('openOutput', async output => {
  if (!path.isAbsolute(output) || !(await fs.lstat(output)).isDirectory() ||
      !(await fs.lstat(path.join(output, '.keilforge-project'))).isFile()) throw Error('找不到生成目录')
  const error = await shell.openPath(output)
  if (error) throw Error(error)
})
register('preview', async name => {
  if (!lastResult || !['CMakeLists.txt', 'conversion-report.json', 'build-validation.json'].includes(name)) {
    throw Error('无法预览此文件')
  }
  const file = path.join(lastResult.output, name)
  if (!(await fs.lstat(file)).isFile()) throw Error('文件未生成')
  const handle = await fs.open(file)
  try {
    const buffer = Buffer.alloc(128 * 1024)
    const { bytesRead } = await handle.read(buffer)
    return buffer.toString('utf8', 0, bytesRead) + (bytesRead === buffer.length ? '\n… 内容较长，完整文件位于输出目录 …' : '')
  } finally {
    await handle.close()
  }
})
register('agents', async () => {
  agents.clear()
  const result = await invoke('agents')
  if (result.type === 'result') {
    for (const entry of result.data) if (entry.available) agents.set(entry.id, entry.path)
  }
  return result
})
register('prompt', () => {
  if (!failure) throw Error('当前没有待分析的错误')
  return invoke('prompt', failure)
})
function checkPrompt(text) {
  if (!failure || !text?.trim() || Buffer.byteLength(text) > 64 * 1024) throw Error('请检查提示词内容和长度')
}
register('assist', (agent, prompt) => {
  checkPrompt(prompt)
  if (!agents.has(agent)) throw Error('请重新检测本机的 Agent')
  return stream('assist', { project: failure.project, agent, agentPath: agents.get(agent), prompt })
})
register('savePrompt', async text => {
  checkPrompt(text)
  const save = await dialog.showSaveDialog(mainWindow, {
    title: '保存诊断提示词', defaultPath: 'KeilForge-diagnostics.md',
    filters: [{ name: 'Markdown', extensions: ['md'] }],
  })
  if (save.canceled || !save.filePath) return
  const file = save.filePath
  if (path.extname(file).toLowerCase() !== '.md') throw Error('请选择 .md 文件名')
  await fs.writeFile(file, text, { encoding: 'utf8', mode: 0o600 })
  shell.showItemInFolder(file)
  return file
})
register('copy', text => clipboard.writeText(text))
register('repository', () => shell.openExternal(docs))

function createWindow() {
  const window = new BrowserWindow({
    title: 'KeilForge', width: 1240, height: 820, minWidth: 940, minHeight: 680,
    backgroundColor: '#f7f8fc', show: false, autoHideMenuBar: true,
    icon: path.join(base, 'icons/icon.png'),
    webPreferences: {
      preload: path.join(__dirname, 'preload.cjs'),
      nodeIntegration: false, contextIsolation: true, sandbox: true, webSecurity: true,
    },
  })
  mainWindow = window
  window.webContents.setWindowOpenHandler(() => ({ action: 'deny' }))
  window.webContents.on('will-navigate', event => event.preventDefault())
  window.webContents.on('will-attach-webview', event => event.preventDefault())
  window.once('ready-to-show', () => window.show())
  window.on('closed', () => {
    for (const job of running) job.cancel()
    mainWindow = undefined
    projects.clear()
    folders.clear()
    agents.clear()
    failure = lastResult = undefined
  })
  window.loadFile(index)
}

app.whenReady().then(() => {
  session.defaultSession.setPermissionRequestHandler((_contents, _permission, callback) => callback(false))
  session.defaultSession.setPermissionCheckHandler(() => false)
  if (process.platform !== 'darwin') Menu.setApplicationMenu(null)
  createWindow()
  app.on('activate', () => { if (!mainWindow) createWindow() })
})
app.on('window-all-closed', () => { if (process.platform !== 'darwin') app.quit() })
