const assert = require('node:assert/strict')
const { createHash } = require('node:crypto')
const { createReadStream } = require('node:fs')
const fs = require('node:fs/promises')
const path = require('node:path')
const { parseTag } = require('../electron/updates.cjs')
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

function packagesFor(target) {
  return targets[target].map(file => name + '-' + version + '-' + file)
}

async function checksum(dir, file) {
  const source = path.join(dir, file)
  const stat = await fs.lstat(source)
  assert.ok(stat.isFile() && stat.size > 0, '缺少有效的安装包 ' + file)
  const hash = createHash('sha256')
  for await (const data of createReadStream(source)) hash.update(data)
  return hash.digest('hex') + '  ' + file + '\n'
}

async function assemble(input, output) {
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
}

if (require.main === module) {
  checkVersion(process.env.GITHUB_REF_NAME)
  if (process.argv[2] === 'assemble') {
    assemble('artifacts', 'distribution').catch(error => { console.error(error.message); process.exitCode = 1 })
  }
}
module.exports = { checkVersion, packagesFor, checksum, assemble }
