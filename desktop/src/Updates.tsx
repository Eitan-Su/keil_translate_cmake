import { useCallback, useEffect, useState } from 'react'
import { ArrowUpRight, Bell, CircleCheck, CircleAlert, CloudDownload, RefreshCw } from 'lucide-react'
import { Toggle } from './controls'
import { api, messageOf, readLocal, type UpdateResult } from './model'

interface SavedCheck {
  version: string
  time: number
  result: UpdateResult
}

export function useUpdates(version: string, automatic: boolean) {
  const [checking, setChecking] = useState(false)
  const [result, setResult] = useState<UpdateResult>()
  const check = useCallback(async (background: boolean) => {
    setChecking(true)
    try {
      const reply = await api.checkUpdates(background)
      if (!reply) return
      setResult(reply)
      localStorage.setItem('releaseCheck', JSON.stringify({ version, time: Date.now(), result: reply }))
    } catch {
      setResult({ status: 'error' })
    } finally {
      setChecking(false)
    }
  }, [version])

  useEffect(() => {
    if (!automatic || !version) return
    const saved = readLocal<SavedCheck | null>('releaseCheck', null)
    const elapsed = Date.now() - (saved?.time ?? 0)
    if (saved?.version === version && elapsed >= 0 && elapsed < 24 * 60 * 60 * 1000) {
      setResult(saved.result)
    } else {
      void check(true)
    }
  }, [automatic, version, check])

  return { version, checking, check: () => check(false), result }
}

export function UpdatePanel({ updates, automatic, change, notify }: {
  updates: ReturnType<typeof useUpdates>
  automatic: boolean
  change: (checked: boolean) => void
  notify: (text: string) => void
}) {
  const { version, checking, check, result } = updates
  const tag = result?.status === 'available' ? result.tag : undefined
  const status = {
    available: '发现新版本 ' + tag,
    current: '当前已是最新版本',
    empty: '暂无可用的发布版本',
    limited: 'GitHub 请求受限，请稍后重试',
    error: '检查失败，请检查网络后重试',
  }
  return (
    <section className="panel updates">
      <header className="panel-heading">
        <h3><CloudDownload/>版本更新<small>v{version} · {version.includes('-') ? '含测试版' : '仅正式版'}</small></h3>
        <div className="actions">
          <button className="btn" disabled={checking || !version} onClick={check}>
            <RefreshCw className={checking ? 'spin' : ''}/>{checking ? '检查中…' : '检查更新'}
          </button>
          <button className={tag ? 'btn primary' : 'text-btn'}
            onClick={() => api.openRelease(tag).catch(error => notify(messageOf(error)))}>
            {tag ? '查看新版' : '发布记录'}<ArrowUpRight/>
          </button>
        </div>
      </header>
      <div role="status" aria-live="polite" className="update-result">
        {!checking && result && (result.status === 'error' || result.status === 'limited'
          ? <><CircleAlert className="amber"/>{status[result.status]}</>
          : <>{result.status !== 'empty' && <CircleCheck className="green"/>}{status[result.status]}</>)}
      </div>
      <Toggle label="启动时检查更新" icon={<Bell/>} checked={automatic} change={change}
        caption="每天最多自动查询一次 GitHub 公开版本。工程和日志保留在本机。"/>
    </section>
  )
}
