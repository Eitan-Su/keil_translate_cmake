// 使用批量工具发现的原始工程，逐项调用桌面程序的 Go 接口，结果写入另一个目录。
const assert = require('node:assert/strict')
const path = require('node:path')
const fs = require('node:fs/promises')
const { startCore } = require('../electron/runner.cjs')

const cwd = path.resolve(__dirname, '../..')
const core = {
  cwd,
  bin: path.resolve(__dirname, '../bin', process.platform === 'win32' ? 'keilforge.exe' : 'keilforge'),
}
async function check() {
  const dir = path.resolve(process.argv[2] || path.join(cwd, '.cache/sdk-regression'))
  const plan = JSON.parse(await fs.readFile(path.join(dir, 'plan.json'), 'utf8'))
  assert.ok(plan.targets.length, '回归计划缺少目标')
  const outputs = await fs.mkdtemp(path.join(path.resolve(process.argv[3] || dir), 'desktop-'))
  const rows = []
  for (const item of plan.targets) {
    assert.match(item.id, /^[0-9a-f]+$/)
    const { target, project, device } = item
    const output = path.join(outputs, item.id)
    const data = { target, project, output, validate: true, vscode: true, compiler: 'gcc' }
    const reply = await startCore(core, 'convert', data).done
    const regions = reply.type === 'result'
      ? JSON.parse(await fs.readFile(path.join(output, 'conversion-report.json'), 'utf8')).memory_regions || []
      : []
    const images = regions.filter(r => r.init === 'flash').map(r => r.section.slice(4))
    const passed = reply.type === 'result' && reply.data.validated && reply.data.target.name === target &&
      reply.data.target.device === device && reply.data.artifacts.length === 3 + images.length &&
      images.every(region => reply.data.artifacts.some(a => a.region === region && a.name.endsWith('.' + region + '.bin')))
    console.log(item.sdk, item.relative_project, target, passed ? 'OK' : reply.message || '目标或产物不匹配')
    rows.push({ sdk: item.sdk, project: item.relative_project, target, device, passed,
      build: path.relative(dir, path.join(output, 'build-gcc')) })
  }
  const passed = rows.filter(row => row.passed).length
  await fs.writeFile(path.join(dir, 'desktop-results.json'), JSON.stringify({ passed, total: rows.length, rows }, null, 2))
  console.log('桌面端通过', passed, '/', rows.length)
  assert.equal(passed, rows.length)
}
check().catch(err => { console.error(err); process.exitCode = 1 })
