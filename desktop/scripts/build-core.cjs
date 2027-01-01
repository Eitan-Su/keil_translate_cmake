const { execFileSync } = require('node:child_process')
const fs = require('node:fs')
const path = require('node:path')

const bin = path.resolve(__dirname, '../bin')
fs.mkdirSync(bin, { recursive: true })
const exe = path.join(bin, process.platform === 'win32' ? 'keilforge.exe' : 'keilforge')
execFileSync('go', ['build', '-trimpath', '-ldflags=-s -w', '-o', exe, './cmd/keilforge'], {
  cwd: path.resolve(__dirname, '../..'),
  stdio: 'inherit',
})
