const { test } = require('node:test')
const assert = require('node:assert/strict')
const fs = require('node:fs/promises')
const os = require('node:os')
const path = require('node:path')
const { checkVersion, checkRelease, packagesFor, checksum, signingNotes, assemble } = require('../scripts/release.cjs')
const { nextTag, planRelease } = require('../scripts/plan-release.cjs')
const { publish, verifyUploads } = require('../scripts/publish-release.cjs')
const { sign, signingConfig } = require('../scripts/sign-package.cjs')
const { name, productName, version } = require('../package.json')

const main = {
  GITHUB_EVENT_NAME: 'push', GITHUB_REF_TYPE: 'branch', GITHUB_REF_NAME: 'main',
  GITHUB_REPOSITORY: 'owner/repo', GITHUB_SHA: 'a'.repeat(40), RELEASE_TAG: 'v' + version,
}

function remote({ head = main.GITHUB_SHA, tags = '', releases = '' } = {}) {
  return (...args) => {
    assert.equal(args[0], 'api')
    if (args[1] === 'repos/owner/repo/git/ref/heads/main') return head
    if (args[2] === 'repos/owner/repo/tags?per_page=100') return tags
    if (args[2] === 'repos/owner/repo/releases?per_page=100') return releases
    throw Error('Unexpected command ' + args.join(' '))
  }
}

test('main starts at the package version and advances numerically within a release channel', () => {
  assert.equal(nextTag('v2.0.0', [], 'new'), 'v2.0.0')
  const tags = [['v1.2.0', 'a'], ['v2.0.2', 'b'], ['v2.0.10', 'c'], ['v3.0.0-beta.7', 'd'], ['other', 'e']]
  assert.equal(nextTag('v2.0.0', tags, 'new'), 'v2.0.11')
  assert.equal(nextTag('v2.0.0', tags, 'c'), 'v2.0.10')
  assert.equal(nextTag('v2.1.0', tags, 'new'), 'v2.1.0')
  assert.equal(nextTag('v3.0.0-beta.1', tags, 'new'), 'v3.0.0-beta.8')
  assert.equal(nextTag('v3.0.0-rc.1', tags, 'new'), 'v3.0.0-rc.1')
  assert.throws(() => nextTag('v1.0.0', [['v1.0.9007199254740991', 'old']], 'new'))
})

test('only publish the checked main commit, reuse interrupted drafts and skip reruns', () => {
  const { GITHUB_SHA: sha, RELEASE_TAG: tag } = main
  const record = tag + '\t' + sha
  assert.equal(planRelease(main, sha, remote()), tag)
  assert.equal(planRelease(main, sha, remote({ tags: record })), tag)
  assert.equal(planRelease(main, sha, remote({ releases: record + '\ttrue' })), tag)
  assert.equal(planRelease(main, sha, remote({ tags: record, releases: record + '\tfalse' })), '')
  assert.equal(planRelease(main, sha, remote({ head: 'newer' })), '')
  assert.throws(() => planRelease(main, 'other', remote()))
  assert.throws(() => planRelease(main, sha, remote({ releases: record + '\tfalse' })), /占用/)
  assert.equal(checkRelease(main), tag)
  for (const override of [{ GITHUB_EVENT_NAME: 'pull_request' }, { GITHUB_EVENT_NAME: 'workflow_dispatch' },
    { GITHUB_REF_NAME: 'feature' }, { RELEASE_TAG: '' }, { RELEASE_TAG: 'v1.0.0' }]) {
    assert.throws(() => checkRelease({ ...main, ...override }))
  }
  const manual = { ...main, GITHUB_REF_TYPE: 'tag', GITHUB_REF_NAME: tag }
  assert.equal(planRelease(manual, sha, remote({ tags: record })), tag)
  assert.throws(() => planRelease(manual, sha, remote({ tags: tag + '\tdifferent' })), /不同的提交/)
})

test('missing, duplicate, unfinished and changed GitHub assets cannot be published', () => {
  const expected = new Map([['file', 'sha256:abc']])
  const file = { name: 'file', state: 'uploaded', digest: 'sha256:abc' }
  verifyUploads([file], expected)
  for (const bad of [[], [file, file], [{ ...file, name: 'other' }], [{ ...file, state: 'starter' }],
    [{ ...file, digest: 'sha256:xyz' }]]) assert.throws(() => verifyUploads(bad, expected))
})

test('release tag matches both manifest versions', () => {
  assert.equal(name, 'keil2cmake')
  assert.equal(productName, 'Keil2CMake')
  checkVersion('v' + version)
  for (const invalid of [version, 'v1.0.0-unknown', 'v1.0.1', 'v' + version + '/test']) {
    assert.throws(() => checkVersion(invalid))
  }
})

test('a matching tag without credentials selects the native package defaults independently', async t => {
  const root = await fs.mkdtemp(path.join(os.tmpdir(), 'signing-'))
  t.after(() => fs.rm(root, { recursive: true, force: true }))
  const env = {
    GITHUB_EVENT_NAME: 'push', GITHUB_REF_TYPE: 'tag', GITHUB_REF_NAME: 'v' + version,
    WIN_CSC_LINK: '', CSC_LINK: '', AZURE_SIGNING_ENDPOINT: '',
  }
  for (const [platform, mode] of [['win32', 'unsigned'], ['darwin', 'adhoc']]) {
    const output = path.join(root, platform)
    await sign(platform, { ...env, GITHUB_OUTPUT: output })
    assert.equal(await fs.readFile(output, 'utf8'), 'mode=' + mode + '\n')
    await sign(platform, { ...main, GITHUB_OUTPUT: output + '-main' })
    assert.equal(await fs.readFile(output + '-main', 'utf8'), 'mode=' + mode + '\n')
  }
  assert.equal(signingConfig('darwin', { WIN_CSC_LINK: 'windows' }), null)
  assert.equal(signingConfig('win32', { APPLE_ID: 'apple' }), null)
  await assert.rejects(sign('win32', { ...env, GITHUB_REF_NAME: 'invalid' }), /版本标签/)
  await assert.rejects(sign('darwin', { ...env, GITHUB_EVENT_NAME: 'pull_request' }), /Git 标签/)
  await assert.rejects(sign('win32', { ...env, GITHUB_REF_TYPE: 'branch' }), /Git 标签/)
})

test('incomplete or conflicting credentials fail instead of selecting default packages', () => {
  assert.throws(() => signingConfig('win32', { WIN_CSC_KEY_PASSWORD: 'password' }), /WIN_CSC_LINK/)
  assert.throws(() => signingConfig('win32', { WIN_CSC_LINK: ' ' }), /WIN_CSC_LINK/)
  assert.throws(() => signingConfig('win32', { AZURE_CLIENT_SECRET: 'test' }), /AZURE_SIGNING_ENDPOINT/)
  assert.throws(() => signingConfig('win32', { AZURE_SIGNING_ENDPOINT: 'https://eus.codesigning.azure.net' }), /AZURE_CLIENT_SECRET/)
  assert.throws(() => signingConfig('win32', { AZURE_SIGNING_PROFILE: 'profile', WIN_CSC_LINK: 'test' }), /PFX/)
  assert.throws(() => signingConfig('darwin', { CSC_LINK: 'test' }), /APPLE_APP_SPECIFIC_PASSWORD/)
  assert.throws(() => signingConfig('darwin', { APPLE_ID: 'test' }), /CSC_LINK/)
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

test('release notes use verified signing states and require both Macs to agree', async t => {
  const root = await fs.mkdtemp(path.join(os.tmpdir(), 'signing-'))
  t.after(() => fs.rm(root, { recursive: true, force: true }))
  async function record(target, state) {
    const dir = path.join(root, productName + '-' + target)
    await fs.mkdir(dir, { recursive: true })
    await fs.writeFile(path.join(dir, 'SIGNING.txt'), state)
  }
  await record('Windows-X64', 'authenticode\r\n')
  await record('macOS-ARM64', 'adhoc\n')
  await assert.rejects(signingNotes(root), { code: 'ENOENT' })
  await record('macOS-X64', 'adhoc\n')
  const windowsOnly = await signingNotes(root)
  assert.match(windowsOnly, /Authenticode/)
  assert.match(windowsOnly, /未经 Apple 公证/)
  await record('macOS-X64', 'notarized')
  await assert.rejects(signingNotes(root), /签名状态不同/)
  await record('macOS-ARM64', 'notarized')
  const both = await signingNotes(root)
  assert.match(both, /Authenticode/)
  assert.match(both, /Apple notarization verified/)
  assert.doesNotMatch(both, /SmartScreen|Gatekeeper/)
  await record('Windows-X64', 'unsigned')
  const macOnly = await signingNotes(root)
  assert.match(macOnly, /SmartScreen/)
  assert.match(macOnly, /Developer ID/)
  await record('macOS-ARM64', 'other')
  await assert.rejects(signingNotes(root), /未知的 macOS/)
  await record('Windows-X64', 'unsigned\nextra')
  await assert.rejects(signingNotes(root), /未知的 Windows/)
})

test('assemble four separate artifacts and reject changed or missing packages', async t => {
  const root = await fs.mkdtemp(path.join(os.tmpdir(), 'release-'))
  t.after(() => fs.rm(root, { recursive: true, force: true }))
  const files = []
  for (const target of ['Windows-X64', 'Linux-X64', 'macOS-ARM64', 'macOS-X64']) {
    const dir = path.join(root, productName + '-' + target)
    await fs.mkdir(dir)
    if (target.startsWith('Windows')) await fs.writeFile(path.join(dir, 'SIGNING.txt'), 'unsigned\r\n')
    if (target.startsWith('macOS')) await fs.writeFile(path.join(dir, 'SIGNING.txt'), 'adhoc\n')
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
  const notes = await assemble(root, output)
  assert.match(notes, /Unsigned/)
  assert.match(notes, /Gatekeeper/)
  assert.doesNotMatch(notes, /Authenticode|Developer ID/)
  for (const file of [...files, 'SHA256SUMS.txt']) {
    assert.ok(notes.includes('/releases/download/v' + version + '/' + file + ')'))
  }
  assert.equal(new Set(files).size, 8)
  assert.deepEqual((await fs.readdir(output)).sort(), [...files, 'SHA256SUMS.txt'].sort())
  const sums = await fs.readFile(path.join(output, 'SHA256SUMS.txt'), 'utf8')
  assert.equal(sums, (await Promise.all(files.map(f => checksum(output, f)))).join(''))

  // 本地模拟 GitHub 草稿、上传和公开三个阶段，测试中不执行远程写入。
  await fs.writeFile(path.join(root, 'release-notes.md'), notes)
  const draft = {
    id: 42, draft: true, tag_name: main.RELEASE_TAG, name: productName + ' ' + main.RELEASE_TAG,
    target_commitish: main.GITHUB_SHA, prerelease: version.includes('-'),
  }
  const assets = await Promise.all([...files, 'SHA256SUMS.txt'].map(async name => ({
    name, state: 'uploaded', digest: 'sha256:' + (await checksum(output, name)).slice(0, 64),
  })))
  const events = []
  function fakeGitHub(...args) {
    if (args[1] === '--method' && args[2] === 'POST') {
      assert.ok(args.includes('target_commitish=' + main.GITHUB_SHA) && args.includes('draft=true'))
      events.push('draft')
      return JSON.stringify(draft)
    }
    if (args[0] === 'release') {
      assert.deepEqual(args.slice(0, 3), ['release', 'upload', main.RELEASE_TAG])
      assert.equal(args.length, 12)
      events.push('upload')
      return ''
    }
    if (args[1] === 'repos/owner/repo/releases/42') return JSON.stringify({ ...draft, assets })
    if (args[1] === '--method' && args[2] === 'PATCH') {
      assert.equal(args[3], 'repos/owner/repo/releases/42')
      assert.ok(args.includes('draft=false') && args.includes('make_latest=' + !draft.prerelease))
      events.push('publish')
      return JSON.stringify({ ...draft, draft: false, html_url: 'https://example.org/release' })
    }
    return remote()(...args)
  }
  await publish(main, main.GITHUB_SHA, fakeGitHub, output)
  assert.deepEqual(events, ['draft', 'upload', 'publish'])
  events.length = 0
  assets[0].digest = 'sha256:incorrect'
  await assert.rejects(publish(main, main.GITHUB_SHA, fakeGitHub, output), /GitHub 文件校验失败/)
  assert.deepEqual(events, ['draft', 'upload'])

  const file = path.join(root, productName + '-Windows-X64', files[0])
  await fs.appendFile(file, 'changed')
  await assert.rejects(assemble(root, path.join(root, 'changed')), /校验失败/)
  await fs.unlink(file)
  await assert.rejects(assemble(root, path.join(root, 'missing')), { code: 'ENOENT' })
})
