import { useState } from 'react'
import {
  ArrowRight, Box, CheckCircle2, ChevronRight, CodeXml, Cpu, FileCode2, FileJson,
  Folder, FolderOpen, FolderTree, Layers3, LoaderCircle, Monitor,
  Play, RefreshCw, ShieldCheck, SlidersHorizontal, Terminal, X,
} from 'lucide-react'
import { Chip } from './Chip'
import { Modal, Folder as Directory, Select, Toggle } from './controls'
import {
  api, buildFolder, compilers, generators, osNames, shortcut,
  type Compiler, type Host, type Project, type Settings, type Target,
} from './model'

interface Props {
  project?: Project
  target?: Target
  reading: boolean
  drag: boolean
  settings: Settings
  output: string
  setTarget: (name: string) => void
  setOutput: (path: string) => void
  setSettings: (settings: Settings) => void
  choose: (sample?: boolean) => void
  clear: () => void
  convert: () => void
  viewDevice: () => void
  notify: (text: string) => void
}

function Source({ project, target, reading, choose, drag, setTarget, clear, viewDevice }: Props) {
  return (
    <section className={'hero' + (drag ? ' dragging' : '') + (project ? ' loaded' : '')}>
      <Chip />
      {reading ? (
        <div className="hero-text"><h2><LoaderCircle className="spin" />正在读取工程</h2></div>
      ) : project && target ? (
        <div className="hero-text">
          <div className="source-title">
            <div className="source-icon"><FileCode2/></div>
            <div className="truncate">
              <h2 className="truncate" title={project.path}>{project.name}</h2>
              <div className="specs">
                {target.preset ? <button className="text-btn" aria-label="查看芯片预设" title="查看芯片预设" onClick={viewDevice}>
                  <Cpu/>{target.device}<ChevronRight/></button> : <span><Cpu/> {target.device || '未识别器件'}</span>}
                {target.cpu && <span>{target.cpu}</span>}<span>{target.files} 个文件</span>
              </div>
            </div>
          </div>
          <div className="hero-actions">
            <Select label="构建目标" value={target.name} choices={project.targets.map(t => t.name)} change={setTarget} inline />
            <button className="text-btn" onClick={() => choose()}><RefreshCw/>更换工程</button>
            <button className="icon-btn" title="移除工程" aria-label="移除工程" onClick={clear}><X/></button>
          </div>
        </div>
      ) : (
        <div className="hero-text">
          <h2>{drag ? '松开以读取工程' : '拖入 Keil 工程'}</h2>
          <p>支持 .uvprojx 和 .uvproj 文件</p>
          <div className="hero-actions">
            <button className="btn primary" onClick={() => choose()} title={shortcut + ' + O'}><FolderOpen/>选择工程</button>
            <button className="btn glass" onClick={() => choose(true)}><Play/>体验示例</button>
          </div>
        </div>
      )}
    </section>
  )
}

function Advanced({ settings, close, update, notify }: {
  settings: Settings
  close: () => void
  update: (options: Settings) => void
  notify: Props['notify']
}) {
  const [draft, setDraft] = useState(settings)
  const change = (options: Partial<Settings>) => setDraft({ ...draft, ...options })
  const probes = { default: '自动', all: '全部', stlink: 'ST-Link', jlink: 'J-Link', daplink: 'DAPLink', nulink: 'Nu-Link', ulink: 'ULINK' }
  const backends: Record<string, string> = { default: '自动', all: '全部', openocd: 'OpenOCD', none: '关闭调试' }
  if (['default', 'all', 'jlink'].includes(draft.probe)) backends.jlink = 'J-Link GDB Server'
  if (['default', 'all', 'daplink', 'ulink'].includes(draft.probe)) backends.pyocd = 'PyOCD'
  if (draft.compiler === 'armclang' && draft.host === 'windows') backends.keil = 'Keil MDK'
  const valid = !draft.buildDir || (/^[a-zA-Z0-9_][a-zA-Z0-9._-]{0,79}$/.test(draft.buildDir) && draft.buildDir.toLowerCase() !== 'cmake')
  return (
    <Modal title="高级设置" intro="配置生成脚本的运行环境与调试选项。" close={close}>
      <div className="fields">
        <Select label="宿主系统" value={draft.host} choices={osNames} icon={<Monitor/>}
          change={value => {
            const host = value as Host
            change({ host, generator: generators[host].includes(draft.generator) ? draft.generator : 'Ninja',
              backend: 'default', validate: host === api.host && settings.validate })
          }}/>
        <label className="field">
          <span>构建子目录</span>
          <input placeholder={'build-' + draft.compiler} value={draft.buildDir} aria-invalid={!valid}
            onChange={event => change({ buildDir: event.target.value })}/>
        </label>
      </div>
      {!valid && <p className="error">请使用独立的英文目录名，支持数字、点、连字符和下划线。</p>}
      <div className="fields">
        <Select label="硬件探针" value={draft.probe} choices={probes} change={probe => change({ probe, backend: 'default' })}/>
        <Select label="调试后端" value={draft.backend} choices={backends} change={backend => change({ backend })}/>
      </div>
      <Directory label="Keil MDK 目录" path={draft.mdk} placeholder="自动查找，可选"
        change={mdk => change({ mdk })} notify={notify} />
      {draft.host !== api.host && <p className="info">当前选择跨系统导出，编译验证需要在 {osNames[draft.host]} 上执行。</p>}
      <footer>
        <button className="btn" onClick={close}>取消</button>
        <button className="btn primary" disabled={!valid} onClick={() => { update(draft); close() }}>应用设置</button>
      </footer>
    </Modal>
  )
}

function Preview({ settings, output }: { settings: Settings; output: string }) {
  const gcc = settings.compiler === 'gcc'
  const script = settings.host === 'windows' ? 'do_build.bat' : 'do_build.sh'
  return (
    <section className="panel preview">
      <header className="panel-heading"><h3><FolderTree/>输出预览</h3><span className="host"><Monitor/>{osNames[settings.host]}</span></header>
      <div className="file-tree">
        <div className="tree-base" title={output}><FolderOpen/><span className="truncate">{output.split(/[\\/]/).pop() || 'CMake 工程'}</span></div>
        <ul>
          <li><FileCode2 className="blue"/>CMakeLists.txt</li>
          <li><Folder className="yellow"/>cmake<span>工具链</span></li>
          {settings.vscode && <li><Folder className="yellow"/>.vscode<span>编辑器配置</span></li>}
          <li><Terminal className="green"/>{script}</li>
          <li><FileJson className="violet"/>conversion-report.json</li>
          {settings.validate && (
            <li title={buildFolder(settings)}><Folder className="yellow"/><b className="truncate">{buildFolder(settings)}</b>
              <span className="exts">{(gcc ? ['ELF', 'HEX', 'BIN'] : ['AXF']).map(ext => <i key={ext}>{ext}</i>)}</span>
            </li>
          )}
        </ul>
      </div>
    </section>
  )
}

export function Conversion(props: Props) {
  const [advanced, setAdvanced] = useState(false)
  const { settings, setSettings, output, setOutput, project, notify } = props
  const update = (patch: Partial<Settings>) => setSettings({ ...settings, ...patch })
  const local = settings.host === api.host
  return (
    <>
      <div className="canvas conversion">
        <Source {...props}/>
        <div className="split conversion-panels">
          <section className="panel config">
            <header className="panel-heading">
              <h3><SlidersHorizontal/>转换配置</h3>
              <button className="text-btn" onClick={() => setAdvanced(true)}>高级设置<ChevronRight/></button>
            </header>
            <div className="fields">
              <Select label="编译器" choices={compilers} value={settings.compiler} icon={<Box/>}
                change={compiler => update({ compiler: compiler as Compiler, backend: settings.backend === 'keil' ? 'default' : settings.backend })} />
              <Select label="CMake 生成器" choices={generators[settings.host]} value={settings.generator} icon={<Layers3/>}
                change={generator => update({ generator })}/>
            </div>
            <Directory label="输出目录" path={output} placeholder="在原工程旁新建独立文件夹" reset={project?.output}
              change={setOutput} notify={notify}/>
            <div className="switches">
              <Toggle label="生成 VS Code 配置" icon={<CodeXml/>} checked={settings.vscode} change={vscode => update({ vscode })}/>
              <Toggle label="转换后编译验证" icon={<CheckCircle2/>} checked={settings.validate} change={validate => update({ validate })}
                disabled={!local} caption={local ? undefined : '跨系统导出仅生成工程'}/>
            </div>
          </section>
          <Preview settings={settings} output={output}/>
        </div>
      </div>
      <div className="action-bar">
        <span><ShieldCheck/>{props.target?.prebuilt ? '此目标仅烧录预编译 HEX，请选择应用程序目标' : '原始工程保持不变'}</span>
        <button className="btn primary action" disabled={!project || props.reading || props.target?.prebuilt} onClick={props.convert} title={shortcut + ' + Enter'}>
          开始转换<ArrowRight/>
        </button>
      </div>
      {advanced && <Advanced settings={settings} update={setSettings} close={() => setAdvanced(false)} notify={notify}/>}
    </>
  )
}
