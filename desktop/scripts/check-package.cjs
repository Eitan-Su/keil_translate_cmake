// 在每种原生打包环境中运行内置程序。测试覆盖资源位置、执行权限与 Python 模块打包。
const assert = require('node:assert/strict')
const fs = require('node:fs/promises')
const os = require('node:os')
const path = require('node:path')
const { startCore } = require('../electron/runner.cjs')
const { productName } = require('../package.json')
const { packagesFor, checksum } = require('./release.cjs')

async function checkPackage() {
  const dir = path.resolve(__dirname, '../release')
  const entries = await fs.readdir(dir)
  const apple = process.platform === 'darwin'
  const platformDir = entries.find(name => apple ? /^mac(-arm64|-x64)?$/.test(name) : name.endsWith('-unpacked'))
  assert.ok(platformDir, '找不到打包后的程序目录')
  const resources = path.join(dir, platformDir, apple ? productName + '.app/Contents/Resources' : 'resources')
  const suffix = process.platform === 'win32' ? '.exe' : ''
  const core = {
    bin: path.join(resources, 'bin/keilforge' + suffix),
    cwd: resources,
    engine: path.join(resources, 'bin/keilforge-engine/keilforge-engine' + suffix),
  }
  await fs.access(path.join(resources, 'app.asar'))
  const temp = await fs.mkdtemp(path.join(os.tmpdir(), 'keilforge-package-'))
  try {
    const source = path.join(temp, 'Pulse')
    await fs.cp(path.join(resources, 'sample'), source, { recursive: true })
    const project = path.join(source, 'Pulse.uvprojx')
    const output = path.join(temp, 'output')
    const reply = await startCore(core, 'convert', { project, output, vscode: true }).done
    assert.equal(reply.type, 'result', reply.message)
    assert.equal(reply.data.target.device, 'STM32F103C8')
    const report = JSON.parse(await fs.readFile(path.join(output, 'conversion-report.json'), 'utf8'))
    assert.equal(report.device_preset.model, reply.data.target.preset)
    assert.equal(report.device_preset.vendor, 'STMicroelectronics')
    for (const file of ['CMakeLists.txt', 'conversion-report.json', '.vscode/tasks.json']) {
      await fs.access(path.join(output, file))
    }
    console.log('内置生成器测试通过')
  } finally {
    await fs.rm(temp, { recursive: true, force: true })
  }

  const osName = { linux: 'Linux', win32: 'Windows', darwin: 'macOS' }[process.platform]
  const files = packagesFor(osName + '-' + process.arch.toUpperCase())
  let sums = ''
  for (const file of files) sums += await checksum(dir, file)
  await fs.writeFile(path.join(dir, 'SHA256SUMS.txt'), sums)
  console.log(sums)
}

checkPackage().catch(error => { console.error(error); process.exitCode = 1 })
