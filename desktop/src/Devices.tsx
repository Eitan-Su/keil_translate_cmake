import { useEffect, useMemo, useState } from 'react'
import { ArrowLeft, ChevronLeft, ChevronRight, CircuitBoard, Cpu, Database, Layers3, LoaderCircle, Search } from 'lucide-react'
import { Select } from './controls'
import { api, messageOf, unwrap, type Core, type DeviceCatalog, type Target } from './model'

const vendorNames: Record<string, string> = {
  STMicroelectronics: '意法半导体', GigaDevice: '兆易创新', 'Nordic Semiconductor': 'Nordic',
  ArteryTek: '雅特力', 'Nations Technologies': '国民技术', HDSC: '小华半导体', MindMotion: '灵动微',
  Puya: '普冉', Geehy: '极海', Nuvoton: '新唐', WCH: '沁恒', Holtek: '合泰', NXP: '恩智浦',
  'Texas Instruments': '德州仪器', Microchip: '微芯', Infineon: '英飞凌',
}
const layouts: Record<string, string> = {
  multicore: '多核芯片，需在工程中指定内核和内存分区。', external: '外接 Flash 需使用开发板配套的链接脚本。',
  trustzone: '请核对 TrustZone 安全区与非安全区分配。', example: '内存取自官方示例，实际分区由工程指定。',
  tcm: 'TCM 与 SRAM 容量取决于芯片设置，请在工程中指定实际分区。',
}
const kinds: Record<string, string> = {
  pdsc: 'CMSIS-Pack', pack: '厂商器件包', cmsis: 'CMSIS 驱动', example: '厂商示例', mirror: '器件包镜像',
}
const precision = { none: '无硬件浮点', single: '单精度', double: '双精度', unknown: '以工程为准' }
const format = (n: number) => n.toLocaleString('en-US')
const capacity = (bytes: number) => {
  if (bytes % 1024) return format(bytes) + ' B'
  return bytes >= 1048576 && !(bytes % 1048576) ? bytes / 1048576 + ' MiB' : format(bytes / 1024) + ' KiB'
}
const address = (n: number) => '0x' + n.toString(16).toUpperCase().padStart(8, '0')
const pageSize = 40

function memory(core: Core, kind: 'flash' | 'ram') {
  const banks = core.memory.filter(m => m.kind === kind)
  const initial = banks.filter(m => kind === 'flash' && m.startup)
  const selected = initial.length > 1 ? initial.filter(m => m.default) : initial
  return initial.length ? (selected.length === 1 ? selected[0] : undefined) : banks.find(m => m.default)
}

function regionLabel(model: string, region: Core['memory'][number]) {
  if (/^nRF52/i.test(model)) {
    if (region.kind === 'flash' && region.start === 0x12000000) return region.name + ' · 外接 QSPI 映射'
    if (region.kind === 'ram' && region.start === 0x00800000) return region.name + ' · RAM 别名'
  }
  return region.name
}

function DeviceDetails({ entry, model, catalog, current, processor }: {
  entry: DeviceCatalog['profiles'][number]; model: string; catalog: DeviceCatalog; current: boolean; processor?: string
}) {
  const [index, setIndex] = useState(() => Math.max(0, entry.cores.findIndex(c => c.name === processor)))
  const source = catalog.sources[entry.source]
  const core = entry.cores[index]
  const regions = [...core.memory].sort((a, b) => a.kind.localeCompare(b.kind) || Number(!a.default) - Number(!b.default))
  const defaults = !entry.layout || core.dedicated
  const flash = defaults && memory(core, 'flash')
  const ram = defaults && memory(core, 'ram')
  const review = core.dedicated ? '选择内核后可采用该核专用的主区。自定义布局需同时指定 Flash 和 RAM。'
    : entry.layout ? layouts[entry.layout] : (!flash || !ram) && '器件资料缺少默认内存区，需核对工程分区。'
  const basis = regions.some(r => r.basis === 'variants') ? '同一器件的各封装给出相同的内存配置'
    : regions.some(r => r.basis === 'single-iram') ? '器件包仅列出一个片内 RAM 区域' : undefined
  const info: [string, string | undefined][] = [
    ['器件宏', core.defines?.join('  ') || '沿用工程定义'],
    ['指令扩展', core.mve === 'FP_MVE' ? 'MVE · 含浮点指令' : core.dsp === false ? '无 DSP 指令' : undefined],
    ['主区依据', basis],
    ['设备头文件', core.header], ['链接脚本', core.linker], ['OpenOCD', entry.openocd],
    ['资料来源', entry.source + ' · ' + source.version],
  ]
  return (
    <section className="panel device-detail">
      <header>
        <span className="device-glyph"><Cpu/></span>
        <div><h2>{model}</h2><small>{source.vendor} · {kinds[source.kind]}</small></div>
        {current && <em>当前工程</em>}
      </header>
      {entry.cores.length > 1 && <div className="core-select">
        {entry.cores.map((c, i) => <button key={i} aria-pressed={index === i} onClick={() => setIndex(i)}>{c.name || c.cpu}</button>)}
      </div>}
      <div className="device-spec">
        {[['内核', core.cpu], ['浮点单元', precision[core.fpu]],
          ['Flash 主区', flash ? capacity(flash.size) : '工程指定'], ['RAM 主区', ram ? capacity(ram.size) : '工程指定']]
          .map(([k, v]) => <div key={k}><small>{k}</small><b>{v}</b></div>)}
      </div>
      {review && <p className="device-review">{review}</p>}
      <h3><Layers3/>内存区域{regions.length > 2 && <small>各区单列，主区容量未累加</small>}</h3>
      {regions.length > 0 ? <table>
        <thead><tr><th>区域</th><th>起始地址</th><th>容量</th></tr></thead>
        <tbody>{regions.map((r, i) => <tr key={i}>
          <td><i className={r.kind}/>{regionLabel(model, r)}</td>
          <td>{address(r.start)}</td><td>{capacity(r.size)}</td>
        </tr>)}</tbody>
      </table> : <p>请在工程中指定内存区域。</p>}
      <h3><CircuitBoard/>编译与调试</h3>
      <dl>{info.map(([label, value]) => value && <div key={label}><dt>{label}</dt><dd>{value}</dd></div>)}</dl>
      <p className="device-note">此页展示离线资料。转换时优先采用工程设置与指定版本的器件包，实际参数见转换报告。烧录前请核对分区和调试器支持情况。</p>
    </section>
  )
}

export function Devices({ target, back }: { target?: Target; back: () => void }) {
  const [catalog, setCatalog] = useState<DeviceCatalog>()
  const [error, setError] = useState('')
  const [vendor, setVendor] = useState('')
  const [query, setQuery] = useState('')
  const [selected, setSelected] = useState(target?.preset)
  const [offset, setOffset] = useState(0)
  useEffect(() => {
    let active = true
    api.devices().then(reply => { if (active) setCatalog(unwrap(reply)) })
      .catch(err => { if (active) setError(messageOf(err)) })
    return () => { active = false }
  }, [])
  const rows = useMemo(() => {
    if (!catalog) return []
    const records = catalog.profiles.flatMap(entry => {
      const brand = catalog.sources[entry.source].vendor
      return entry.models.map(model => ({ model, entry, brand }))
    })
    const featured = [target?.preset, 'STM32F103C8', 'STM32F407VE', 'STM32H743VITx', 'GD32F303RC',
      'nRF52840_xxAA', 'AT32F415RCT7', 'N32G455REL7', 'HC32F460JETA']
    const rank = (model: string) => featured.includes(model) ? featured.indexOf(model) : featured.length
    return records.sort((a, b) => rank(a.model) - rank(b.model) || a.model.localeCompare(b.model))
  }, [catalog, target?.preset])
  const vendors = useMemo(() => {
    const counts = new Map<string, number>()
    for (const { brand } of rows) counts.set(brand, (counts.get(brand) || 0) + 1)
    const choices: Record<string, string> = { '': '全部厂商 · ' + counts.size }
    for (const [brand, count] of counts) choices[brand] = (vendorNames[brand] || brand) + ' · ' + count
    return choices
  }, [rows])
  const results = useMemo(() => {
    const q = query.trim().replace(/^-/, '').split(':')[0].trim().toUpperCase()
    const alias = catalog?.aliases[q]
    return rows.filter(({ model, brand }) => (!vendor || brand === vendor) &&
      (!q || model === alias || model.toUpperCase().includes(q) ||
        brand.toUpperCase().includes(q) || vendorNames[brand]?.toUpperCase().includes(q)))
  }, [rows, query, vendor, catalog])
  const visible = results.slice(offset, offset + pageSize)
  const focused = visible.find(item => item.model === selected) ?? visible[0]
  const processor = query.split(':')[1]?.trim() ||
    (target?.preset === focused?.model ? target?.processor : undefined)
  const coreName = focused?.entry.cores.find(c => c.name?.toUpperCase() === processor?.toUpperCase())?.name
  function filter(text: string, manufacturer: string) {
    setQuery(text)
    setVendor(manufacturer)
    setOffset(0)
    setSelected(undefined)
  }

  if (!catalog) return <div className="canvas device-empty">
    {error || <><LoaderCircle className="spin"/>正在加载离线器件库</>}
  </div>
  return (
    <div className="canvas devices">
      <div className="device-controls">
        <label className="search"><Search/><input type="search" value={query} aria-label="搜索芯片"
          placeholder="搜索型号或厂商" onChange={e => filter(e.target.value, vendor)}/></label>
        <Select inline label="厂商" value={vendor} choices={vendors} change={value => filter(query, value)}/>
        {target ? <button className="text-btn" onClick={back}><ArrowLeft/>返回工程</button>
          : <small><Database/>离线收录 {format(rows.length)} 个器件名称</small>}
      </div>
      <div className="device-browser">
        <section className="panel device-list">
          <div className="device-count">匹配型号 <b>{format(results.length)}</b></div>
          <div key={query + vendor + offset} className="device-rows">
            {visible.map(({ model, brand, entry }) => (
              <button key={model} aria-label={model} aria-pressed={model === focused?.model} onClick={() => setSelected(model)}>
                <div className="truncate"><b>{model}</b>
                  <small>{vendorNames[brand] || brand} · {entry.cores.length > 1 ? '多核' : entry.cores[0].cpu}</small>
                </div><ChevronRight/>
              </button>
            ))}
          </div>
          {results.length > pageSize && <footer>
            <button className="icon-btn" aria-label="上一页" disabled={!offset} onClick={() => setOffset(offset - pageSize)}><ChevronLeft/></button>
            <small>{format(offset + 1)} – {format(offset + visible.length)}</small>
            <button className="icon-btn" aria-label="下一页" disabled={offset + pageSize >= results.length} onClick={() => setOffset(offset + pageSize)}><ChevronRight/></button>
          </footer>}
        </section>
        {focused ? <DeviceDetails key={focused.model + coreName} processor={coreName} catalog={catalog} model={focused.model} entry={focused.entry}
          current={focused.model === target?.preset}/> : <section className="panel device-empty">
          <Search/><h3>未找到匹配的芯片</h3><p>可尝试输入系列名称，或使用工程内的器件配置。</p>
          <button className="btn" onClick={() => filter('', '')}>清除筛选</button>
        </section>}
      </div>
    </div>
  )
}
