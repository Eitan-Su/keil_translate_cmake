const { execFileSync } = require('node:child_process')
const path = require('node:path')

const python = process.env.KEILFORGE_PYTHON || (process.platform === 'win32' ? 'python' : 'python3')
const root = path.resolve(__dirname, '../..')
const work = path.join(root, 'desktop/build/engine')
execFileSync(python, [
  '-m', 'PyInstaller', '--noconfirm', '--clean', '--onedir',
  '--name', 'keilforge-engine', '--paths', root,
  '--add-data', path.join(root, 'devices/catalog.json') + path.delimiter + 'devices',
  '--distpath', path.join(root, 'desktop/bin'), '--workpath', work, '--specpath', work,
  '--exclude-module', 'PySide6', '--exclude-module', 'tkinter',
  path.join(root, 'tools/desktop_engine.py'),
], { cwd: root, stdio: 'inherit' })
