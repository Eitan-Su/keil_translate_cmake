// 在原生运行器中打开打包后的窗口，不依赖开发模式资源或全局 Python。
const assert = require('node:assert/strict')
const fs = require('node:fs/promises')
const os = require('node:os')
const path = require('node:path')
const { _electron: electron } = require('playwright')

async function smoke() {
  const directory = path.resolve(__dirname, '../release')
  const appDir = (await fs.readdir(directory)).find(name => /^(mac(-arm64|-x64)?|.*-unpacked)$/.test(name))
  assert.ok(appDir)
  const binary = {
    win32: 'Keil2CMake.exe',
    darwin: 'Keil2CMake.app/Contents/MacOS/Keil2CMake',
    linux: 'keil2cmake',
  }[process.platform]
  const profile = await fs.mkdtemp(path.join(os.tmpdir(), 'Keil2CMake GUI-'))
  const args = ['--disable-gpu', '--disable-background-networking', '--user-data-dir=' + profile]
  if (process.platform === 'linux' && process.getuid() === 0) args.push('--no-sandbox')
  let app
  try {
    app = await electron.launch({
      executablePath: path.join(directory, appDir, binary), args,
      env: { ...process.env, KEILFORGE_PYTHON: path.join(profile, 'missing-python') },
      timeout: 45000,
    })
    assert.equal(await app.evaluate(({ app }) => app.isPackaged), true)
    assert.equal(await app.evaluate(({ app }) => app.getVersion()), require('../package.json').version)
    const page = await app.firstWindow()
    await page.locator('.brand').filter({ hasText: 'Keil2CMake' }).waitFor()
    assert.equal(await page.title(), 'Keil2CMake')
    await page.locator('.brand img').evaluate(img => img.decode())
    const button = name => page.getByRole('button', { name, exact: true })
    await button('体验示例').click()
    await page.getByRole('heading', { name: 'Pulse.uvprojx' }).waitFor()
    await button('查看芯片预设').click()
    await page.getByRole('heading', { name: 'STM32F103C8' }).waitFor()
    await button('返回工程').click()
    await page.getByRole('switch', { name: '转换后编译验证' }).click()
    await button('开始转换').click()
    await page.getByRole('heading', { name: 'CMake 工程生成完成' }).waitFor()
    await button('CMakeLists.txt').click()
    await page.locator('pre').filter({ hasText: 'cmake_minimum_required' }).waitFor()
    await fs.access(path.join(profile, 'Examples/Pulse/CMake-Pulse/conversion-report.json'))
    console.log('打包后的 Electron 窗口成功完成示例转换并预览 CMakeLists.txt')
  } finally {
    if (app) await app.close()
    await fs.rm(profile, { recursive: true, force: true, maxRetries: 5 })
  }
}
smoke().catch(err => { console.error(err); process.exitCode = 1 })
