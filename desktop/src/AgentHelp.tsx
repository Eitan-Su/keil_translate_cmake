import { useEffect, useRef, useState } from 'react'
import {
  Bot, Check, CircleStop, Copy, FileDown, FileText, Info, LoaderCircle, RefreshCw,
  Send, Terminal, TriangleAlert,
} from 'lucide-react'
import { Modal } from './controls'
import { api, messageOf, unwrap, type Agent } from './model'

type Mode = 'local' | 'file'
type Sending = 'draft' | 'sending' | 'finished'

export function AgentHelp({ close }: { close: () => void }) {
  const [mode, setMode] = useState<Mode>('local')
  const [prompt, setPrompt] = useState('')
  const [agents, setAgents] = useState<Agent[]>()
  const [selected, setSelected] = useState('')
  const [state, setState] = useState<Sending>('draft')
  const [error, setError] = useState('')
  const [info, setInfo] = useState('')
  const [response, setResponse] = useState('')
  const log = useRef<HTMLPreElement>(null)

  async function search() {
    setAgents(undefined)
    setSelected('')
    try {
      setAgents(unwrap(await api.agents()))
    } catch (err) {
      setError(messageOf(err))
      setAgents([])
    }
  }
  useEffect(() => {
    api.prompt().then(unwrap).then(setPrompt).catch(err => setError(messageOf(err)))
    void search()
    return api.listen(event => {
      if (event.action === 'assist' && event.type === 'log') {
        setResponse(previous => (previous + event.message + '\n').slice(-100000))
      }
    })
  }, [])

  useEffect(() => {
    if (log.current) log.current.scrollTop = log.current.scrollHeight
  }, [response])

  async function send() {
    if (!selected || state !== 'draft') return
    setError('')
    setInfo('')
    setResponse('')
    setState('sending')
    try {
      const reply = await api.assist(selected, prompt)
      if (reply.type === 'error') setError(reply.message)
      if (reply.type === 'cancelled') setInfo('已停止分析')
      if (reply.type === 'result') setInfo(reply.data.agent + ' 分析结束')
    } catch (err) {
      setError(messageOf(err))
    } finally {
      setState('finished')
    }
  }

  async function save() {
    setError('')
    try {
      const file = await api.savePrompt(prompt)
      if (file) setInfo('提示词已保存，已请求在文件管理器中定位。')
    } catch (err) {
      setError(messageOf(err))
    }
  }

  const current = agents?.find(a => a.id === selected)
  const ready = prompt.trim().length > 0 && new Blob([prompt]).size <= 65536
  const sending = state === 'sending'
  return (
    <Modal className="agent-modal" title="请求 Agent 帮助" close={sending ? undefined : close}
      intro="先检查诊断内容，再决定交给哪个 Agent 分析。">
      {state === 'draft' ? (
        <>
          <div className="segments" aria-label="求助方式">
            <button aria-pressed={mode === 'local'} onClick={() => { setInfo(''); setMode('local') }}><Bot/>本地 Agent</button>
            <button aria-pressed={mode === 'file'} onClick={() => { setInfo(''); setMode('file') }}><FileText/>提示词文件</button>
          </div>
          {mode === 'local' ? (
            <div className="agent-picker">
              <header>
                <b>选择命令行工具</b>
                <button className="text-btn" onClick={search} disabled={!agents}><RefreshCw className={!agents ? 'spin' : ''}/>重新检测</button>
              </header>
              {!agents ? <p>正在检测本地程序…</p> : agents.length === 0 ? (
                <div className="empty-agents"><Terminal/>未找到支持的命令行工具。
                  <button className="text-btn" onClick={() => setMode('file')}>改用提示词文件</button>
                </div>
              ) : (
                <div className="agent-list">
                  {agents.map(agent => (
                    <button key={agent.id} onClick={() => setSelected(agent.id)} title={agent.path}
                      aria-pressed={selected === agent.id} disabled={!agent.available}>
                      <Terminal/><span className="truncate"><b>{agent.name}</b>
                        <small className="truncate">{agent.available ? agent.path : '仅发现脚本，请使用文件方式'}</small></span>
                      <i>{selected === agent.id && <Check/>}</i>
                    </button>
                  ))}
                </div>
              )}
            </div>
          ) : <p className="info"><FileDown/>保存为 Markdown 后会在文件管理器中选中该文件，可交给任意 Agent。</p>}
          <label className="field">
            <span>诊断提示词 <small>可编辑</small></span>
            <textarea value={prompt} spellCheck={false} onChange={e => setPrompt(e.target.value)} />
          </label>
          <div className="privacy"><Info/><span>已过滤常见凭据和个人目录，请再次检查私有信息。
            {mode === 'local' ? '发送后将从工程目录启动所选工具，工具可能读取工程并连接云端。' : ''}
            提交 Issue 或 PR 需另行同意。</span>
          </div>
        </>
      ) : (
        <>
          <div className="agent-state">{sending ? <LoaderCircle className="spin"/> : <Terminal/>}{current?.name}
            {sending && ' 正在分析'}</div>
          <pre ref={log} className="terminal agent-response">{response || (sending ? '等待 Agent 回复…' : '未收到文本回复')}</pre>
        </>
      )}
      {info && <p className="ok"><Check/>{info}</p>}
      {error && <p className="error"><TriangleAlert/>{error}</p>}
      <footer>
        {state === 'draft' && <>
          <button className="btn" disabled={!ready} onClick={() => {
            api.copy(prompt).then(() => setInfo('提示词已复制')).catch(err => setError(messageOf(err)))
          }}><Copy/>复制提示词</button>
          {mode === 'file' ? <button className="btn primary" disabled={!ready} onClick={save}><FileDown/>保存并定位</button>
            : <button className="btn primary" disabled={!ready || !current?.available} onClick={send}>
              <Send/>{current ? '发送给 ' + current.name : '确认发送'}</button>}
        </>}
        {sending && <button className="btn" onClick={() => api.cancel()}><CircleStop/>停止分析</button>}
        {state === 'finished' && <>
          <button className="btn" onClick={() => { setState('draft'); setError(''); setInfo('') }}>返回提示词</button>
          <button className="btn primary" onClick={close}>完成</button>
        </>}
      </footer>
    </Modal>
  )
}
