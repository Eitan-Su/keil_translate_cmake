// 仅发布同一轮原生构建在汇总步骤中核验过的文件。
const assert = require('node:assert/strict')
const { execFileSync } = require('node:child_process')
const fs = require('node:fs')
const path = require('node:path')
const { productName } = require('../package.json')
const { checkRelease, checksum } = require('./release.cjs')
const { gh, planRelease } = require('./plan-release.cjs')

function verifyUploads(assets, expected) {
  assert.equal(assets.length, expected.size, '上传文件数量不符')
  assert.equal(new Set(assets.map(asset => asset.name)).size, assets.length, '重复的发行文件名')
  for (const asset of assets) {
    assert.equal(asset.state, 'uploaded')
    assert.ok(expected.has(asset.name), '未知的发布文件')
    assert.equal(asset.digest, expected.get(asset.name), 'GitHub 文件校验失败 ' + asset.name)
  }
}

async function publish(env, commit, run = gh, dir = 'distribution') {
  const tag = checkRelease(env)
  const planned = planRelease(env, commit, run)
  if (!planned) return
  assert.equal(planned, tag, '远端版本已变化，请重新构建')
  const files = fs.readdirSync(dir)
  assert.ok(files.length === 9 && files.includes('SHA256SUMS.txt'), '需要八个安装包和一份校验清单')
  const expected = new Map()
  for (const file of files) expected.set(file, 'sha256:' + (await checksum(dir, file)).slice(0, 64))

  const endpoint = 'repos/' + env.GITHUB_REPOSITORY + '/releases'
  const name = productName + ' ' + tag
  const preview = tag.includes('-')
  const id = run('api', '--paginate', endpoint + '?per_page=100', '--jq',
    '.[] | select(.tag_name == "' + tag + '") | .id')
  if (id) assert.match(id, /^\d+$/, '该版本对应多个发行记录')
  const draft = id
    ? JSON.parse(run('api', endpoint + '/' + id))
    : JSON.parse(run('api', '--method', 'POST', endpoint,
      '-f', 'tag_name=' + tag, '-f', 'target_commitish=' + commit, '-f', 'name=' + name,
      '-F', 'draft=true', '-F', 'prerelease=' + preview, '-F', 'generate_release_notes=true',
      '-f', 'body=' + fs.readFileSync(path.join(dir, '..', 'release-notes.md'), 'utf8')))
  // 只允许续传本项目自动创建、指向同一提交的草稿。保留人工草稿及已发布的文件。
  assert.ok(draft.draft && draft.tag_name === tag && draft.target_commitish === commit && draft.name === name)
  if (id) assert.equal(draft.author.login, 'github-actions[bot]')
  const url = endpoint + '/' + draft.id
  run('release', 'upload', tag, ...(id ? ['--clobber'] : []), ...files.map(file => path.join(dir, file)))
  const uploaded = JSON.parse(run('api', url))
  assert.ok(uploaded.draft && uploaded.tag_name === tag && uploaded.target_commitish === commit)
  verifyUploads(uploaded.assets, expected)
  const release = JSON.parse(run('api', '--method', 'PATCH', url, '-F', 'draft=false', '-f', 'make_latest=' + !preview))
  assert.ok(!release.draft && release.prerelease === preview && release.tag_name === tag)
  if (env.GITHUB_STEP_SUMMARY) {
    console.log(release.html_url)
    fs.appendFileSync(env.GITHUB_STEP_SUMMARY, '[Keil2CMake ' + tag + '](' + release.html_url + ')\n')
  }
}

if (require.main === module) {
  const commit = execFileSync('git', ['rev-parse', 'HEAD'], { encoding: 'utf8' }).trim()
  publish(process.env, commit).catch(error => { console.error(error.message); process.exitCode = 1 })
}
module.exports = { publish, verifyUploads }
