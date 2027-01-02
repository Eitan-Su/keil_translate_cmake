// 同一提交只选一次版本。准备打包时和实际发布前各检查一次远端状态。
const assert = require('node:assert/strict')
const { execFileSync } = require('node:child_process')
const fs = require('node:fs')
const { parseTag, newer } = require('../electron/updates.cjs')
const { version } = require('../package.json')
const { checkRelease, checkVersion } = require('./release.cjs')

function gh(...args) {
  return execFileSync('gh', args, { encoding: 'utf8', stdio: ['ignore', 'pipe', 'inherit'] }).trim()
}

// package.json 给出起始版本。普通推送递增补丁号，预发行版在同一系列内递增序号。
function nextTag(base, tags, commit) {
  const floor = parseTag(base)
  assert.ok(floor, '无效的起始版本')
  const series = base.slice(0, base.lastIndexOf('.') + 1)
  let latest
  let existing
  for (const [name, sha] of tags) {
    const candidate = parseTag(name)
    if (!candidate || candidate.preview !== floor.preview) continue
    if (floor.preview && !name.startsWith(series)) continue
    if (!latest || newer(candidate, latest)) latest = candidate
    if (sha === commit && (!existing || newer(candidate, existing))) existing = candidate
  }
  if (existing) {
    assert.ok(!newer(floor, existing), '该提交的标签低于应用起始版本')
    return existing.tag
  }
  if (!latest || newer(floor, latest)) return base
  const next = latest.tag.replace(/\d+$/, value => String(Number(value) + 1))
  assert.ok(parseTag(next), '版本号超出允许范围')
  return next
}

function planRelease(env, commit, run = gh) {
  const base = 'v' + version
  checkVersion(base)
  const repo = 'repos/' + env.GITHUB_REPOSITORY
  const main = env.GITHUB_REF_TYPE === 'branch'
  if (main) {
    assert.ok(env.GITHUB_EVENT_NAME === 'push' && env.GITHUB_REF_NAME === 'main')
    assert.equal(commit, env.GITHUB_SHA)
    if (run('api', repo + '/git/ref/heads/main', '--jq', '.object.sha') !== commit) {
      if (env.GITHUB_STEP_SUMMARY) console.log('::notice::A newer commit is already on main. Skipping the outdated release.')
      return ''
    }
  } else {
    checkRelease(env)
  }
  const list = (endpoint, filter) => run('api', '--paginate', repo + endpoint + '?per_page=100', '--jq', filter)
    .split(/\r?\n/).filter(Boolean)
  const tags = new Map(list('/tags', '.[] | [.name, .commit.sha] | @tsv').map(line => line.split('\t')))
  const published = new Set()
  for (const line of list('/releases', '.[] | [.tag_name, .target_commitish, .draft] | @tsv')) {
    const [name, target, draft] = line.split('\t')
    if (draft === 'false') published.add(name)
    // 上传中断的草稿仍占用版本。原提交可继续上传，新提交选择下一版。
    else if (!tags.has(name)) tags.set(name, target)
  }
  const tag = main ? nextTag(base, tags, commit) : env.GITHUB_REF_NAME
  if (!main || tags.has(tag)) assert.equal(tags.get(tag), commit, '标签指向了不同的提交')
  if (published.has(tag)) {
    assert.equal(tags.get(tag), commit, '发行版本已被占用')
    if (env.GITHUB_STEP_SUMMARY) console.log('::notice::This commit was already published as ' + tag)
    return ''
  }
  if (env.GITHUB_STEP_SUMMARY) console.log('Release ' + tag + ' for ' + commit)
  return tag
}

if (require.main === module) {
  const commit = execFileSync('git', ['rev-parse', 'HEAD'], { encoding: 'utf8' }).trim()
  const tag = planRelease(process.env, commit)
  fs.appendFileSync(process.env.GITHUB_OUTPUT, 'tag=' + tag + '\n')
}
module.exports = { gh, nextTag, planRelease }
