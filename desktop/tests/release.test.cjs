const { test } = require('node:test')
const assert = require('node:assert/strict')
const fs = require('node:fs/promises')
const os = require('node:os')
const path = require('node:path')
const { checkVersion, packagesFor, checksum, assemble } = require('../scripts/release.cjs')
const { signingConfig } = require('../scripts/sign-package.cjs')
const { name, productName, version } = require('../package.json')

test('release tag matches both manifest versions', () => {
  assert.equal(name, 'keil2cmake')
  assert.equal(productName, 'Keil2CMake')
  checkVersion('v' + version)
  for (const invalid of [version, 'v1.0.0-unknown', 'v1.0.1', 'v' + version + '/test']) {
    assert.throws(() => checkVersion(invalid))
  }
})

test('missing signing identities cannot produce a release configuration', () => {
  assert.throws(() => signingConfig('win32', {}), /WIN_CSC_LINK/)
  assert.throws(() => signingConfig('win32', { AZURE_SIGNING_ENDPOINT: 'https://eus.codesigning.azure.net' }), /AZURE_CLIENT_SECRET/)
  assert.throws(() => signingConfig('darwin', {}), /APPLE_APP_SPECIFIC_PASSWORD/)
  assert.throws(() => signingConfig('linux', {}))
})

test('both Windows signing backends require Authenticode and SHA256 timestamps', () => {
  const pfx = signingConfig('win32', { WIN_CSC_LINK: 'test', WIN_CSC_KEY_PASSWORD: 'example' })
  assert.equal(pfx.forceCodeSigning, true)
  assert.equal(pfx.win.signExecutable, true)
  assert.deepEqual(pfx.win.signtoolOptions.signingHashAlgorithms, ['sha256'])
  const env = {
    AZURE_SIGNING_ENDPOINT: 'https://eus.codesigning.azure.net/', AZURE_TENANT_ID: 'tenant',
    AZURE_CLIENT_ID: 'id', AZURE_CLIENT_SECRET: 'example', AZURE_SIGNING_ACCOUNT: 'account',
    AZURE_SIGNING_PROFILE: 'profile', AZURE_SIGNING_PUBLISHER: 'publisher',
  }
  const azure = signingConfig('win32', env)
  assert.equal(azure.forceCodeSigning, true)
  assert.equal(azure.win.azureSignOptions.timestampDigest, 'SHA256')
  assert.ok(!JSON.stringify([pfx, azure]).includes('example'))
  assert.throws(() => signingConfig('win32', { ...env, AZURE_SIGNING_ENDPOINT: 'https://invalid.example' }))
})

test('macOS distribution overrides ad hoc signing for app and DMG', () => {
  const config = signingConfig('darwin', {
    CSC_LINK: 'test', CSC_KEY_PASSWORD: 'example', APPLE_ID: 'apple', APPLE_TEAM_ID: 'TESTTEAM01',
    APPLE_APP_SPECIFIC_PASSWORD: 'example',
  })
  assert.equal(config.mac.identity, 'TESTTEAM01')
  assert.equal(config.forceCodeSigning, true)
  assert.equal(config.mac.hardenedRuntime, true)
  assert.equal(config.mac.notarize, true)
  assert.equal(config.dmg.sign, true)
  assert.ok(!JSON.stringify(config).includes('example'))
})

test('assemble four separate artifacts and reject changed or missing packages', async t => {
  const root = await fs.mkdtemp(path.join(os.tmpdir(), 'release-'))
  t.after(() => fs.rm(root, { recursive: true, force: true }))
  const files = []
  for (const target of ['Windows-X64', 'Linux-X64', 'macOS-ARM64', 'macOS-X64']) {
    const dir = path.join(root, productName + '-' + target)
    await fs.mkdir(dir)
    let sums = ''
    for (const file of packagesFor(target)) {
      files.push(file)
      await fs.writeFile(path.join(dir, file), 'sample ' + file)
      sums += await checksum(dir, file)
    }
    await fs.writeFile(path.join(dir, 'SHA256SUMS.txt'), sums)
    await fs.writeFile(path.join(dir, 'unrelated.txt'), 'excluded')
  }
  const output = path.join(root, 'out')
  await assemble(root, output)
  assert.equal(new Set(files).size, 8)
  assert.deepEqual((await fs.readdir(output)).sort(), [...files, 'SHA256SUMS.txt'].sort())
  const sums = await fs.readFile(path.join(output, 'SHA256SUMS.txt'), 'utf8')
  assert.equal(sums, (await Promise.all(files.map(f => checksum(output, f)))).join(''))
  const file = path.join(root, productName + '-Windows-X64', files[0])
  await fs.appendFile(file, 'changed')
  await assert.rejects(assemble(root, path.join(root, 'changed')), /校验失败/)
  await fs.unlink(file)
  await assert.rejects(assemble(root, path.join(root, 'missing')), { code: 'ENOENT' })
})
