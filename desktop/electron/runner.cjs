const { spawn } = require('node:child_process')
const { createInterface } = require('node:readline')
const path = require('node:path')
const os = require('node:os')

function childEnvironment(source, engine) {
  const env = { ...source, KEILFORGE_DESKTOP: '1' }
  for (const key of Object.keys(env)) {
    if (/^(CC_|GH_TOKEN$|GITHUB_TOKEN$|GH_CONFIG_DIR$|ELECTRON_|NODE_OPTIONS$|PYTHONPATH$|PYTHONHOME$)/i.test(key)
      || /^(CSC_|WIN_CSC_|APPLE_|AZURE_CLIENT_SECRET$)/i.test(key)) {
      delete env[key]
    }
  }
  if (engine) {
    env.KEILFORGE_ENGINE = engine
    delete env.KEILFORGE_PYTHON
  }
  // Finder 与部分桌面启动器不会读取交互式 shell 的 PATH。
  if (process.platform !== 'win32') {
    env.PATH = [...new Set([
      ...(env.PATH || '').split(path.delimiter).filter(p => path.isAbsolute(p)),
      path.join(os.homedir(), '.local/bin'), path.join(os.homedir(), '.opencode/bin'),
      '/opt/homebrew/bin', '/usr/local/bin', '/Applications/CMake.app/Contents/bin', '/usr/bin', '/bin',
    ])].join(path.delimiter)
  }
  return env
}

function startCore(config, action, payload, onEvent = () => {}) {
  const proc = spawn(config.bin, [action], {
    cwd: config.cwd, windowsHide: true, shell: false,
    env: childEnvironment(process.env, config.engine),
    stdio: ['pipe', 'pipe', 'pipe'],
  })
  let outcome
  let stderr = ''
  let stopped = false
  const done = new Promise(resolve => {
    proc.on('error', err => resolve({ type: 'error', message: err.message }))
    proc.stdin.on('error', () => {}) // 完成和取消可能同时关闭管道。
    proc.stderr.setEncoding('utf8')
    proc.stderr.on('data', data => { stderr = (stderr + data).slice(-2048) })
    const reader = createInterface({ input: proc.stdout, crlfDelay: Infinity })
    reader.on('line', line => {
      let event
      try {
        event = JSON.parse(line)
      } catch {
        return
      }
      if (['error', 'cancelled', 'result'].includes(event?.type)) outcome = event
      if (event?.type === 'log' || event?.type === 'progress') onEvent(event)
    })
    proc.on('close', code => {
      if (outcome && (code === 0 || outcome.type === 'error')) resolve(outcome)
      else if (stopped) resolve({ type: 'cancelled' })
      else resolve({ type: 'error', message: stderr.trim() || '本地转换服务意外退出' })
    })
    proc.stdin.write(JSON.stringify(payload) + '\n')
  })
  return {
    done,
    cancel() {
      if (!stopped && proc.stdin.writable) {
        stopped = true
        proc.stdin.end('cancel\n')
      }
    },
  }
}

function proposedOutput(project) {
  const { name, dir } = path.parse(project)
  return path.join(dir, 'CMake-' + name)
}

module.exports = { startCore, childEnvironment, proposedOutput }
