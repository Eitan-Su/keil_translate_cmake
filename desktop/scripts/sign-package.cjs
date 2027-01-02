// 仅用于通过版本检查的发行标签。编译、试运行和校验和计算均在独立步骤完成。
const path = require('node:path')
const { checkVersion } = require('./release.cjs')

function signingConfig(platform, env) {
  function requireValues(...keys) {
    const missing = keys.filter(key => !env[key]?.trim())
    if (missing.length) throw Error('缺少发行签名配置 ' + missing.join(', '))
  }

  if (platform === 'darwin') {
    requireValues('CSC_LINK', 'CSC_KEY_PASSWORD', 'APPLE_TEAM_ID', 'APPLE_ID', 'APPLE_APP_SPECIFIC_PASSWORD')
    if (!/^[A-Z0-9]{10}$/.test(env.APPLE_TEAM_ID)) throw Error('APPLE_TEAM_ID 格式错误')
    return {
      forceCodeSigning: true,
      mac: {
        type: 'distribution', identity: env.APPLE_TEAM_ID, hardenedRuntime: true, notarize: true,
        entitlements: 'icons/release.plist', entitlementsInherit: 'icons/release.plist',
      },
      dmg: { sign: true, writeUpdateInfo: false },
    }
  }
  if (platform !== 'win32') throw Error('发行签名需要在 Windows 或 macOS 上执行')
  const win = { signExecutable: true, signExts: ['.pyd'] }
  if (env.AZURE_SIGNING_ENDPOINT) {
    requireValues('AZURE_TENANT_ID', 'AZURE_CLIENT_ID', 'AZURE_CLIENT_SECRET',
      'AZURE_SIGNING_ACCOUNT', 'AZURE_SIGNING_PROFILE', 'AZURE_SIGNING_PUBLISHER')
    if (!/^https:\/\/[a-z0-9-]+\.codesigning\.azure\.net\/?$/.test(env.AZURE_SIGNING_ENDPOINT)) {
      throw Error('请填写 Microsoft Artifact Signing 的区域服务地址')
    }
    win.azureSignOptions = {
      endpoint: env.AZURE_SIGNING_ENDPOINT, publisherName: env.AZURE_SIGNING_PUBLISHER,
      codeSigningAccountName: env.AZURE_SIGNING_ACCOUNT, certificateProfileName: env.AZURE_SIGNING_PROFILE,
      fileDigest: 'SHA256', timestampDigest: 'SHA256',
    }
  } else {
    requireValues('WIN_CSC_LINK', 'WIN_CSC_KEY_PASSWORD')
    win.signtoolOptions = { signingHashAlgorithms: ['sha256'], rfc3161TimeStampServer: 'http://timestamp.digicert.com' }
  }
  return { forceCodeSigning: true, win }
}

async function sign() {
  const env = process.env
  if (env.GITHUB_EVENT_NAME !== 'push' || env.GITHUB_REF_TYPE !== 'tag') {
    throw Error('发行签名需要与应用版本一致的 Git 标签')
  }
  checkVersion(env.GITHUB_REF_NAME)
  const config = signingConfig(process.platform, env)
  const { build } = require('electron-builder')
  const files = await build({ projectDir: path.resolve(__dirname, '..'), config, publish: 'never' })
  if (process.platform === 'darwin') {
    // electron-builder 在生成 ZIP 之前公证并装订 .app。DMG 签名之后再单独公证磁盘映像。
    const images = files.filter(file => file.endsWith('.dmg'))
    if (images.length !== 1) throw Error('每个 macOS 架构需要一个 DMG')
    const { notarize } = require('@electron/notarize')
    await notarize({
      appPath: images[0], appleId: env.APPLE_ID,
      appleIdPassword: env.APPLE_APP_SPECIFIC_PASSWORD, teamId: env.APPLE_TEAM_ID,
    })
  }
}

if (require.main === module) sign().catch(error => { console.error(error.message); process.exitCode = 1 })
module.exports = { signingConfig }
