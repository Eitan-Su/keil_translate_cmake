import { useEffect, useRef, useState } from 'react'
import {
  AlertTriangle, ArrowLeft, ArrowRight, Bot, Check, CheckCircle2, ChevronRight, CircleStop, CircleX,
  ClipboardCopy, Cpu, FileCode2, FileJson, FolderOpen, LoaderCircle, RefreshCw, ScrollText, TerminalSquare,
} from 'lucide-react'
import { api, compilers, fileName, formatBytes, messageOf, phases, type Build, type Phase,
  type Progress, type Result, type Status, type Target } from './model'

interface Props {
  status: Status
  config: Build
  result?: Result
  target?: Target
  progress?: Progress
  error: string
  logs: string[]
  retry: () => void
  back: () => void
  help: () => void
  notify: (text: string) => void
}

function Timeline({ config, progress, status }: Props) {
  const items = (Object.keys(phases) as Phase[]).slice(0, config.validate ? 6 : 2)
  const active = status === 'success' ? items.length : items.indexOf(progress?.phase || 'parse')
  return (
    <section className="panel timeline">
      <header className="panel-heading"><h3><ScrollText/>转换步骤</h3></header>
      <ol>
        {items.map((key, i) => (
          <li key={key} className={i < active ? 'done' : i === active ? status : ''}>
            <i>{i < active ? <Check/> : i !== active ? i + 1 : status === 'running' ? <LoaderCircle className="spin"/>
              : status === 'failed' ? <CircleX/> : <CircleStop/>}</i>
            {phases[key]}
            {i === active && !!progress?.total && <span>{progress.current} / {progress.total}</span>}
          </li>
        ))}
      </ol>
    </section>
  )
}

function Output({ result, logs, notify, status, error }: Props) {
  const [file, setFile] = useState('')
  const [content, setContent] = useState('')
  const preview = useRef<HTMLPreElement>(null)
  const showFiles = !!result
  useEffect(() => {
    if (!file) return
    let mounted = true
    setContent('')
    api.preview(file).then(text => { if (mounted) setContent(text) })
      .catch(err => { if (mounted) setContent(messageOf(err)) })
    return () => { mounted = false }
  }, [file])
  useEffect(() => {
    if (!file && preview.current) preview.current.scrollTop = preview.current.scrollHeight
  }, [logs, file])
  const text = file ? content : [...logs, ...(error ? [error] : [])].join('\n')
  return (
    <section className="panel output">
      <header>
        <div className="tabs">
          <button aria-pressed={!file} onClick={() => setFile('')}><TerminalSquare/>运行日志</button>
          {showFiles && <>
            <button aria-pressed={file === 'CMakeLists.txt'} onClick={() => setFile('CMakeLists.txt')}><FileCode2/>CMakeLists.txt</button>
            <button aria-pressed={file === 'conversion-report.json'} onClick={() => setFile('conversion-report.json')}><FileJson/>转换报告</button>
            {result.validated && <button aria-pressed={file === 'build-validation.json'} onClick={() => setFile('build-validation.json')}>构建报告</button>}
          </>}
        </div>
        <button className="icon-btn" title="复制内容" aria-label="复制内容" onClick={() => {
          api.copy(text).then(() => notify('内容已复制')).catch(err => notify(messageOf(err)))
        }}><ClipboardCopy/></button>
      </header>
      <pre ref={preview} className="terminal">{text || (status === 'running' ? '等待输出…' : '暂无内容')}</pre>
    </section>
  )
}

export function Run(props: Props) {
  const { config, error, status, result, target, progress, back, help, retry, notify } = props
  const running = status === 'running'
  const failed = status === 'failed'
  const success = status === 'success' && !!result
  const title = running ? progress?.message || '正在准备转换' : failed ? (progress && !['parse', 'generate'].includes(progress.phase)
    ? '编译验证失败' : '工程转换失败') : success ? (result.validated ? '编译验证通过' : 'CMake 工程生成完成') : '转换已取消'
  const open = () => api.openOutput(config.output).catch(err => notify(messageOf(err)))
  const warnings = result?.warnings || []
  return (
    <>
      <div className="canvas run">
        <section className={'run-banner ' + status}>
          <div className="result-icon">{running ? <LoaderCircle className="spin"/> :
            failed ? <CircleX/> : success ? <CheckCircle2/> : <CircleStop/>}</div>
          <div className="run-title">
            <h2 aria-live="polite">{title}</h2>
            <div className="specs">
              <span title={config.project}>{fileName(config.project)}</span>
              {target?.device && <span><Cpu/>{target.device}</span>}
              <span>{compilers[config.compiler]}</span>
              {result && <span>{(result.elapsed / 1000).toFixed(2)} 秒</span>}
            </div>
          </div>
          {result?.artifacts && <div className="artifacts">{result.artifacts.map(file => {
            const ext = file.name.split('.').pop()
            return <div key={file.name} title={file.name}>
              <b>{file.region || ext?.toUpperCase()}</b>
              <small>{formatBytes(file.bytes)}</small>
              {file.address && <small>{file.address}</small>}
            </div>
          })}</div>}
          {error && <div className="diagnostic" title={error}>{error}</div>}
          {warnings.length > 0 && <details className="warnings">
            <summary><AlertTriangle/>{warnings.length} 条配置提示<ChevronRight/></summary>
            {warnings.map((text, i) => <p key={i}>{text}</p>)}
          </details>}
        </section>
        <div className="split run-panels">
          <Timeline {...props}/>
          <Output {...props}/>
        </div>
      </div>
      <div className="action-bar">
        {!running ? <button className="text-btn back" onClick={back}><ArrowLeft/>返回配置</button>
          : <span>正在本机执行任务</span>}
        <div className="actions">
          {running && <button className="btn" onClick={() => api.cancel()}><CircleStop/>取消任务</button>}
          {!running && <button className="btn" onClick={retry}><RefreshCw/>{success ? '再次转换' : '重试'}</button>}
          {failed && <button className="btn primary" onClick={help}><Bot/>请求 Agent 帮助</button>}
          {success && <button className="btn primary" onClick={open}><FolderOpen/>打开输出目录<ArrowRight/></button>}
        </div>
      </div>
    </>
  )
}
