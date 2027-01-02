export type Host = 'windows' | 'linux' | 'macos'
export type Compiler = 'gcc' | 'armclang'
export type Theme = 'light' | 'dark' | 'system'
export type Page = 'convert' | 'history' | 'devices' | 'tools' | 'settings'
export type Phase = 'parse' | 'generate' | 'configure' | 'compile' | 'link' | 'artifact'
export type Status = 'idle' | 'reading' | 'running' | 'success' | 'failed' | 'cancelled'
export type UpdateResult = { status: 'available'; tag: string } | { status: 'current' | 'empty' | 'limited' | 'error' }

export interface Target {
  name: string
  device: string
  preset?: string
  processor?: string
  prebuilt?: boolean
  vendor: string
  cpu: string
  pack: string
  artifact: string
  files: number
}

export interface Project {
  name: string
  path: string
  output: string
  targets: Target[]
}

export interface Settings {
  compiler: Compiler
  generator: string
  host: Host
  probe: string
  backend: string
  buildDir: string
  mdk: string
  vscode: boolean
  validate: boolean
}

export interface Build extends Settings {
  project: string
  output: string
  target: string
}

export interface Result {
  target: Target
  output: string
  validated: boolean
  elapsed: number
  warnings: string[]
  buildDir: string
  artifacts?: { name: string; bytes: number; region?: string; address?: string }[]
}

export interface RecordItem {
  path: string
  target: string
  device: string
  output: string
  time: number
  validated: boolean
  success: boolean
  compiler: Compiler
}

export interface Progress {
  type: 'progress'
  phase: Phase
  current: number
  total: number
  message: string
}
export type StreamEvent = (Progress | { type: 'log'; message: string }) & { action: 'convert' | 'assist' }
export interface Tool { id: string; version: string; path: string }
export interface Agent { id: string; name: string; path: string; available: boolean }

export interface Core {
  name?: string
  dedicated?: boolean
  mve?: string
  dsp?: boolean
  cpu: string
  fpu: 'unknown' | 'none' | 'single' | 'double'
  header?: string
  defines?: string[]
  linker?: string
  memory: { name: string; kind: 'flash' | 'ram'; start: number; size: number; startup?: boolean; default?: boolean;
            basis?: 'variants' | 'single-iram' }[]
}
export interface DeviceCatalog {
  sources: Record<string, { vendor: string; version: string; kind: string }>
  profiles: { models: string[]; cores: Core[]; source: string; openocd?: string; layout?: string }[]
  aliases: Record<string, string>
}

export type Reply<T> = { type: 'result'; data: T } | { type: 'error'; message: string } | { type: 'cancelled' }

interface Desktop {
  host: Host
  version(): Promise<string>
  checkUpdates(automatic: boolean): Promise<UpdateResult | null>
  openRelease(tag?: string): Promise<void>
  chooseProject(): Promise<string | undefined>
  chooseFolder(): Promise<string | undefined>
  sample(): Promise<string>
  drop(file: File): string
  inspect(project: string): Promise<Reply<Project>>
  doctor(): Promise<Reply<Tool[]>>
  devices(): Promise<Reply<DeviceCatalog>>
  convert(data: Build): Promise<Reply<Result>>
  cancel(): Promise<void>
  openOutput(output: string): Promise<void>
  preview(file: string): Promise<string>
  prompt(): Promise<Reply<string>>
  agents(): Promise<Reply<Agent[]>>
  assist(id: string, text: string): Promise<Reply<{ agent: string }>>
  savePrompt(text: string): Promise<string | undefined>
  copy(text: string): Promise<void>
  repository(): Promise<void>
  listen(handler: (event: StreamEvent) => void): () => void
}

declare global {
  interface Window { desktop: Desktop }
}

export const api = window.desktop
export const osNames = { windows: 'Windows', macos: 'macOS', linux: 'Linux' }
export const compilers = { gcc: 'GNU Arm GCC', armclang: 'Keil ArmClang' }
export const generators = {
  windows: ['Ninja', 'MinGW Makefiles', 'NMake Makefiles', 'Unix Makefiles'],
  linux: ['Ninja', 'Unix Makefiles'],
  macos: ['Ninja', 'Unix Makefiles', 'Xcode'],
}
export const phases = {
  parse: '读取工程', generate: '生成 CMake', configure: '配置 CMake',
  compile: '编译源文件', link: '链接固件', artifact: '检查固件',
}
export const initialSettings: Settings = {
  host: api.host, compiler: 'gcc', generator: 'Ninja', mdk: '', probe: 'default', backend: 'default',
  buildDir: '', vscode: true, validate: true,
}
export const shortcut = api.host === 'macos' ? '⌘' : 'Ctrl'
export const fileName = (path: string) => path.split(/[\\/]/).pop() || path
export const buildFolder = (options: Settings) => options.buildDir || 'build-' + options.compiler
export const formatBytes = (bytes: number) => bytes < 1024 ? bytes + ' B' : (bytes / 1024).toFixed(1) + ' KB'
export const messageOf = (error: unknown) => String(error instanceof Error ? error.message : error)
  .replace(/^Error invoking remote method '[^']+': (Error: )?/, '')

export function unwrap<T>(reply: Reply<T>): T {
  if (reply.type === 'result') return reply.data
  throw Error(reply.type === 'error' ? reply.message : '任务已取消')
}

export function readLocal<T>(key: string, fallback: T): T {
  try {
    const content = localStorage.getItem(key)
    return content === null ? fallback : JSON.parse(content) as T
  } catch {
    return fallback
  }
}

export function requiredTools(settings: Settings) {
  const list = ['cmake', settings.compiler === 'gcc' ? 'arm-none-eabi-gcc' : 'armclang']
  if (settings.compiler === 'gcc') list.push('arm-none-eabi-size', 'arm-none-eabi-objcopy')
  if (settings.generator === 'Ninja') list.push('ninja')
  if (settings.generator === 'Unix Makefiles') list.push('make')
  if (settings.generator === 'MinGW Makefiles') list.push('mingw32-make')
  if (settings.generator === 'NMake Makefiles') list.push('nmake')
  if (settings.generator === 'Xcode') list.push('xcodebuild')
  return list
}
