import type { ReactNode } from 'react'
import * as Dialog from '@radix-ui/react-dialog'
import { ChevronDown, FolderOpen, X } from 'lucide-react'
import { api, messageOf } from './model'

type TextHandler = (text: string) => void

export function Modal({ title, intro, children, close, className = '' }: {
  title: string
  intro: string
  children: ReactNode
  close?: () => void
  className?: string
}) {
  return (
    <Dialog.Root open onOpenChange={open => { if (!open) close?.() }}>
      <Dialog.Portal>
        <Dialog.Overlay className="overlay" />
        <Dialog.Content className={'modal ' + className}>
          <header>
            <div>
              <Dialog.Title>{title}</Dialog.Title>
              <Dialog.Description>{intro}</Dialog.Description>
            </div>
            <Dialog.Close className="icon-btn" aria-label="关闭" disabled={!close}><X /></Dialog.Close>
          </header>
          {children}
        </Dialog.Content>
      </Dialog.Portal>
    </Dialog.Root>
  )
}

export function Select({ label, value, change, choices, icon, inline = false }: {
  label: string
  value: string
  choices: Record<string, string> | string[]
  change: TextHandler
  icon?: ReactNode
  inline?: boolean
}) {
  const entries = Array.isArray(choices) ? choices.map(c => [c, c]) : Object.entries(choices)
  return (
    <label className={inline ? 'inline-select' : 'field'}>
      <span>{label}</span>
      <div className="select">
        {icon}
        <select value={value} onChange={event => change(event.target.value)} aria-label={label}>
          {entries.map(([key, text]) => <option key={key} value={key}>{text}</option>)}
        </select>
        <ChevronDown/>
      </div>
    </label>
  )
}

export function Toggle({ label, checked, change, disabled, caption, icon }: {
  label: string; checked: boolean; change: (value: boolean) => void
  disabled?: boolean; caption?: string; icon?: ReactNode
}) {
  return (
    <button className="toggle" type="button" role="switch" aria-checked={checked} aria-label={label}
      disabled={disabled} onClick={() => change(!checked)}>
      {icon}<span>{label}{caption && <small>{caption}</small>}</span>
      <i aria-hidden />
    </button>
  )
}

export function Folder({ label, path, placeholder, reset, change, notify }: {
  label: string
  path: string
  placeholder: string
  reset?: string
  change: TextHandler
  notify: TextHandler
}) {
  async function choose() {
    try {
      const folder = await api.chooseFolder()
      if (folder) change(folder)
    } catch (error) {
      notify(messageOf(error))
    }
  }
  return (
    <div className="field folder-field">
      <span>{label}</span>
      <div>
        <button type="button" className={'folder-path ' + (path ? '' : 'muted')} title={path || placeholder}
          aria-label={'选择' + label} onClick={choose}>
          <FolderOpen /><bdi dir="rtl"><bdi dir="ltr">{path || placeholder}</bdi></bdi>
        </button>
        {path && path !== reset && (
          <button className="icon-btn" aria-label={'重置' + label} title="重置" onClick={() => change(reset || '')}><X/></button>
        )}
        <button className="browse" onClick={choose}>浏览</button>
      </div>
    </div>
  )
}
