const assert = require('node:assert/strict')
const { createHash } = require('node:crypto')
const { createReadStream } = require('node:fs')
const fs = require('node:fs/promises')
const path = require('node:path')
const { parseTag, repository } = require('../electron/updates.cjs')
const { name, productName, version } = require('../package.json')

const targets = {
  'Windows-X64': ['win-x64.exe', 'win-x64.zip'],
  'Linux-X64': ['linux-x64.tar.gz', 'linux-x86_64.AppImage'],
  'macOS-ARM64': ['mac-arm64.dmg', 'mac-arm64.zip'],
  'macOS-X64': ['mac-x64.dmg', 'mac-x64.zip'],
}

function checkVersion(tag) {
  assert.ok(parseTag(tag) && tag === 'v' + version, '版本标签应与 desktop/package.json 一致')
  const lock = require('../package-lock.json')
  assert.equal(lock.version, version)
  assert.equal(lock.packages[''].version, version)
}

function checkRelease(env) {
  const fromMain = env.GITHUB_REF_TYPE === 'branch' && env.GITHUB_REF_NAME === 'main'
  assert.ok(env.GITHUB_EVENT_NAME === 'push' && (fromMain || env.GITHUB_REF_TYPE === 'tag'),
    '仅允许主分支推送或版本 Git 标签发布')
  const tag = fromMain ? env.RELEASE_TAG : env.GITHUB_REF_NAME
  checkVersion(tag)
  if (env.RELEASE_TAG) assert.equal(env.RELEASE_TAG, tag)
  return tag
}

function packagesFor(target) {
  return targets[target].map(file => name + '-' + version + '-' + file)
}

function downloadNotes() {
  const tag = 'v' + version
  const download = repository + '/releases/download/' + tag + '/'
  const docs = repository + '/blob/' + tag + '/'
  const rows = [
    ['Windows-X64', 'Windows x64', 'EXE', 'ZIP'],
    ['Linux-X64', 'Linux x64', 'tar.gz', 'AppImage'],
    ['macOS-ARM64', 'macOS Apple Silicon', 'DMG', 'ZIP'],
    ['macOS-X64', 'macOS Intel', 'DMG', 'ZIP'],
  ]
  return [
    '将 Keil 工程转换为 CMake 工程。安装包内置转换引擎，编译固件需要本机工具链。  ',
    'Convert Keil projects to CMake. The converter is bundled. Building firmware requires a local toolchain.',
    '',
    '[简体中文](' + docs + 'README.md) · [English](' + docs + 'README.en.md) · [SHA-256](' + download + 'SHA256SUMS.txt)',
    '',
    '| 系统 · Platform | 下载 · Downloads |',
    '| --- | --- |',
    ...rows.map(([target, label, ...formats]) => {
      const links = packagesFor(target).map((file, i) => '[' + formats[i] + '](' + download + file + ')')
      return '| ' + label + ' | ' + links.join(' · ') + ' |'
    }),
    '',
  ].join('\n')
}

async function checksum(dir, file) {
  const source = path.join(dir, file)
  const stat = await fs.lstat(source)
  assert.ok(stat.isFile() && stat.size > 0, '缺少有效的安装包 ' + file)
  const hash = createHash('sha256')
  for await (const data of createReadStream(source)) hash.update(data)
  return hash.digest('hex') + '  ' + file + '\n'
}

async function signingNotes(input) {
  // 发布说明只采用原生验签步骤记录的已知状态，避免把构件中的任意文本带入发布页。
  async function status(target) {
    const file = path.join(input, productName + '-' + target, 'SIGNING.txt')
    return (await fs.readFile(file, 'utf8')).trim()
  }
  const win = await status('Windows-X64')
  const mac = await status('macOS-ARM64')
  assert.ok(['unsigned', 'authenticode'].includes(win), '未知的 Windows 签名状态')
  assert.ok(['adhoc', 'notarized'].includes(mac), '未知的 macOS 签名状态')
  assert.equal(mac, await status('macOS-X64'), '两个 macOS 架构的签名状态不同')
  return [
    '### 安装包签名 · Code signing',
    '',
    '| Platform | 签名与安装 | Signing and installation |',
    '| --- | --- | --- |',
    win === 'authenticode'
      ? '| Windows | 已验证 Authenticode 签名和时间戳。 | Authenticode signature and timestamp verified. |'
      : '| Windows | 无发行签名，SmartScreen 可能提示未知发布者或阻止运行。 | Unsigned. Windows may warn about an unknown publisher or block the app. |',
    mac === 'notarized'
      ? '| macOS | 已验证 Developer ID 签名和 Apple 公证。 | Developer ID signature and Apple notarization verified. |'
      : '| macOS | 仅有临时签名，未经 Apple 公证。首次打开可能被拦截。 | Ad hoc signature only. Gatekeeper may block the app because it is not notarized. |',
    '',
    '请确认下载来源可信，并用 `SHA256SUMS.txt` 核对文件。  ',
    'Verify the download source and check the file against `SHA256SUMS.txt`.',
    '',
  ].join('\n')
}

async function assemble(input, output) {
  const notes = await signingNotes(input)
  // 文件名由当前版本和平台清单生成，校验清单中的文本只用于比对。
  await fs.mkdir(output)
  let sums = ''
  for (const target of Object.keys(targets)) {
    const dir = path.join(input, productName + '-' + target)
    const files = packagesFor(target)
    const expected = await fs.readFile(path.join(dir, 'SHA256SUMS.txt'), 'utf8')
    let actual = ''
    for (const file of files) {
      actual += await checksum(dir, file)
      await fs.copyFile(path.join(dir, file), path.join(output, file))
    }
    assert.equal(actual, expected, '安装包校验失败 ' + target)
    sums += actual
  }
  await fs.writeFile(path.join(output, 'SHA256SUMS.txt'), sums)
  return downloadNotes() + '\n' + notes
}

if (require.main === module) {
  checkRelease(process.env)
  if (process.argv[2] === 'assemble') {
    assemble('artifacts', 'distribution')
      .then(notes => fs.writeFile('release-notes.md', notes))
      .catch(error => { console.error(error.message); process.exitCode = 1 })
  }
}
module.exports = { checkVersion, checkRelease, packagesFor, checksum, signingNotes, assemble }
