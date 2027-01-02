import { useCallback, useEffect, useRef, useState, type DragEvent } from 'react'
import {
  ArrowLeftRight, ArrowUpRight, ChevronRight, CircleHelp, Clock3, Cpu, FileCode2, Github, History,
  LoaderCircle, Moon, Settings2, ShieldCheck, Sun, Wrench, X,
} from 'lucide-react'
import { Conversion } from './Conversion'
import { Devices } from './Devices'
import { AgentHelp } from './AgentHelp'
import { Run } from './Run'
import { HistoryPage, SettingsPage, ToolsPage, type Preferences } from './Pages'
import { Modal } from './controls'
import { useUpdates } from './Updates'
import icon from '../../assets/keil2cmake.svg'
import {
  api, fileName, initialSettings, messageOf, osNames, readLocal, requiredTools, unwrap,
  type Page, type Progress, type Project, type RecordItem, type Result, type Status, type Tool,
} from './model'

const nav = {
  convert: { icon: ArrowLeftRight, title: '工程转换' },
  devices: { icon: Cpu, title: '芯片库' },
  history: { icon: History, title: '转换记录' },
  tools: { icon: Wrench, title: '工具链' },
  settings: { icon: Settings2, title: '偏好设置' },
}
const defaults: Preferences = { theme: 'system', history: true, validate: true, vscode: true, autoUpdate: true }

export function App() {
  const [page, setPage] = useState<Page>('convert')
  const [version, setVersion] = useState('')
  const [prefs, setPrefs] = useState(() => ({ ...defaults, ...readLocal<Partial<Preferences>>('preferences', {}) }))
  const updates = useUpdates(version, prefs.autoUpdate)
  const hasUpdate = updates.result?.status === 'available'
  const [systemDark, setSystemDark] = useState(matchMedia('(prefers-color-scheme: dark)').matches)
  const dark = prefs.theme === 'dark' || (prefs.theme === 'system' && systemDark)
  const [records, setRecords] = useState(() => readLocal<RecordItem[]>('records', []))
  const recent = records.filter((record, i) => records.findIndex(r => r.path === record.path) === i).slice(0, 4)
  const [settings, setSettings] = useState({ ...initialSettings, validate: prefs.validate, vscode: prefs.vscode })
  const [project, setProject] = useState<Project>()
  const [source, setSource] = useState('')
  const [targetName, setTarget] = useState('')
  const target = project?.targets.find(t => t.name === targetName) ?? project?.targets[0]
  const [output, setOutput] = useState('')
  const [status, setStatus] = useState<Status>('idle')
  const [progress, setProgress] = useState<Progress>()
  const [result, setResult] = useState<Result>()
  const [logs, setLogs] = useState<string[]>([])
  const [error, setError] = useState('')
  const [drag, setDrag] = useState(false)
  const [modal, setModal] = useState<'help' | 'guide'>()
  const [tools, setTools] = useState<Tool[]>([])
  const [checking, setChecking] = useState(true)
  const [toast, setToast] = useState('')
  const [customOutput, setCustomOutput] = useState(false)
  const timer = useRef<number>(undefined)
  const busy = status === 'running' || status === 'reading'
  const required = requiredTools(settings)
  const missing = required.filter(id => !tools.some(tool => tool.id === id && tool.path))
  const config = { ...settings, project: source, target: targetName, output }
  const notify = useCallback((text: string) => {
    setToast(text)
    clearTimeout(timer.current)
    timer.current = window.setTimeout(() => setToast(''), 3700)
  }, [])

  const refreshTools = useCallback(async () => {
    setChecking(true)
    try {
      setTools(unwrap(await api.doctor()))
    } catch (err) {
      notify(messageOf(err))
    } finally {
      setChecking(false)
    }
  }, [notify])

  useEffect(() => {
    const scheme = matchMedia('(prefers-color-scheme: dark)')
    const handler = () => setSystemDark(scheme.matches)
    scheme.addEventListener('change', handler)
    api.version().then(setVersion)
    void refreshTools()
    const unsubscribe = api.listen(event => {
      if (event.action !== 'convert') return
      if (event.type === 'progress') setProgress(event)
      if (event.type === 'log') setLogs(prev => [...prev.slice(-399), event.message.slice(0, 8000)])
    })
    return () => { unsubscribe(); scheme.removeEventListener('change', handler) }
  }, [refreshTools])
  useEffect(() => {
    document.documentElement.dataset.theme = dark ? 'dark' : 'light'
  }, [dark])
  useEffect(() => {
    localStorage.setItem('preferences', JSON.stringify(prefs))
    if (prefs.history) localStorage.setItem('records', JSON.stringify(records))
    else localStorage.removeItem('records')
  }, [prefs, records])

  function updatePreferences(value: Preferences) {
    if (!value.history) setRecords([])
    setPrefs(value)
    if (value.validate !== prefs.validate || value.vscode !== prefs.vscode) {
      setSettings({ ...settings, validate: value.validate && settings.host === api.host, vscode: value.vscode })
      if (project) setStatus('idle')
    }
  }

  function reset() {
    setProgress(undefined)
    setResult(undefined)
    setLogs([])
    setError('')
  }

  function clear() {
    reset()
    setProject(undefined)
    setSource('')
    setTarget('')
    setOutput('')
    setCustomOutput(false)
    setStatus('idle')
  }

  async function load(file: string, previous?: RecordItem) {
    if (busy) return
    if (!/\.uvprojx?$/i.test(file)) return notify('请选择 .uvprojx 或 .uvproj 工程文件')
    setPage('convert')
    setStatus('reading')
    setProject(undefined)
    setSource(file)
    setTarget('')
    reset()
    try {
      const data = unwrap(await api.inspect(file))
      setProject(data)
      const programs = data.targets.filter(t => !t.prebuilt)
      setTarget(programs.find(t => t.name === previous?.target)?.name ?? programs[0]?.name ?? data.targets[0].name)
      if (project || !customOutput) {
        setOutput(data.output)
        setCustomOutput(false)
      }
      if (previous) setSettings({ ...settings, compiler: previous.compiler, backend: 'default' })
      setStatus('idle')
    } catch (err) {
      setError(messageOf(err))
      setStatus('failed')
    }
  }

  async function choose(sample = false) {
    if (busy) return
    try {
      const file = await (sample ? api.sample() : api.chooseProject())
      if (file) await load(file)
    } catch (err) {
      notify(messageOf(err))
    }
  }

  async function convert() {
    if (!project || !target || target.prebuilt || busy) return
    reset()
    setStatus('running')
    try {
      const reply = await api.convert(config)
      if (reply.type === 'cancelled') return setStatus('cancelled')
      if (reply.type === 'error') {
        setStatus('failed')
        setError(reply.message)
      } else {
        setStatus('success')
        setResult(reply.data)
      }
      if (prefs.history) {
        const item: RecordItem = { path: source, time: Date.now(), target: targetName, device: target.device,
          output, validated: settings.validate, compiler: settings.compiler, success: reply.type === 'result' }
        setRecords(last => [item, ...last].slice(0, 30))
      }
    } catch (err) {
      setError(messageOf(err))
      setStatus('failed')
    }
  }

  function changePage(key: Page) {
    if (!busy) setPage(key)
  }

  useEffect(() => {
    function keydown(event: KeyboardEvent) {
      if (busy || document.querySelector('[role="dialog"]') || !(event.ctrlKey || event.metaKey)) return
      switch (event.key.toLowerCase()) {
        case 'o': event.preventDefault(); void choose(); break
        case ',': event.preventDefault(); setPage('settings'); break
        case 'enter':
          if (page === 'convert' && status === 'idle') { event.preventDefault(); void convert() }
      }
    }
    window.addEventListener('keydown', keydown)
    return () => window.removeEventListener('keydown', keydown)
  })

  function drop(event: DragEvent) {
    event.preventDefault()
    setDrag(false)
    if (modal || busy) return
    if (event.dataTransfer.files.length !== 1) return notify('请一次拖入一个 Keil 工程文件')
    void load(api.drop(event.dataTransfer.files[0]))
  }

  const navigation = (key: Page) => {
    const { icon: Icon, title } = nav[key]
    return <button key={key} className="nav-btn" aria-current={page === key ? 'page' : undefined}
      disabled={busy} onClick={() => changePage(key)}>
      <Icon/>{title}{key === 'history' && records.length > 0 && <i>{records.length}</i>}
    </button>
  }

  return (
    <div className="app" onDrop={drop}
      onDragOver={event => {
        event.preventDefault()
        if (!busy && !modal && event.dataTransfer.types.includes('Files')) setDrag(true)
      }}
      onDragLeave={event => { if (!event.currentTarget.contains(event.relatedTarget as Node | null)) setDrag(false) }}>
      <aside>
        <div className="brand"><img src={icon} alt="" />Keil2CMake</div>
        <nav>{(['convert', 'devices', 'history', 'tools'] as const).map(navigation)}</nav>
        {recent.length > 0 && <div className="recent">
          <div>最近工程</div>
          {recent.map(item => (
            <button key={item.path} title={item.path} onClick={() => load(item.path, item)} disabled={busy}>
              <FileCode2/><span className="truncate">{fileName(item.path).replace(/\.uvprojx?$/i, '')}</span>
            </button>
          ))}
        </div>}
        <div className="aside-bottom">
          {navigation('settings')}
          <button className="nav-btn" onClick={() => api.repository()}><Github/>项目仓库<ArrowUpRight/></button>
          <button className="version" disabled={busy} aria-label={hasUpdate ? '有新版本，查看版本更新' : '查看版本更新'}
            title="版本更新" onClick={() => { changePage('settings'); document.querySelector('.updates')?.scrollIntoView() }}>
            <span>v{version}</span>{hasUpdate ? <b>有新版</b> : <span>{osNames[api.host]}</span>}
          </button>
        </div>
      </aside>
      <main>
        <header className="page-head">
          <h1>{nav[page].title}
            {page === 'convert' && !['idle', 'reading'].includes(status) && <><ChevronRight/><span>任务详情</span></>}
          </h1>
          <div className="actions">
            <button onClick={() => changePage('tools')} disabled={busy}
              className={'health ' + (checking ? 'pending' : missing.length ? 'partial' : '')}
              title={missing.length ? '缺少 ' + missing.join('、') : '查看本机工具'}>
              {checking ? <LoaderCircle className="spin"/> : <i/>}
              {checking ? '正在检测' : missing.length ? '工具链待配置' : '工具链就绪'}
            </button>
            <button className="icon-btn" aria-label={dark ? '切换浅色' : '切换深色'} title={dark ? '切换浅色' : '切换深色'}
              onClick={() => updatePreferences({ ...prefs, theme: dark ? 'light' : 'dark' })}>{dark ? <Sun/> : <Moon/>}</button>
            <button className="icon-btn" aria-label="使用帮助" title="使用帮助" onClick={() => setModal('guide')}><CircleHelp/></button>
          </div>
        </header>
        {page === 'convert' && (['idle', 'reading'].includes(status)
          ? <Conversion project={project} reading={status === 'reading'} target={target} setTarget={setTarget}
              drag={drag} settings={settings} setSettings={setSettings} choose={choose} clear={clear}
              output={output} setOutput={folder => { setOutput(folder); setCustomOutput(folder !== project?.output && !!folder) }}
              convert={convert} notify={notify} viewDevice={() => changePage('devices')}/>
          : <Run key={status === 'running' ? 'running' : 'result'} config={config} result={result} target={target}
              logs={logs} progress={progress} status={status} error={error} notify={notify}
              back={project ? () => setStatus('idle') : clear} retry={project ? convert : () => load(source)}
              help={() => setModal('help')}/>)}
        {page === 'history' && <HistoryPage records={records} load={item => load(item.path, item)}
          clear={() => setRecords([])} notify={notify} enabled={prefs.history}/>}
        {page === 'devices' && <Devices target={target} back={() => changePage('convert')}/>}
        {page === 'tools' && <ToolsPage required={required} tools={tools} checking={checking} refresh={refreshTools}/>}
        {page === 'settings' && <SettingsPage preferences={prefs} update={updatePreferences} updates={updates} notify={notify}/>}
      </main>
      {modal === 'help' && <AgentHelp close={() => setModal(undefined)}/>}
      {modal === 'guide' && <Modal title="使用帮助" intro="Keil µVision 工程转换为 CMake" close={() => setModal(undefined)}>
        <div className="guide">
          <p><FileCode2/>拖入工程或选择内置示例。多个构建目标可分别转换。</p>
          <p><ShieldCheck/>请选择可信工程。编译会运行本地工具，默认在独立目录中生成文件。示例仅用于构建验证，请勿烧录。</p>
          <p><Clock3/>生成和验证均在本机执行。失败时可编辑诊断提示词，选择本地 Agent 或保存 Markdown 文件。</p>
        </div>
        <footer><button className="btn primary" onClick={() => setModal(undefined)}>知道了</button></footer>
      </Modal>}
      {toast && <div role="status" className="toast">{toast}<button aria-label="关闭提示" onClick={() => setToast('')}><X/></button></div>}
    </div>
  )
}
