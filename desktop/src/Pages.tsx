import { useState } from 'react'
import {
  AlertCircle, ArrowUpRight, CheckCircle2, CircleX, Clock3, CodeXml, Cpu, FolderOpen, HardDrive,
  History, Keyboard, Laptop, Moon, RefreshCw, Search, Sun, Trash2, Wrench,
} from 'lucide-react'
import { Modal, Toggle } from './controls'
import { UpdatePanel, type useUpdates } from './Updates'
import { api, compilers, fileName, messageOf, shortcut, type RecordItem, type Theme, type Tool } from './model'

export interface Preferences { theme: Theme; history: boolean; validate: boolean; vscode: boolean; autoUpdate: boolean }

export function SettingsPage({ preferences, update, updates, notify }: {
  preferences: Preferences; update: (prefs: Preferences) => void
  updates: ReturnType<typeof useUpdates>; notify: (text: string) => void
}) {
  return (
    <div className="canvas subpage">
      <UpdatePanel updates={updates} automatic={preferences.autoUpdate} notify={notify}
        change={autoUpdate => update({ ...preferences, autoUpdate })}/>
      <section className="panel">
        <header className="panel-heading"><h3><Sun/>外观</h3></header>
        <div className="segments themes">
          {([['light', '浅色', Sun], ['dark', '深色', Moon], ['system', '跟随系统', Laptop]] as const)
            .map(([theme, text, Icon]) => <button key={theme} aria-pressed={theme === preferences.theme}
              onClick={() => update({ ...preferences, theme })}><Icon/>{text}</button>)}
        </div>
      </section>
      <section className="panel">
        <header className="panel-heading"><h3><Wrench/>默认选项</h3></header>
        <Toggle label="生成 VS Code 配置" caption="生成构建任务、编辑器设置和调试配置。"
          icon={<CodeXml/>} checked={preferences.vscode} change={vscode => update({ ...preferences, vscode })}/>
        <Toggle label="转换后编译验证" caption="使用本机工具链完成配置、编译、链接和固件检查。"
          icon={<Cpu/>} checked={preferences.validate} change={validate => update({ ...preferences, validate })}/>
        <Toggle label="保存转换记录" caption="本机最多保留 30 条工程记录。关闭后清除列表，工程文件和输出目录保持原样。"
          icon={<Clock3/>} checked={preferences.history} change={history => update({ ...preferences, history })}/>
      </section>
      <section className="panel">
        <header className="panel-heading"><h3><Keyboard/>键盘快捷键</h3></header>
        <div className="keys">
          <span>选择工程<kbd>{shortcut} + O</kbd></span>
          <span>开始转换<kbd>{shortcut} + Enter</kbd></span>
          <span>偏好设置<kbd>{shortcut} + ,</kbd></span>
        </div>
      </section>
    </div>
  )
}

const names: Record<string, string> = {
  cmake: 'CMake', ninja: 'Ninja', make: 'GNU Make', 'arm-none-eabi-gcc': 'GNU Arm GCC',
  'arm-none-eabi-size': 'GNU Size', 'arm-none-eabi-objcopy': 'GNU Objcopy', armclang: 'ArmClang',
  openocd: 'OpenOCD', 'mingw32-make': 'MinGW Make', nmake: 'NMake', xcodebuild: 'Xcode',
}

export function ToolsPage({ tools, checking, refresh, required }: {
  tools: Tool[]; checking: boolean; refresh: () => void; required: string[]
}) {
  return (
    <div className="canvas subpage">
      <section className="panel tools">
        <header className="panel-heading">
          <h3><HardDrive/>本机工具</h3>
          <button className="btn" onClick={refresh} disabled={checking}><RefreshCw className={checking ? 'spin' : ''}/>重新检测</button>
        </header>
        <p>根据当前编译设置标记必需工具。安装工具并更新 PATH 后，重新启动应用即可检测。</p>
        <div className="tool-list">
          {tools.map(tool => (
            <div key={tool.id}>
              {tool.path ? <CheckCircle2 className="green"/> : <AlertCircle className={required.includes(tool.id) ? 'amber' : 'muted'}/>}
              <div>
                <b>{names[tool.id] || tool.id}</b>
                {required.includes(tool.id) && <em>必需</em>}
                <small className="truncate" title={tool.path}>{tool.path || tool.id}</small>
              </div>
              <span className="truncate" title={tool.version}>{tool.version || (tool.path ? '已找到' : '未检测到')}</span>
            </div>
          ))}
        </div>
      </section>
    </div>
  )
}

export function HistoryPage({ records, clear, load, notify, enabled }: {
  records: RecordItem[]; clear: () => void; load: (item: RecordItem) => void
  notify: (text: string) => void; enabled: boolean
}) {
  const [query, setQuery] = useState('')
  const [confirm, setConfirm] = useState(false)
  const visible = records.filter(rec => [rec.path, rec.device, rec.target].join(' ').toLowerCase().includes(query.toLowerCase()))
  return (
    <div className="canvas subpage">
      <section className="panel records">
        <header className="panel-heading">
          <label className="search"><Search/><input type="search" placeholder="搜索工程、器件或目标" value={query}
            onChange={event => setQuery(event.target.value)} /></label>
          <button className="text-btn" disabled={!records.length} onClick={() => setConfirm(true)}><Trash2/>清空记录</button>
        </header>
        {visible.map(item => (
          <div className="record" key={item.time}>
            {item.success ? <CheckCircle2 className="green"/> : <CircleX className="red"/>}
            <div>
              <b className="truncate" title={item.path}>{fileName(item.path)}</b>
              <small className="truncate">{[item.target, item.device, compilers[item.compiler]].filter(Boolean).join(' · ')}</small>
            </div>
            <div>
              <span>{item.success ? item.validated ? '编译通过' : '生成完成' : '失败'}</span>
              <small>{new Date(item.time).toLocaleString('zh-CN', { hour12: false })}</small>
            </div>
            <button className="icon-btn" title="打开输出目录" aria-label="打开输出目录" disabled={!item.success}
              onClick={() => api.openOutput(item.output).catch(err => notify(messageOf(err)))}><FolderOpen/></button>
            <button className="btn" onClick={() => load(item)}>重新打开<ArrowUpRight/></button>
          </div>
        ))}
        {!visible.length && <div className="empty"><History/><h3>{query ? '找不到匹配的工程' : '暂无转换记录'}</h3>
          <p>{!enabled ? '可在偏好设置中启用本机记录。' : query ? '请更换搜索内容。' : '工程转换完成后，可在这里重新打开。'}</p></div>}
      </section>
      {confirm && <Modal title="清空转换记录" intro="只清除本机列表，工程文件和编译产物保持原样。" close={() => setConfirm(false)}>
        <footer><button className="btn" onClick={() => setConfirm(false)}>取消</button>
          <button className="btn primary" onClick={() => { clear(); setQuery(''); setConfirm(false) }}>确认清空</button></footer>
      </Modal>}
    </div>
  )
}
