const { test } = require('node:test')
const assert = require('node:assert/strict')
const path = require('node:path')
const fs = require('node:fs/promises')
const os = require('node:os')
const { childEnvironment, proposedOutput, startCore } = require('../electron/runner.cjs')

const root = path.resolve(__dirname, '../..')
const bin = path.resolve(__dirname, '../bin', process.platform === 'win32' ? 'keilforge.exe' : 'keilforge')
const project = path.join(root, 'tests/samples/pulse/Pulse.uvprojx')

test('child processes do not inherit chat routing or GitHub credentials', () => {
  const env = childEnvironment({
    PATH: process.env.PATH, CC_SESSION_KEY: 'private', CC_PROJECT: 'room', GH_TOKEN: 'fake',
    GITHUB_TOKEN: 'fake', GH_CONFIG_DIR: 'private', ELECTRON_RUN_AS_NODE: '1', KEILFORGE_PYTHON: 'ignored',
    WIN_CSC_LINK: 'fake', CSC_KEY_PASSWORD: 'fake', APPLE_APP_SPECIFIC_PASSWORD: 'fake', AZURE_CLIENT_SECRET: 'fake',
  }, 'embedded')
  for (const key of ['CC_SESSION_KEY', 'CC_PROJECT', 'GH_TOKEN', 'GITHUB_TOKEN', 'GH_CONFIG_DIR',
    'ELECTRON_RUN_AS_NODE', 'KEILFORGE_PYTHON', 'WIN_CSC_LINK', 'CSC_KEY_PASSWORD',
    'APPLE_APP_SPECIFIC_PASSWORD', 'AZURE_CLIENT_SECRET']) assert.ok(!(key in env))
  assert.equal(env.KEILFORGE_ENGINE, 'embedded')
  assert.equal(env.KEILFORGE_DESKTOP, '1')
})

test('default output uses an independent directory even with spaces', () => {
  const dir = path.resolve('sample')
  assert.equal(proposedOutput(path.join(dir, '开发板 v1.2.uvprojx')), path.join(dir, 'CMake-开发板 v1.2'))
})

test('reads Keil projects and propagates validation errors', async () => {
  const result = await startCore({ bin, cwd: root }, 'inspect', { project }).done
  assert.equal(result.type, 'result', result.message)
  assert.equal(result.data.targets[0].device, 'STM32F103C8')
  const failed = await startCore({ bin, cwd: root }, 'inspect', { project: 'notes.txt' }).done
  assert.equal(failed.type, 'error')
  assert.match(failed.message, /uvprojx/)
})

test('missing core returns an error instead of leaving a pending request', async () => {
  const reply = await startCore({ bin: bin + '-missing', cwd: root }, 'inspect', { project }).done
  assert.equal(reply.type, 'error')
})

test('cancelling a running conversion stops its child program', { skip: process.platform === 'win32', timeout: 12000 }, async () => {
  const temp = await fs.mkdtemp(path.join(os.tmpdir(), 'kf-test-'))
  const engine = path.join(temp, 'engine')
  try {
    await fs.writeFile(engine, '#!/bin/sh\necho ready\nsleep 60\n', { mode: 0o755 })
    const job = startCore({ bin, cwd: root, engine }, 'convert',
      { project, output: path.join(temp, 'out') }, event => {
        if (event.message === 'ready') job.cancel()
      })
    assert.equal((await job.done).type, 'cancelled')
  } finally {
    await fs.rm(temp, { recursive: true, force: true })
  }
})
