const repository = 'https://github.com/Eitan-Su/keil_translate_cmake'
const releases = repository + '/releases'
const endpoint = 'https://api.github.com/repos/Eitan-Su/keil_translate_cmake/releases?per_page=100'

// 发布任务和客户端共用同一版本规则，只接受 vX.Y.Z、vX.Y.Z-beta.N 和 vX.Y.Z-rc.N。
function parseTag(tag) {
  if (typeof tag !== 'string') return null
  const match = /^v(0|[1-9]\d*)\.(0|[1-9]\d*)\.(0|[1-9]\d*)(?:-(beta|rc)\.(0|[1-9]\d*))?$/.exec(tag)
  if (!match) return null
  const [, major, minor, patch, stage, build] = match
  const parts = [Number(major), Number(minor), Number(patch), stage === 'beta' ? 0 : stage === 'rc' ? 1 : 2, Number(build || 0)]
  return parts.every(Number.isSafeInteger) ? { tag, parts, preview: !!stage } : null
}

function newer(a, b) {
  for (let i = 0; i < a.parts.length; i++) {
    if (a.parts[i] !== b.parts[i]) return a.parts[i] > b.parts[i]
  }
  return false
}

function selectUpdate(version, entries) {
  const current = parseTag('v' + version)
  if (!current || !Array.isArray(entries)) throw Error('版本信息格式错误')
  let latest
  for (const entry of entries) {
    const candidate = parseTag(entry?.tag_name)
    if (!candidate || entry.draft || (!current.preview && (candidate.preview || entry.prerelease))) continue
    if (!latest || newer(candidate, latest)) latest = candidate
  }
  if (!latest) return { status: 'empty' }
  return newer(latest, current) ? { status: 'available', tag: latest.tag } : { status: 'current' }
}

// 所有外部地址由主进程构造，忽略远端提供的 URL 和正文。
function releasePage(tag) {
  if (tag === undefined) return releases
  if (!parseTag(tag)) throw Error('无效的版本标签')
  return releases + '/tag/' + tag
}

async function checkUpdates(version, request) {
  try {
    const response = await request(endpoint, {
      headers: { Accept: 'application/vnd.github+json', 'User-Agent': 'Keil2CMake-Desktop' },
      credentials: 'omit', redirect: 'error', cache: 'no-store', signal: AbortSignal.timeout(10000),
    })
    if ([403, 429].includes(response.status)) return { status: 'limited' }
    if (!response.ok) return { status: 'error' }
    return selectUpdate(version, await response.json())
  } catch {
    return { status: 'error' }
  }
}

module.exports = { repository, parseTag, newer, selectUpdate, releasePage, checkUpdates }
