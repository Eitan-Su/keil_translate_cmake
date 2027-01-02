// 从打包后的 Electron 窗口构建真实工程，仅替代系统文件选择器。
const assert = require('node:assert/strict')
const { createHash } = require('node:crypto')
const fs = require('node:fs/promises')
const path = require('node:path')
const { _electron: electron } = require('playwright')

async function testApplication() {
  const report = path.resolve(process.argv[2])
  const summary = JSON.parse(await fs.readFile(report, 'utf8'))
  const test = summary.results.find(row => row.sdk === 'ethernet-sd')
  assert.equal(test?.status, 'success', '缺少 H743 命令行构建')
  const temp = await fs.mkdtemp(path.join(path.dirname(report), '..', 'ui-build-'))
  const output = path.join(temp, 'output')
  await fs.mkdir(output)
  const args = ['--disable-gpu', '--disable-background-networking', '--user-data-dir=' + path.join(temp, 'profile')]
  if (process.getuid() === 0) args.push('--no-sandbox')
  const app = await electron.launch({
    executablePath: process.env.KEILFORGE_ELECTRON, args, timeout: 45000,
    env: { ...process.env, KEILFORGE_PYTHON: path.join(temp, 'missing-python') },
  })
  try {
    assert.equal(await app.evaluate(({ app }) => app.isPackaged), true)
    await app.evaluate(({ dialog }, paths) => {
      dialog.showOpenDialog = async (_window, options) => ({
        canceled: false,
        filePaths: [options.properties.includes('openFile') ? paths.project : paths.output],
      })
    }, { project: test.project, output })
    const page = await app.firstWindow()
    const button = name => page.getByRole('button', { name, exact: true })
    await button('工具链就绪').waitFor()
    await button('选择工程').click()
    await page.getByRole('heading', { name: path.basename(test.project), exact: true }).waitFor()
    await page.getByText(test.device, { exact: true }).first().waitFor()
    await button('选择输出目录').click()
    await page.getByText(output, { exact: true }).first().waitFor()
    const validate = page.getByRole('switch', { name: '转换后编译验证' })
    if (await validate.getAttribute('aria-checked') !== 'true') await validate.click()
    await button('开始转换').click()
    const result = page.getByRole('heading', { name: /^(编译验证通过|编译验证失败|工程转换失败|CMake 工程生成完成|转换已取消)$/ })
    await result.waitFor({ timeout: 180000 })
    assert.equal(await result.textContent(), '编译验证通过')
    const build = path.join(output, 'build-gcc')
    for (const ext of ['.bin', '.hex']) {
      const data = await fs.readFile(path.join(build, test.output_name + ext))
      assert.equal(createHash('sha256').update(data).digest('hex'), test.artifacts[ext].sha256,
        '打包桌面版和命令行的固件有差异 ' + ext)
    }
    console.log(test.device, test.target, '桌面窗口编译验证通过，BIN 与 HEX 均与命令行构建一致')
  } finally {
    await app.close()
  }
}

testApplication().catch(error => { console.error(error); process.exitCode = 1 })
