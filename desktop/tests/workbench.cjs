// 在独立应用目录中测试真正的 Electron、Go、生成器与 Arm 编译器。
// 两个模拟 CLI 在 PATH 首位，测试从不调用机器上的 AI 服务。
const assert = require('node:assert/strict')
const fs = require('node:fs/promises')
const os = require('node:os')
const path = require('node:path')
const { _electron: electron } = require('playwright')

async function checkApp() {
  assert.equal(process.platform, 'linux', '此检查需要 Linux、Xvfb 和 GNU Arm 工具链')
  const root = await fs.mkdtemp(path.join(os.tmpdir(), 'keilforge-'))
  const commands = path.join(root, 'bin')
  const profile = path.join(root, 'profile')
  const shots = path.resolve(__dirname, '../test-results')
  const promptFile = path.join(root, 'diagnostics.md')
  const input = path.join(root, 'received.md')
  const packaged = process.env.KEILFORGE_ELECTRON
  const scripts = {
    codex: '#!/bin/sh\n[ "$1" = exec ] || exit 2\ncat > "$TEST_INPUT"\necho "已收到构建诊断"\n',
    claude: '#!/bin/sh\nexit 3\n',
  }
  const args = ['--disable-gpu', '--user-data-dir=' + profile]
  if (process.getuid() === 0) args.push('--no-sandbox')
  if (!packaged) args.push(path.resolve(__dirname, '..'))
  let app
  try {
    await fs.mkdir(commands)
    await fs.mkdir(shots, { recursive: true })
    for (const [name, script] of Object.entries(scripts)) {
      await fs.writeFile(path.join(commands, name), script, { mode: 0o755 })
    }
    const env = { ...process.env, PATH: commands + ':' + process.env.PATH, TEST_INPUT: input }
    delete env.ELECTRON_RUN_AS_NODE
    app = await electron.launch({
      executablePath: packaged || require('electron'),
      env, args, timeout: 30000,
    })
    const page = await app.firstWindow()
    const errors = []
    page.on('pageerror', err => errors.push(err.message))
    page.setDefaultTimeout(15000)
    const button = name => page.getByRole('button', { name, exact: true })
    const heading = name => page.getByRole('heading', { name, exact: true })
    const shot = async name => {
      await page.mouse.move(1, 1)
      await page.waitForTimeout(245)
      await page.screenshot({ path: path.join(shots, name + '.png') })
    }

    // 限定对话框替身，只允许访问临时测试目录。
    await app.evaluate(({ dialog, shell }, savePath) => {
      dialog.showSaveDialog = async () => ({ canceled: false, filePath: savePath })
      shell.showItemInFolder = file => { global.testRevealed = file }
      shell.openPath = async dir => { global.testOutput = dir; return '' }
    }, promptFile)
    await button('工具链就绪').waitFor()
    assert.equal(await page.evaluate(() => typeof window.require), 'undefined')
    assert.equal(await button('开始转换').isDisabled(), true)
    await shot('home')
    await button('体验示例').click()
    await heading('Pulse.uvprojx').waitFor()
    const project = await page.evaluate(() => window.desktop.sample())
    assert.ok(project.startsWith(profile + path.sep), '样例应当位于隔离目录')
    const source = path.join(path.dirname(project), 'main.c')
    const output = path.join(path.dirname(project), 'CMake-Pulse')
    const original = await fs.readFile(source)
    const selected = await fs.readFile(project)

    await button('高级设置').click()
    await page.getByLabel('宿主系统').selectOption('macos')
    await button('应用设置').click()
    assert.equal(await page.getByRole('switch', { name: '转换后编译验证' }).isDisabled(), true)
    await button('高级设置').click()
    await page.getByLabel('宿主系统').selectOption('linux')
    await button('应用设置').click()
    await page.getByRole('switch', { name: '转换后编译验证' }).click()
    await shot('project')
    await button('开始转换').click()
    await heading('编译验证通过').waitFor({ timeout: 60000 })
    const report = JSON.parse(await fs.readFile(path.join(output, 'build-validation.json'), 'utf8'))
    assert.equal(report.status, 'success')
    for (const ext of ['elf', 'hex', 'bin']) {
      const stat = await fs.stat(path.join(output, 'build-gcc', 'Pulse.' + ext))
      assert.ok(stat.size > 0)
    }
    assert.deepEqual(await fs.readFile(source), original)
    assert.deepEqual(await fs.readFile(project), selected)
    await button('打开输出目录').click()
    await page.waitForTimeout(150)
    assert.equal(await app.evaluate(() => global.testOutput), output)
    await button('CMakeLists.txt').click()
    await page.locator('pre').filter({ hasText: 'cmake_minimum_required' }).waitFor()
    await shot('success')
    await button('转换报告').click()
    await page.locator('pre').filter({ hasText: 'STM32F103C8' }).waitFor()
    await button('构建报告').click()
    await page.locator('pre').filter({ hasText: 'return_code' }).waitFor()
    await button('返回配置').click()
    await button('切换深色').click()
    await shot('dark')
    await app.evaluate(({ BrowserWindow }) => BrowserWindow.getAllWindows()[0].setContentSize(940, 680))
    await page.waitForTimeout(150)
    assert.ok(await page.locator('.canvas').evaluate(x => x.clientHeight >= x.scrollHeight - 1))
    await app.evaluate(({ BrowserWindow }) => BrowserWindow.getAllWindows()[0].setContentSize(1240, 820))
    await button('切换浅色').click()

    // 仅破坏临时副本，确保编译失败时既能导出也能发送至选中的模拟 CLI。
    await fs.writeFile(source, '#error "missing_board_config"\n#error "API_KEY=sample_private_value"\n')
    await button('开始转换').click()
    await heading('编译验证失败').waitFor({ timeout: 60000 })
    await shot('failure')
    await button('请求 Agent 帮助').click()
    await page.getByRole('button', { name: /^Codex/ }).waitFor()
    const editor = page.locator('textarea')
    await page.waitForFunction(() => document.querySelector('textarea')?.value.includes('missing_board_config'))
    const prompt = await editor.inputValue()
    assert.match(prompt, /Issue/)
    assert.match(prompt, /Eitan-Su\/keil_translate_cmake/)
    assert.doesNotMatch(prompt, /sample_private_value/)
    assert.ok(!prompt.includes(profile))
    assert.equal(await button('确认发送').isDisabled(), true)
    await button('提示词文件').click()
    await button('保存并定位').click()
    await page.getByText(/提示词已保存/).waitFor()
    assert.equal(await fs.readFile(promptFile, 'utf8'), prompt)
    assert.equal(await app.evaluate(() => global.testRevealed), promptFile)
    await button('本地 Agent').click()
    const codex = page.getByRole('button', { name: /^Codex/ })
    assert.equal(await codex.getAttribute('title'), path.join(commands, 'codex'))
    await codex.click()
    await shot('agent')
    await assert.rejects(fs.stat(input), { code: 'ENOENT' })
    await editor.fill(prompt + '\n仅分析。')
    await button('发送给 Codex').click()
    await page.getByText('已收到构建诊断').waitFor()
    assert.equal((await fs.readFile(input, 'utf8')).trim(), prompt + '\n仅分析。')
    await button('完成').click()

    await fs.writeFile(source, original)
    await button('重试').click()
    await heading('编译验证通过').waitFor({ timeout: 60000 })
    await button('返回配置').click()
    await page.getByRole('switch', { name: '转换后编译验证' }).click()
    await button('开始转换').click()
    await heading('CMake 工程生成完成').waitFor()
    await page.getByRole('button', { name: /^转换记录/ }).click()
    await page.getByPlaceholder('搜索工程、器件或目标').fill('STM32')
    assert.equal(await page.locator('.record').count(), 4)
    await button('清空记录').click()
    await button('确认清空').click()
    await heading('暂无转换记录').waitFor()
    await button('工具链').click()
    await button('重新检测').click()
    await button('工具链就绪').waitFor()
    await shot('tools')
    await button('偏好设置').click()
    await button('深色').click()
    await button('切换浅色').waitFor()
    await shot('settings')
    // 工程读取失败时尚无 CMake 输出目录，也应支持两种求助方式。
    const invalid = path.join(root, 'Incomplete.uvproj')
    await fs.writeFile(invalid, '<Project/>')
    await app.evaluate(({ dialog }, file) => {
      dialog.showOpenDialog = async () => ({ canceled: false, filePaths: [file] })
    }, invalid)
    await page.keyboard.press('Control+o')
    await heading('工程转换失败').waitFor()
    await button('请求 Agent 帮助').click()
    await page.waitForFunction(() => document.querySelector('textarea')?.value.includes('Target'))
    assert.match(await editor.inputValue(), /Incomplete.uvproj/)
    await button('关闭').click()
    await button('返回配置').click()
    await button('体验示例').waitFor()
    assert.deepEqual(errors, [])
    console.log('Electron • 示例转换、编译、诊断、模拟 Agent、导出、重试与设置通过')
  } finally {
    if (app) await app.close()
    await fs.rm(root, { recursive: true, force: true })
  }
}

checkApp().catch(err => { console.error(err); process.exitCode = 1 })
