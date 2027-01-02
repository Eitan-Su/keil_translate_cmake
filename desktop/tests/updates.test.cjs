const { test } = require('node:test')
const assert = require('node:assert/strict')
const { checkUpdates, parseTag, releasePage, selectUpdate } = require('../electron/updates.cjs')

function releases(...tags) {
  return tags.map(tag_name => ({ tag_name, prerelease: tag_name.includes('-'), draft: false }))
}

test('stable installations skip drafts and previews and compare numeric versions', () => {
  const entries = [
    { tag_name: 'v4.0.0', draft: true },
    { tag_name: 'v3.9.0', prerelease: true },
    { tag_name: 'v3.0.0-beta.1', prerelease: false },
    ...releases('v2.9.0', 'v2.10.0', 'v2.9.2'),
  ]
  assert.deepEqual(selectUpdate('2.9.0', entries), { status: 'available', tag: 'v2.10.0' })
  assert.deepEqual(selectUpdate('2.10.0', entries), { status: 'current' })
  assert.deepEqual(selectUpdate('3.0.0', entries), { status: 'current' })
  assert.deepEqual(selectUpdate('1.0.0', releases('v2.0.0-beta.1')), { status: 'empty' })
})

test('beta and RC installations graduate to the stable version', () => {
  for (const [current, next] of [['beta.2', '-beta.11'], ['beta.11', '-rc.1'], ['rc.7', '']]) {
    const tag = 'v2.0.0' + next
    const entries = releases(tag, 'v2.0.0-' + current)
    assert.deepEqual(selectUpdate('2.0.0-' + current, entries), { status: 'available', tag })
  }
  assert.deepEqual(selectUpdate('2.0.0-rc.1', releases('v2.0.0-beta.10')), { status: 'current' })
})

test('only project release pages are opened', () => {
  const base = 'https://github.com/Eitan-Su/keil_translate_cmake/releases'
  assert.equal(releasePage(), base)
  assert.equal(releasePage('v2.0.1'), base + '/tag/v2.0.1')
  for (const tag of ['1', 'v02.0.1', 'v1.2.3-rc.03', 'v2.0.0/../x', 'https://invalid.example',
    'v2.0.0?url=x', 'v2.0.0\n', 'v999999999999999999.2.1', {}, null]) {
    assert.equal(parseTag(tag), null)
    assert.throws(() => releasePage(tag))
  }
})

test('check uses the public API without credentials or project data', async () => {
  let observed
  const result = await checkUpdates('2.1.0', async (url, options) => {
    observed = { url, options }
    return Response.json([{ tag_name: 'v2.1.1', html_url: 'https://invalid.example', body: '<script>' }])
  })
  assert.equal(observed.url, 'https://api.github.com/repos/Eitan-Su/keil_translate_cmake/releases?per_page=100')
  assert.equal(observed.options.credentials, 'omit')
  assert.equal(observed.options.redirect, 'error')
  assert.equal(observed.options.body, undefined)
  assert.ok(observed.options.signal instanceof AbortSignal)
  assert.deepEqual(result, { status: 'available', tag: 'v2.1.1' })
})

test('offline, rate-limited and empty release lists are distinct from up to date', async () => {
  for (const [status, request] of [
    ['empty', async () => Response.json([])],
    ['limited', async () => new Response(null, { status: 403 })],
    ['limited', async () => new Response(null, { status: 429 })],
    ['error', async () => new Response(null, { status: 503 })],
    ['error', async () => new Response('<html>')],
    ['error', async () => Response.json({})],
    ['error', async () => { throw Error('offline') }],
  ]) assert.deepEqual(await checkUpdates('2.0.0', request), { status })
})
